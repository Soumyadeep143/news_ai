export function SourceChip({ name, brand }: { name: string; brand: string }) {
  return (
    <span className="source-chip">
      <span className="source-chip__dot" style={{ background: brand }} aria-hidden="true" />
      {name}
    </span>
  );
}
