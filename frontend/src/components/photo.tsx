"use client";

import { useState } from "react";
import { API_URL } from "@/util/api";
import Art, { WideArt } from "./art";
import { useLanguage } from "./providers";

/** The address to load, or null when there is nothing to load (the sample data points to made-up ".example" addresses). */
export function sourceOf(photo) {
  const url = photo?.url;
  if (!url) return null;
  if (url.startsWith("/")) return API_URL + url;
  try {
    return new URL(url).hostname.endsWith(".example") ? null : url;
  } catch {
    return null;
  }
}

/** A place's photo, or a drawing chosen by its id. `className` gives the size; `wide` is for the banner of a page. */
export default function Photo({ photo, id, className = "", wide = false }: { photo?: any; id?: any; className?: string; wide?: any }) {
  const { pick } = useLanguage();
  const [broken, setBroken] = useState(null);
  const source = sourceOf(photo);
  if (!source || broken === source) return wide ? <WideArt id={id} /> : <Art id={id} className={className} />;
  return (
    <img src={source} alt={pick(photo.caption)} onError={() => setBroken(source)} className={`object-cover ${className}`} />
  );
}

/** A person's picture, or the first letters of their name. */
export function Avatar({ person, className = "size-12 text-base" }: { person?: any; className?: string }) {
  const { pick } = useLanguage();
  const [broken, setBroken] = useState(null);
  const source = sourceOf(person.pfp);
  if (source && broken !== source) {
    return <img src={source} alt="" onError={() => setBroken(source)} className={`shrink-0 rounded-full object-cover ${className}`} />;
  }
  const letters = pick(person.name)
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join("\u200c"); // keeps two Arabic letters from joining
  return (
    <span
      aria-hidden="true"
      className={`grid shrink-0 place-items-center rounded-full bg-olive-soft font-semibold text-olive uppercase ${className}`}
    >
      {letters}
    </span>
  );
}
