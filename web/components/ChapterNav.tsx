"use client";

import { useEffect, useRef, useState } from "react";

export type Chapter = { id: string; label: string };

/** Sticky chapter list; marks the chapter crossing the upper middle of the viewport with aria-current. */
export default function ChapterNav({ chapters }: { chapters: Chapter[] }) {
  const [active, setActive] = useState("");
  const list = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) setActive(e.target.id);
          // The current chapter dropped below the band (scrolling up, or a jump to the top): clear it until the next one enters
          else if (e.boundingClientRect.top > 0) setActive((cur) => (cur === e.target.id ? "" : cur));
        }
      },
      { rootMargin: "-35% 0px -60% 0px" },
    );
    for (const c of chapters) {
      const el = document.getElementById(c.id);
      if (el) io.observe(el);
    }
    return () => io.disconnect();
  }, [chapters]);

  // On narrow screens the list scrolls sideways; keep the current chapter in view
  useEffect(() => {
    const ol = list.current;
    const a = ol?.querySelector<HTMLElement>("[aria-current]");
    if (!ol || !a || ol.scrollWidth <= ol.clientWidth) return;
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    ol.scrollTo({ left: a.parentElement!.offsetLeft - (ol.clientWidth - a.offsetWidth) / 2, behavior: reduce ? "auto" : "smooth" });
  }, [active]);

  return (
    <nav className="chapters" aria-label="Chapters">
      <ol ref={list}>
        {chapters.map((c, i) => (
          <li key={c.id}>
            <a href={`#${c.id}`} aria-current={active === c.id ? "location" : undefined}>
              <span>{i + 1}</span>
              {c.label}
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}
