import { Link } from "react-router-dom";

export function Footer({ sourceCount }: { sourceCount: number }) {
  return (
    <footer className="footer">
      <div className="shell footer__grid">
        <div>
          <div className="footer__brand">Signal</div>
          <p style={{ maxWidth: "34ch", margin: 0 }}>
            An AI news reader that merges the outlets covering one event into a single story, then shows you
            every source it merged. Built by Soumyadeep Sarkar.
          </p>
        </div>
        <div>
          <p className="kicker kicker--muted" style={{ marginBottom: "0.5rem" }}>
            Read
          </p>
          <ul>
            <li>
              <Link to="/">Latest stories</Link>
            </li>
            <li>
              <Link to="/?sort=coverage">Most covered</Link>
            </li>
            <li>
              <Link to="/method">Method and evaluation</Link>
            </li>
          </ul>
        </div>
        <div>
          <p className="kicker kicker--muted" style={{ marginBottom: "0.5rem" }}>
            Data
          </p>
          <ul>
            <li>{sourceCount} public RSS feeds</li>
            <li>Headlines link to the publisher</li>
            <li>
              <a href="https://github.com/Soumyadeep143/news_ai" rel="noreferrer">
                Source on GitHub
              </a>
            </li>
          </ul>
        </div>
      </div>
    </footer>
  );
}
