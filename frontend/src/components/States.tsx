export function CardSkeleton() {
  return (
    <div className="card" aria-hidden="true">
      <div className="card__media skeleton" />
      <div className="skeleton" style={{ height: "0.7rem", width: "30%" }} />
      <div className="skeleton" style={{ height: "1.2rem", width: "92%" }} />
      <div className="skeleton" style={{ height: "1.2rem", width: "70%" }} />
      <div className="skeleton" style={{ height: "0.8rem", width: "100%" }} />
    </div>
  );
}

export function FeedSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div className="grid grid--three" aria-busy="true" aria-label="Loading stories">
      {Array.from({ length: count }).map((_, index) => (
        <CardSkeleton key={index} />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  body,
  action,
}: {
  title: string;
  body: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="state">
      <h3>{title}</h3>
      <p>{body}</p>
      {action}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="state" role="alert">
      <h3>The API did not answer</h3>
      <p>
        {message}. Signal reads its stories from the clustering API; nothing here is cached in the page, so a
        failed request shows up rather than being hidden behind stale content.
      </p>
      <button className="button" onClick={onRetry} type="button">
        Try again
      </button>
    </div>
  );
}
