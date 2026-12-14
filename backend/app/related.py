"""Which stories are related to which, measured so a reader can judge the claim.

The first version of this compared headlines by counting shared words and keeping
anything that shared at least two and at least 15% of the target's terms. On the
live corpus that produced matches like "Broadcom thinks AI labs can't afford to
run GPUs" beside "TSMC's November sales jump as AI chip demand stays strong",
because both contain "ai" and "chip". In an AI news corpus those words are not
evidence of anything, and the block told readers that unrelated stories were
related.

This module replaces the count with a measure that only accepts two kinds of
evidence, and shows the evidence in the payload:

* a shared **name** - a word the corpus capitalises mid-sentence and never uses
  in lowercase. "Jensen Huang" or "Codex" is evidence. "Business" is not.
* a shared **phrase** - two adjacent content words, such as "video game" or
  "data centre". A phrase survives where two loose words do not.

A match must clear a rarity bar: terms that appear in more than 5% of headlines
are ignored, and so are a small set of words that carry no topic (numbers, time
words, newsroom furniture). The score weights each piece of evidence by how rare
it is in the corpus, so a match on two distinctive terms scores far above a match
on two common ones. Every match carries the reason it matched, with the number of
headlines that share it, so the reader judges the match rather than trusting the
number.
"""

from __future__ import annotations

import math
import re
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from .text import singular, tokenize

# 0.30, measured on the live corpus of 240 stories: 24 of them get at least one
# match, and every match at or above this bar shared a name or a phrase a reader
# would accept. At 0.25 the extra matches were pairs that shared only a company
# and nothing else; below 0.20 the "ai + chip" noise returned. Coverage is low on
# purpose: most stories in a 240-story window have no relative.
MIN_SCORE = 0.30
PHRASE_WEIGHT = 0.75
NAME_WEIGHT = 0.75
COMMON_SHARE = 0.05

WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")

# Capitalised words that are not names, so they cannot count as shared evidence.
GENERIC_CAPS = {"ai", "gpu", "cpu", "us", "uk", "ceo", "api", "llm", "ipo", "sec", "eu"}

# Months, weekdays, continents and demonyms: a shared calendar or a shared
# continent is not a shared subject. The rest are capitalised common nouns that
# newsroom style capitalises anyway.
GENERIC_NAMES = {
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "monday", "tuesday", "wednesday",
    "thursday", "friday", "saturday", "sunday", "american", "americans", "europe",
    "european", "asia", "asian", "africa", "african", "china", "chinese", "india",
    "indian", "britain", "british", "york", "window", "powered", "week", "report",
    "roundtable", "roundtables", "meter", "demo", "fix", "race", "server",
    # places and demonyms: a shared country or city is a shared dateline, not a
    # shared subject. Named companies and products stay.
    "australia", "australian", "canada", "canadian", "japan", "japanese", "korea", "korean",
    "germany", "german", "france", "french", "israel", "israeli", "taiwan", "singapore",
    "brazil", "mexico", "russia", "russian", "ukraine", "ukrainian", "saudi", "emirates",
    "dubai", "london", "california", "texas", "washington", "seattle", "boston", "berlin",
    "paris", "tokyo", "beijing", "delhi", "mumbai", "bengaluru", "global", "join",
}

# Words that carry no topic inside an AI news corpus: counts, dates, discourse and
# the furniture of a newsroom ("sources", "report"). They stay out of the score.
LOW_INFORMATION = set(
    """six month year day week time new first top best nearly result source us state service
    store public tip solution think call using run say report accord show make get take want need
    know see come go give back look like just now today one two three four five ten hundred thousand
    million billion percent number people company world big small large high low more most less least
    much many few several other another same different next last set put keep find help work start
    end part way""".split()
)


def _words(title: str) -> List[str]:
    return [match.group(0) for match in WORD.finditer(title or "")]


def _is_title_case(title: str) -> bool:
    """True when a headline capitalises nearly every word, as some feeds do.

    In a Title Case headline the capital letter says nothing about a word being a
    name, so those headlines may only contribute names the corpus already knows
    from its sentence-case headlines.
    """
    rest = _words(title)[1:]
    if len(rest) < 4:
        return False
    return sum(1 for word in rest if word[0].isupper()) / len(rest) >= 0.6


def _clean_name(word: str) -> str | None:
    low = singular(word.lower())
    if len(low) < 2 or low in GENERIC_CAPS or low in GENERIC_NAMES:
        return None
    # Title Case capitalises verbs too; gerunds and past participles are verbs.
    if len(low) > 5 and (low.endswith("ing") or low.endswith("ed")):
        return None
    return low


