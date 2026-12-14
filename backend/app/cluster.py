"""Story clustering.

Ten outlets covering the same launch should read as one story with ten sources,
not ten rows in a feed. The method is deliberately simple and inspectable:

1. Each article becomes a TF-IDF vector over its title (counted twice) and its
   summary, stopwords removed, plurals folded.
2. Candidate pairs are generated from an inverted index, so only articles that
   share rare terms are ever compared. With a few thousand articles that is
   thousands of comparisons, not millions.
3. Two articles join the same story when their cosine similarity clears the
   threshold AND they were published within the time window.
4. Stories are the connected components of those joins. The lead article is the
   one most similar to the rest of its story.

Every number this module produces is computed from the stored articles.
"""

import hashlib
from collections import defaultdict
from datetime import timedelta
from typing import Dict, List, Optional, Sequence

from . import config
from .text import (
    clean_summary,
    looks_like_two_items,
    tokenize,
    build_tfidf,
    summary_matches,
    cosine,
    document_terms,
    keyphrases,
    parse_iso_safe,
    shared_terms,
    shorten,
)

TOP_TERMS_PER_DOC = 10
MIN_SHARED_TERMS = 2

# A headline with two or three words ("Tech Life") shares one rare term with
# almost anything and scores high on cosine for that reason alone. Short titles
# therefore have to clear a higher bar before they are merged.
MIN_LINKS = 3

SHORT_TITLE_TERMS = 3
SHORT_TITLE_GUARD = 0.40


class UnionFind:
    def __init__(self, size: int) -> None:
        self.parent = list(range(size))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _candidate_pairs(vectors: Sequence[Dict[str, float]]) -> set:
    """Pairs of article indexes that share at least two of each other's top terms."""
    postings: Dict[str, List[int]] = defaultdict(list)
    for idx, vec in enumerate(vectors):
        for term in vec.keys():
            postings[term].append(idx)

    pairs = set()
    for idx, vec in enumerate(vectors):
        if not vec:
            continue
        top = sorted(vec.items(), key=lambda item: item[1], reverse=True)[:TOP_TERMS_PER_DOC]
        shared_counts: Dict[int, int] = defaultdict(int)
        for term, _ in top:
            for other in postings.get(term, ()):
                if other != idx:
                    shared_counts[other] += 1
        for other, count in shared_counts.items():
            if count >= MIN_SHARED_TERMS:
                pairs.add((idx, other) if idx < other else (other, idx))
    return pairs


def _canonical(row) -> str:
    """canonical_url from a sqlite3.Row or a plain dict, whichever we were given."""
    try:
        return row["canonical_url"]
    except (KeyError, IndexError):
        return ""


def pair_score(vec_a: Dict[str, float], vec_b: Dict[str, float], terms_a: int, terms_b: int, threshold: float) -> bool:
    """The merge rule, shared by clustering and by the evaluation run."""
    score = cosine(vec_a, vec_b)
    if score < threshold:
        return False
    if min(terms_a, terms_b) < SHORT_TITLE_TERMS and score < SHORT_TITLE_GUARD:
        return False
    return True


def _dek_fits_story(story_title: str, candidate: str, minimum_ratio: float = 0.25) -> bool:
    """Does a candidate dek talk about THIS story, not just about AI in general?

    The member-level guard in text.summary_matches is not enough: a member can be
    self-consistent and still be a different story. Measured over the live corpus,
    a bad dek shared 1 of the headline's 6 content terms (0.17) while real deks sat
    at 0.33 and above, so a quarter of the headline's terms separates them and
    still keeps 38 of 40.
    """
    title_terms = set(tokenize(story_title))
    if not title_terms:
        return False
    shared = len(title_terms & set(tokenize(candidate)))
    if shared < 2:
        return False
    return shared / len(title_terms) >= minimum_ratio


