import type { CategoryStat } from "../types";

type Props = {
  categories: CategoryStat[];
  active: string;
  onCategory: (value: string) => void;
  sort: "latest" | "coverage" | "relevance";
  onSort: (value: "latest" | "coverage" | "relevance") => void;
  multiOnly: boolean;
  onMultiOnly: (value: boolean) => void;
  sources: string[];
  source: string;
  onSource: (value: string) => void;
  window: string;
  onWindow: (value: string) => void;
  hasQuery: boolean;
};

export function Filters({
  categories,
  active,
  onCategory,
  sort,
  onSort,
  multiOnly,
  onMultiOnly,
  sources,
  source,
  onSource,
  window,
  onWindow,
  hasQuery,
}: Props) {
  return (
    <div className="filters" role="group" aria-label="Filter stories">
      <button
        type="button"
        className="chip"
        aria-pressed={active === "all"}
        onClick={() => onCategory("all")}
      >
        All
      </button>
      {categories
        .filter((category) => category.stories > 0)
        .map((category) => (
          <button
            key={category.name}
            type="button"
            className="chip"
            aria-pressed={active === category.name}
            onClick={() => onCategory(category.name)}
          >
            {category.name}
            <span aria-hidden="true"> · {category.stories}</span>
          </button>
        ))}
      <span className="filters__spacer" />
      <label className="filter-field">
        <span>Outlet</span>
        <select value={source} onChange={(event) => onSource(event.target.value)}>
          <option value="">Any outlet</option>
          {sources.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label className="filter-field">
        <span>Published</span>
        <select value={window} onChange={(event) => onWindow(event.target.value)}>
          <option value="any">Any time</option>
          <option value="1">Last 24 hours</option>
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
        </select>
      </label>
      <button
        type="button"
        className="chip"
        aria-pressed={multiOnly}
        onClick={() => onMultiOnly(!multiOnly)}
        title="Only stories that more than one outlet covered"
      >
        Multi-source only
      </button>
      <div className="segmented" role="group" aria-label="Sort stories">
        <button type="button" aria-pressed={sort === "latest"} onClick={() => onSort("latest")}>
          Latest
        </button>
        <button type="button" aria-pressed={sort === "coverage"} onClick={() => onSort("coverage")}>
          Most covered
        </button>
        <button
          type="button"
          aria-pressed={sort === "relevance"}
          onClick={() => onSort("relevance")}
          disabled={!hasQuery}
          title={hasQuery ? "Rank matches by how well the headline and summary match" : "Search first"}
        >
          Relevance
        </button>
      </div>
    </div>
  );
}