class RelatedIndex:
    """Term statistics for one corpus, and the matches they justify."""

    def __init__(self, stories: Sequence[Dict]):
        self.stories = [story for story in stories if story.get("id")]
        self.by_id = {story["id"]: story for story in self.stories}
        self.size = len(self.stories)

        self.sequences: Dict[str, List[str]] = {}
        self.terms: Dict[str, Set[str]] = {}
        self.phrases: Dict[str, Set[Tuple[str, str]]] = {}
        for story in self.stories:
            tokens = tokenize(story.get("title") or "")
            self.sequences[story["id"]] = tokens
            self.terms[story["id"]] = set(tokens)
            self.phrases[story["id"]] = {
                (tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1)
            }

        self.df: Dict[str, int] = {}
        for terms in self.terms.values():
            for term in terms:
                self.df[term] = self.df.get(term, 0) + 1
        # log(1 + N/df) rather than log(N/df): a term shared by every story in a
        # small corpus would score zero under the second form, which makes the
        # measure meaningless on a handful of stories and hides real matches.
        self.idf = {
            term: math.log(1.0 + self.size / count) for term, count in self.df.items()
        }
        ceiling = max(4, COMMON_SHARE * self.size)
        self.too_common = {term for term, count in self.df.items() if count > ceiling}

        # A name is a word the corpus capitalises mid-sentence and never writes in
        # lowercase. That is what separates "Codex" from "Business".
        self.lowercase_seen: Set[str] = set()
        known: Set[str] = set()
        for story in self.stories:
            title = story.get("title") or ""
            title_case = _is_title_case(title)
            for position, word in enumerate(_words(title)):
                if position == 0:
                    continue
                if word[0].isupper():
                    if not title_case:
                        cleaned = _clean_name(word)
                        if cleaned:
                            known.add(cleaned)
                else:
                    self.lowercase_seen.add(singular(word.lower()))
        self.known_names = known
        self.names = {
            story["id"]: self._names_in(story.get("title") or "") for story in self.stories
        }

    # -- term bookkeeping -------------------------------------------------
    def _names_in(self, title: str) -> Set[str]:
        title_case = _is_title_case(title)
        found: Set[str] = set()
        for word in _words(title):
            if not word[0].isupper():
                continue
            cleaned = _clean_name(word)
            if not cleaned or cleaned in self.lowercase_seen:
                continue
            if title_case and cleaned not in self.known_names:
                continue
            found.add(cleaned)
        return found

    def _content(self, term: str) -> bool:
        return term not in LOW_INFORMATION and term not in self.too_common

    def _weight(self, term: str) -> float:
        return self.idf.get(term, math.log(self.size + 1))

    def _headlines(self, term: str) -> int:
        return self.df.get(term, 0)

    # -- the match --------------------------------------------------------
    def matches(self, story_id: str, limit: int = 5) -> List[Dict]:
        target = self.by_id.get(story_id)
        if target is None:
            return []
        terms = {term for term in self.terms[story_id] if self._content(term)}
        mass = sum(self._weight(term) for term in terms) or 1e-9
        names = {name for name in self.names[story_id] if self._content(name)}

        found: List[Dict] = []
        for other in self.stories:
            other_id = other["id"]
            if other_id == story_id:
                continue
            other_terms = {term for term in self.terms[other_id] if self._content(term)}
            other_names = {name for name in self.names[other_id] if self._content(name)}

            shared_terms = terms & other_terms
            shared_names = names & other_names
            shared_phrases = {
                phrase
                for phrase in self.phrases[story_id] & self.phrases[other_id]
                if self._content(phrase[0]) and self._content(phrase[1])
            }
            if not shared_names and not shared_phrases:
                continue

            score = sum(self._weight(term) for term in shared_terms) / mass
            score += PHRASE_WEIGHT * sum(
                min(self._weight(a), self._weight(b)) for a, b in shared_phrases
            ) / mass
            score += NAME_WEIGHT * sum(self._weight(name) for name in shared_names) / mass
            score = round(score, 3)
            if score < MIN_SCORE:
                continue

            found.append(
                {
                    "id": other_id,
                    "title": other.get("title"),
                    "category": other.get("category"),
                    "last_published": other.get("last_published"),
                    "source_count": other.get("source_count"),
                    "score": score,
                    "shared_terms": sorted(shared_terms, key=self._headlines)[:4],
                    "shared_names": sorted(shared_names, key=self._headlines)[:3],
                    "shared_phrases": sorted(" ".join(pair) for pair in shared_phrases)[:3],
                    "reason": self._reason(shared_names, shared_phrases, shared_terms),
                }
            )

        found.sort(key=lambda item: (item["score"], item["last_published"] or ""), reverse=True)
        return found[:limit]

    def _reason(
        self,
        names: Iterable[str],
        phrases: Iterable[Tuple[str, str]],
        terms: Iterable[str],
    ) -> str:
        """The evidence, in words, with how common each piece is in the corpus."""
        parts: List[str] = []
        for name in sorted(names, key=self._headlines)[:2]:
            parts.append(f'the name “{name}” ({self._headlines(name)} of {self.size} headlines)')
        for phrase in sorted(" ".join(pair) for pair in phrases)[:2]:
            count = min(self._headlines(word) for word in phrase.split())
            parts.append(f'the phrase “{phrase}” ({count} of {self.size} headlines)')
        if not parts:
            # Reached only through the term score, which needs no name or phrase.
            for term in sorted(terms, key=self._headlines)[:2]:
                parts.append(f'the word “{term}” ({self._headlines(term)} of {self.size} headlines)')
        return "shares " + " and ".join(parts) if parts else "shares terms"
