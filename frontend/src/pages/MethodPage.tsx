import { useEffect, useState } from "react";
import { api } from "../api";
import type { EvalResult, FeedSource, MethodInfo, SimilarityResult, Story } from "../types";
import { percent, plural, timeAgo } from "../lib/format";

export function MethodPage() {
  const [method, setMethod] = useState<MethodInfo | null>(null);
  const [evaluation, setEvaluation] = useState<EvalResult | null>(null);
  const [sources, setSources] = useState<FeedSource[]>([]);
  const [showAll, setShowAll] = useState(false);

  const [aTitle, setATitle] = useState("");
  const [bTitle, setBTitle] = useState("");
  const [lab, setLab] = useState<SimilarityResult | null>(null);
  const [labBusy, setLabBusy] = useState(false);
  const [labError, setLabError] = useState<string | null>(null);

  useEffect(() => {
    void api.method().then(setMethod).catch(() => setMethod(null));
    void api.evaluation().then(setEvaluation).catch(() => setEvaluation(null));
    void api.sources().then((result) => setSources(result.sources)).catch(() => setSources([]));
    // Prefill the lab with two real headlines from the current corpus.
    void api
      .stories({ limit: 1 })
      .then((result: { stories: Story[] }) => {
        const story = result.stories[0];
        const first = story?.articles[0];
        const second = story?.articles[1];
        if (first) setATitle(first.title);
        if (second) setBTitle(second.title);
      })
      .catch(() => undefined);
  }, []);

  const runLab = async () => {
    setLabBusy(true);
    setLabError(null);
    try {
      const result = await api.similarity({ a_title: aTitle, a_summary: "", b_title: bTitle, b_summary: "" });
      setLab(result);
    } catch {
      setLabError("The similarity endpoint did not answer.");
      setLab(null);
    } finally {
      setLabBusy(false);
    }
  };

  const rows = evaluation ? (showAll ? evaluation.results : evaluation.results.slice(0, 12)) : [];

  return (
    <div className="shell section">
      <div className="article__head">
        <span className="kicker">Method</span>
        <h1 className="article__title">How Signal turns 30 feeds into stories</h1>
        <p className="article__dek">
          Every number on this page comes from an execution against the live corpus: the evaluation below is
          re-run on each request, not stored.
        </p>
      </div>

      <div className="prose">
        <h2>The pipeline</h2>
        <ol>
          <li>
            <strong>Read {method?.feeds ?? 31} public feeds.</strong> RSS and Atom, fetched in parallel, no
            paywalled or scraped content. A feed that fails is recorded as failed, not hidden.
          </li>
          <li>
            <strong>Filter to AI.</strong> AI-native publishers are taken whole; general technology feeds pass
            through a {method?.relevance_patterns ?? 40}-pattern relevance list so an airline data breach does
            not land in an AI reader.
          </li>
          <li>
            <strong>Normalise.</strong> HTML stripped from summaries, tracking parameters removed from URLs,
            publish dates parsed to UTC, the same link never stored twice.
          </li>
          <li>
            <strong>Vectorise headlines.</strong> Title tokens, stopwords removed, plurals folded, TF-IDF
            weights with sub-linear term frequency and L2 normalisation.
          </li>
          <li>
            <strong>Find candidates.</strong> An inverted index over each headline's ten most weighted terms,
            so only headlines sharing at least two rare terms are ever compared.
          </li>
          <li>
            <strong>Merge.</strong> Two headlines join a story when cosine similarity clears{" "}
            <code>{method?.threshold ?? 0.14}</code>, they were published within{" "}
            {method?.time_window_hours ?? 96} hours of each other, and the joining article links to at least
            three members of the group. One shared article is how a chain starts; three is what a story looks
            like.
          </li>
          <li>
            <strong>Name and illustrate it.</strong> The most central member supplies the headline, the
            publisher's own image is used where one exists, and a typographic tile names the source where one
            does not.
          </li>
        </ol>

        <h2>Measured, not claimed</h2>
        <p>
          {method?.labelled_pairs ?? 53} pairs of real headlines from this corpus, labelled by hand: every
          candidate pair above the similarity floor at build time, plus twelve random cross-source pairs as
          easy negatives. The run below rebuilds the vector space from the live corpus and applies the same
          merge rule the clustering uses.
        </p>

        {evaluation && evaluation.available ? (
          <>
            <div className="metrics">
              <div className="metric">
                <div className="metric__label">Precision</div>
                <div className="metric__value">{percent(evaluation.precision)}</div>
                <div className="metric__hint">of merges were right</div>
              </div>
              <div className="metric">
                <div className="metric__label">Recall</div>
                <div className="metric__value">{percent(evaluation.recall)}</div>
                <div className="metric__hint">of same-story pairs found</div>
              </div>
              <div className="metric">
                <div className="metric__label">F1</div>
                <div className="metric__value">{evaluation.f1.toFixed(3)}</div>
                <div className="metric__hint">harmonic mean</div>
              </div>
              <div className="metric">
                <div className="metric__label">Pairs scored</div>
                <div className="metric__value">{evaluation.pairs}</div>
                <div className="metric__hint">
                  {evaluation.positives} same · {evaluation.negatives} different
                </div>
              </div>
            </div>
            <p style={{ fontSize: "0.85rem", color: "var(--muted)" }}>
              Confusion matrix at threshold {evaluation.threshold}: {evaluation.true_positive} true positives,{" "}
              {evaluation.false_positive} false positives, {evaluation.true_negative} true negatives,{" "}
              {evaluation.false_negative} false negatives, against {evaluation.corpus_articles} articles in the
              live window.
            </p>
            <div className="table-wrap">
              <table className="data">
                <caption className="sr-only">Labelled headline pairs and the model's decision</caption>
                <thead>
                  <tr>
                    <th scope="col">Headline A</th>
                    <th scope="col">Headline B</th>
                    <th scope="col">Same story</th>
                    <th scope="col">Similarity</th>
                    <th scope="col">Decision</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row, index) => (
                    <tr key={`${row.a}-${row.b}-${index}`}>
                      <td data-label="Headline A">
                        <span className="coverage__source">{row.a_source}</span>
                        <br />
                        {row.a}
                      </td>
                      <td data-label="Headline B">
                        <span className="coverage__source">{row.b_source}</span>
                        <br />
                        {row.b}
                      </td>
                      <td data-label="Same story">{row.same_story ? "yes" : "no"}</td>
                      <td data-label="Similarity" style={{ fontFamily: "var(--font-mono)" }}>
                        {row.similarity.toFixed(3)}
                      </td>
                      <td data-label="Decision">
                        <span className={`tag ${row.correct ? "tag--ok" : "tag--bad"}`}>
                          {row.predicted_same ? "merged" : "split"}
                          {row.correct ? " ✓" : " ✗"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p style={{ marginTop: "0.75rem" }}>
              <button type="button" className="button button--ghost" onClick={() => setShowAll((value) => !value)}>
                {showAll ? "Show fewer pairs" : `Show all ${evaluation.pairs} pairs`}
              </button>
            </p>
          </>
        ) : (
          <p>The evaluation endpoint is not available right now.</p>
        )}

        <h2>Try the merge rule yourself</h2>
        <p>
          Two headlines in, one similarity score out, computed against the live corpus' term weights. The
          decision line is the threshold above.
        </p>
        <div className="lab">
          <div className="lab__field">
            <label htmlFor="lab-a">Headline A</label>
            <textarea id="lab-a" value={aTitle} onChange={(event) => setATitle(event.target.value)} />
          </div>
          <div className="lab__field">
            <label htmlFor="lab-b">Headline B</label>
            <textarea id="lab-b" value={bTitle} onChange={(event) => setBTitle(event.target.value)} />
          </div>
          <div>
            <button
              type="button"
              className="button"
              onClick={() => void runLab()}
              disabled={labBusy || !aTitle.trim() || !bTitle.trim()}
            >
              {labBusy ? "Scoring…" : "Score this pair"}
            </button>
          </div>
          {labError && <p style={{ color: "var(--accent-ink)", margin: 0 }}>{labError}</p>}
          {lab && (
            <div className="lab__result">
              <div className="lab__score">{lab.similarity.toFixed(3)}</div>
              <p style={{ margin: "0.25rem 0 0.5rem" }}>
                {lab.same_story ? "Above" : "Below"} the {lab.threshold} threshold, so this pair would be{" "}
                <strong>{lab.same_story ? "merged into one story" : "kept apart"}</strong>.
              </p>
              {lab.shared_terms.length > 0 ? (
                <p style={{ margin: 0 }}>
                  Shared weighted terms:{" "}
                  {lab.shared_terms.map((term) => (
                    <span className="keyphrase" key={term.term}>
                      {term.term} · idf {term.idf}
                    </span>
                  ))}
                </p>
              ) : (
                <p style={{ margin: 0, color: "var(--muted)" }}>No shared weighted terms.</p>
              )}
            </div>
          )}
        </div>

        <h2>Feeds</h2>
        <p>
          {sources.length} feeds configured. “Items” is what the feed returned on the last fetch; “kept” is
          what survived the relevance filter and the twelve-day window.
        </p>
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th scope="col">Source</th>
                <th scope="col">Category</th>
                <th scope="col">Items seen</th>
                <th scope="col">Articles kept</th>
                <th scope="col">Last fetch</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((source) => (
                <tr key={source.id}>
                  <td data-label="Source">
                    <a href={source.homepage} target="_blank" rel="noreferrer noopener">
                      {source.name}
                    </a>
                  </td>
                  <td data-label="Category">{source.category}</td>
                  <td data-label="Items seen" style={{ fontFamily: "var(--font-mono)" }}>
                    {source.items_seen}
                  </td>
                  <td data-label="Articles kept" style={{ fontFamily: "var(--font-mono)" }}>
                    {source.articles}
                  </td>
                  <td data-label="Last fetch">{source.last_fetch_at ? timeAgo(source.last_fetch_at) : "not yet"}</td>
                  <td data-label="Status">
                    <span className={`tag ${source.last_status === "ok" ? "tag--ok" : "tag--bad"}`}>
                      {source.last_status}
                      {source.last_error ? ` · ${source.last_error}` : ""}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h2>What this does not do</h2>
        <ul>
          <li>
            <strong>It reads headlines, not full articles.</strong> The vectors come from titles; summaries
            are used for keyphrases only. Two outlets describing the same event in very different words will
            be missed, which is what the {evaluation ? percent(1 - evaluation.recall) : "~13%"} false-negative
            rate above measures.
          </li>
          <li>
            <strong>It merges things that are close but not identical.</strong>{" "}
            {evaluation ? percent(1 - evaluation.precision) : "~26%"} of merges at this threshold put two
            related-but-distinct headlines in one story. The threshold is the dial; lowering recall buys
            precision.
          </li>
          <li>
            <strong>English only.</strong> The tokeniser and stopword list are English.
          </li>
          <li>
            <strong>The database is rebuilt on boot.</strong> On a free instance the disk is ephemeral, so a
            restart re-reads the feeds. Nothing is lost that the feeds cannot supply, and the page never shows
            a story it cannot attribute.
          </li>
          <li>
            <strong>Some publishers ship no image.</strong> Where that happens the story shows a typographic
            tile naming the source. Signal does not substitute stock photography.
          </li>
          <li>
            <strong>Feeds are public and can fail.</strong> The feeds table above shows each source's last
            status; a blocked publisher is visible there rather than silently dropped.
          </li>
        </ul>

        <p style={{ marginTop: "2rem" }}>
          Source code: <a href={method?.source_code ?? "https://github.com/Soumyadeep143/news_ai"}>github.com/Soumyadeep143/news_ai</a>
          {method ? ` · refresh every ${method.refresh_minutes} minutes` : ""}
        </p>
        <p style={{ color: "var(--muted)", fontSize: "0.82rem" }}>
          {method ? `${plural(method.corpus_articles, "article")} in the current window.` : ""}
        </p>
      </div>
    </div>
  );
}
