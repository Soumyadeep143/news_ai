import type { CategoryStat } from "../types";

type Props = {
  categories: CategoryStat[];
  active: string;
  onCategory: (value: string) => void;
  sort: "latest" | "coverage";
  onSort: (value: "latest" | "coverage") => void;
  multiOnly: boolean;
  onMultiOnly: (value: boolean) => void;
};

export function Filters({ categories, active, onCategory, sort, onSort, multiOnly, onMultiOnly }: Props) {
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
      </div>
    </div>
  );
}