def cluster_articles(
    rows: Sequence,
    threshold: Optional[float] = None,
    window_hours: Optional[int] = None,
) -> List[Dict]:
    """Group article rows into stories. Rows need id/title/summary/published_at."""
    threshold = config.CLUSTER_THRESHOLD if threshold is None else threshold
    window_hours = config.CLUSTER_TIME_WINDOW_HOURS if window_hours is None else window_hours

    if not rows:
        return []

    docs = [document_terms(row["title"], row["summary"]) for row in rows]
    vectors, idf = build_tfidf(docs)
    times = [parse_iso_safe(row["published_at"]) for row in rows]
    window = timedelta(hours=window_hours)

    term_counts = [sum(doc.values()) for doc in docs]

    # Collect every qualifying edge, strongest first, then merge with average
    # linkage. Merging connected components directly would chain: one roundup
    # headline that mentions many topics is similar to a little of everything,
    # and single linkage would drag the whole corpus into one story.
    edges = []
    for a, b in _candidate_pairs(vectors):
        if abs(times[a] - times[b]) > window:
            continue
        if pair_score(vectors[a], vectors[b], term_counts[a], term_counts[b], threshold):
            edges.append((cosine(vectors[a], vectors[b]), a, b))
    edges.sort(reverse=True)

    # Merge groups only when the joining article is close to at least three
    # members of the group it wants to join (two while the group is still that
    # small). One shared article is how a chain starts.
    uf = UnionFind(len(rows))
    members = {idx: [idx] for idx in range(len(rows))}

    def links(source: int, group: List[int]) -> int:
        return sum(1 for other in group if cosine(vectors[source], vectors[other]) >= threshold)

    for score, a, b in edges:
        root_a, root_b = uf.find(a), uf.find(b)
        if root_a == root_b:
            continue
        group_a, group_b = members[root_a], members[root_b]
        if links(a, group_b) < min(MIN_LINKS, len(group_b)):
            continue
        if links(b, group_a) < min(MIN_LINKS, len(group_a)):
            continue
        uf.union(a, b)
        new_root = uf.find(a)
        members[new_root] = group_a + group_b
        for root in (root_a, root_b):
            if root != new_root:
                members.pop(root, None)

    groups: Dict[int, List[int]] = defaultdict(list)
    for idx in range(len(rows)):
        groups[uf.find(idx)].append(idx)

    clusters: List[Dict] = []
    for members in groups.values():
        members.sort(key=lambda i: times[i])
        centrality = []
        for i in members:
            total = sum(cosine(vectors[i], vectors[j]) for j in members if j != i)
            centrality.append((total, times[i], i))
        centrality.sort(key=lambda item: (-item[0], item[1]))
        lead_idx = centrality[0][2]
        lead = rows[lead_idx]

        # The dek comes from a member whose own summary talks about the story's
        # headline. A feed blurb that shares nothing with its title is dropped
        # rather than shown beside an unrelated headline.
        summary = ""
        for _, _, idx in centrality:
            # Judge exactly the text a reader will see. The guard used to run on
            # the untruncated feed text while the page showed the first 300
            # characters, so a footer past the cut could carry the word that made
            # a wrong dek look like it fitted the headline.
            cleaned = clean_summary(rows[idx]["summary"] or "")
            candidate = shorten(cleaned, 300)
            # Two guards, not one. The member's summary must agree with the
            # member's own title, and it must agree with the STORY's title - a
            # member can be self-consistent and still be a different story, which
            # is how an unrelated lawsuit blurb became the dek on a committee story.
            #
            # The lead article is the exception, and only for the cross-title test:
            # the story's headline IS the lead's title, so its own blurb is that
            # headline's dek by construction and the overlap test can only fail on
            # a paraphrase (Semafor's "select panel" against the headline's
            # "committee", zero shared terms, a perfectly good blurb dropped). The
            # risk that boilerplate alone will not catch is accepted: 22 bare
            # headlines is the worse outcome. Boilerplate cleaning and the length
            # floor still apply on this path.
            # Three conditions hold on every path. A dek is a sentence or two, so a
            # description long enough to be a page is not a dek. And a description
            # that carries another item's headline inside it ("Will DePue /
            # Unemployment Labs : Analysis: ...") is not a summary of the story it
            # sits in, however well it cleans up: on the live page it put a story
            # about Chinese model fingerprints under a headline about Broadcom and
            # custom chips.
            # The ceiling is 700, not 400. Measured: the descriptions between 400
            # and 600 characters are three or four sentences from publishers that
            # write long, and shorten() already trims to a sentence boundary, so they
            # read as a clean dek. Dropping them cost 22 deks without protecting
            # anything. What does protect the page is the second-title check.
            usable = (
                60 < len(candidate)
                and len(cleaned) <= 700
                and not looks_like_two_items(cleaned)
            )
            if idx == lead_idx:
                # The lead's headline is the story's headline, so its own blurb is
                # that headline's dek by construction: neither overlap test can tell
                # anything here, and both only fail on a paraphrase (Semafor's
                # "select panel" against the headline's "committee" dropped a
                # perfectly good blurb and left a bare headline). Boilerplate
                # cleaning and the length floor are the guards on this path.
                keep = usable
            else:
                keep = (
                    usable
                    and summary_matches(rows[idx]["title"], candidate)
                    and _dek_fits_story(lead["title"], candidate)
                )
            if keep:
                summary = candidate
                break

        ordered = [lead_idx] + [i for _, _, i in centrality if i != lead_idx]
        image_row = next((rows[i] for i in ordered if rows[i]["image_url"]), None)

        category_counts: Dict[str, int] = defaultdict(int)
        for i in members:
            category_counts[rows[i]["category"]] += 1
        category = sorted(category_counts.items(), key=lambda item: (-item[1], item[0]))[0][0]

        full_vectors, _full_idf = build_tfidf(
            [document_terms(rows[i]["title"], rows[i]["summary"], include_summary=True) for i in members]
        )
        member_vectors = full_vectors
        cohesion = 0.0
        if len(members) > 1:
            pair_scores = [
                cosine(vectors[members[a]], vectors[members[b]])
                for a in range(len(members))
                for b in range(a + 1, len(members))
            ]
            cohesion = round(sum(pair_scores) / len(pair_scores), 4)

        # Story identity is anchored to the first article that broke it, not to
        # the current membership, so a story keeps its URL as later outlets are
        # merged into it on the next refresh.
        ids = sorted(rows[i]["id"] for i in members)
        anchor = sorted(
            (rows[i]["published_at"], _canonical(rows[i]) or rows[i]["id"]) for i in members
        )[0][1]
        cluster_id = "st-" + hashlib.sha1(anchor.encode()).hexdigest()[:12]

        clusters.append(
            {
                "id": cluster_id,
                "title": lead["title"],
                "summary": summary,
                "category": category,
                "lead_article_id": lead["id"],
                "image_url": image_row["image_url"] if image_row else None,
                "image_source": image_row["image_source"] if image_row else "none",
                "article_count": len(members),
                "source_count": len({rows[i]["source_id"] for i in members}),
                "first_published": min(rows[i]["published_at"] for i in members),
                "last_published": max(rows[i]["published_at"] for i in members),
                "keyphrases": keyphrases(member_vectors, idf, limit=5),
                "cohesion": cohesion,
                "article_ids": ids,
            }
        )

    clusters.sort(key=lambda c: c["last_published"], reverse=True)
    return clusters


def similarity(a_title: str, a_summary: str, b_title: str, b_summary: str, corpus: Sequence) -> Dict:
    """Score one pair against the live corpus, for the method page's lab.

    The idf table comes from the stored articles, so a pair that shares a term
    every article uses (say "model") scores lower than one sharing a rare term.
    """
    docs = [document_terms(row["title"], row["summary"]) for row in corpus]
    docs.append(document_terms(a_title, a_summary))
    docs.append(document_terms(b_title, b_summary))
    vectors, idf = build_tfidf(docs)
    left, right = vectors[-2], vectors[-1]
    score = cosine(left, right)
    terms = shared_terms(left, right, limit=8)
    return {
        "similarity": round(score, 4),
        "threshold": config.CLUSTER_THRESHOLD,
        "same_story": score >= config.CLUSTER_THRESHOLD,
        "shared_terms": [{"term": term, "idf": round(idf.get(term, 0.0), 3)} for term in terms],
    }
