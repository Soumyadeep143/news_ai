import { useState } from "react";
import { Link, NavLink, useSearchParams } from "react-router-dom";
import type { CategoryStat } from "../types";
import { clockTime, longDate, timeAgo } from "../lib/format";

type Props = {
  categories: CategoryStat[];
  query: string;
  onQuery: (value: string) => void;
  onRefresh: () => void;
  refreshing: boolean;
  lastUpdated: string | null;
  newestStory: string | null;
};

const NAV = [
  { to: "/", label: "Latest", category: null },
  { to: "/?category=Models", label: "Models", category: "Models" },
  { to: "/?category=Research", label: "Research", category: "Research" },
  { to: "/?category=Industry", label: "Industry", category: "Industry" },
  { to: "/?category=Products", label: "Products", category: "Products" },
  { to: "/?category=Policy", label: "Policy", category: "Policy" },
];

export function Masthead({ categories, query, onQuery, onRefresh, refreshing, lastUpdated, newestStory }: Props) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [params] = useSearchParams();
  const activeCategory = params.get("category") ?? "all";
  const counts = new Map(categories.map((category) => [category.name, category.stories]));

  return (
    <header className="masthead">
      <div className="masthead__utility">
        <div className="shell masthead__utility-inner">
          <span>{longDate()}</span>
          <span>
            {newestStory ? `Newest story ${timeAgo(newestStory)}` : "Reading the feeds"}
            {" · "}
            {lastUpdated ? `polled ${clockTime(lastUpdated)}` : "polling"}
            {" · "}
            <button
              type="button"
              onClick={onRefresh}
              disabled={refreshing}
              style={{
                background: "none",
                border: 0,
                // 2.5.8: it reads as inline text but it is the only refresh
                // control in the utility bar, so it gets a 24 px hit area.
                padding: "3px 4px",
                margin: "-3px -4px",
                minHeight: 24,
                font: "inherit",
                letterSpacing: "inherit",
                textTransform: "inherit",
                color: "var(--accent-ink)",
                cursor: refreshing ? "progress" : "pointer",
              }}
            >
              {refreshing ? "refreshing…" : "refresh feeds"}
            </button>
          </span>
        </div>
      </div>
      <div className="shell masthead__main">
        <Link to="/" className="brand" aria-label="Signal home">
          <span className="brand__mark" aria-hidden="true" />
          <span className="brand__word">Signal</span>
          <span className="brand__tag">AI news, clustered</span>
        </Link>

        <nav className="nav nav--desktop" aria-label="Sections">
          {NAV.map((item) => (
            <NavLink
              key={item.label}
              to={item.to}
              className="nav__link"
              aria-current={activeCategory === (item.category ?? "all") ? "page" : undefined}
              end
            >
              {item.label}
              {item.category && counts.get(item.category) ? (
                <span aria-hidden="true" style={{ color: "var(--muted)", fontSize: "0.72em" }}>
                  {" "}
                  {counts.get(item.category)}
                </span>
              ) : null}
            </NavLink>
          ))}
          <NavLink to="/digest" className="nav__link">
            Digest
          </NavLink>
          <NavLink to="/saved" className="nav__link">
            Saved
          </NavLink>
          <NavLink to="/method" className="nav__link">
            Method
          </NavLink>
        </nav>

        <div className="masthead__tools">
          <form
            className="search search--wide"
            role="search"
            onSubmit={(event) => event.preventDefault()}
            style={{ marginLeft: "auto" }}
          >
            <span aria-hidden="true" style={{ color: "var(--muted)" }}>
              ⌕
            </span>
            <input
              type="search"
              value={query}
              onChange={(event) => onQuery(event.target.value)}
              placeholder="Search"
              aria-label="Search stories"
            />
          </form>
          <button
            type="button"
            className="icon-button"
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? "✕" : "☰"}
          </button>
        </div>
      </div>
      {menuOpen && (
        <nav id="mobile-nav" className="mobile-nav" aria-label="Sections">
          <form className="search" role="search" onSubmit={(event) => event.preventDefault()} style={{ margin: "0 0 0.5rem" }}>
            <span aria-hidden="true" style={{ color: "var(--muted)" }}>
              ⌕
            </span>
            <input
              type="search"
              value={query}
              onChange={(event) => onQuery(event.target.value)}
              placeholder="Search"
              aria-label="Search stories"
            />
          </form>
          {NAV.map((item) => (
            <Link key={item.label} to={item.to} onClick={() => setMenuOpen(false)}>
              {item.label}
            </Link>
          ))}
          <Link to="/method" onClick={() => setMenuOpen(false)}>
            Method and evaluation
          </Link>
          <button
            type="button"
            className="button button--ghost"
            style={{ justifySelf: "start", marginTop: "0.75rem" }}
            onClick={() => {
              setMenuOpen(false);
              onRefresh();
            }}
            disabled={refreshing}
          >
            {refreshing ? "Refreshing feeds…" : "Refresh feeds"}
          </button>
        </nav>
      )}
    </header>
  );
}
