import { useState } from "react";
import { imageUrl } from "../api";

type MediaProps = {
  src: string | null;
  alt: string;
  brand?: string;
  name?: string;
  className?: string;
  eager?: boolean;
  priority?: boolean;
  sizes?: string;
  widths?: number[];
};

/**
 * A publisher image, or an honest typographic tile naming the publisher.
 * Signal never draws a picture a source did not provide.
 */
export function Media({
  src,
  alt,
  brand = "#1d1a17",
  name = "Source",
  className,
  eager,
  priority,
}: MediaProps) {
  const [failed, setFailed] = useState(false);
  if (src && !failed) {
    return (
      <img
        src={imageUrl(src)}
        alt={alt}
        className={className}
        loading={eager ? "eager" : "lazy"}
        fetchPriority={priority ? "high" : "auto"}
        decoding="async"
        referrerPolicy="no-referrer"
        onError={() => setFailed(true)}
      />
    );
  }
  return (
    <div
      className="tile"
      role="img"
      aria-label={`${name} published no image for this story`}
      style={{
        background: `linear-gradient(140deg, ${brand} 0%, color-mix(in srgb, ${brand} 55%, #000) 100%)`,
      }}
    >
      <span className="tile__name">{name}</span>
      <span className="tile__note">no image from source</span>
    </div>
  );
}
