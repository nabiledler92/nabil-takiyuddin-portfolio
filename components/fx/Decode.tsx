"use client";

import { useEffect, useRef } from "react";

const GLYPHS = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#/<>_";

/**
 * Decode / scramble reveal. The real text stays in the DOM the whole time, so
 * crawlers that render the page never read scrambled characters. The scramble is
 * drawn over it from the `data-fx` attribute (see "Text effects" in globals.css).
 * The parent element needs the `fx-host` class.
 */
export function Decode({
  text,
  delay = 0,
  duration = 900,
  className,
}: {
  text: string;
  delay?: number;
  duration?: number;
  className?: string;
}) {
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let raf = 0;
    let start = 0;
    const timer = window.setTimeout(() => {
      const step = (now: number) => {
        if (!start) start = now;
        const p = Math.min(1, (now - start) / duration);
        const solved = Math.floor(p * text.length);
        let out = text.slice(0, solved);
        for (let i = solved; i < text.length; i++) {
          const ch = text[i];
          out += ch === " " || ch === "&" ? ch : GLYPHS[(Math.random() * GLYPHS.length) | 0];
        }
        if (p < 1) {
          el.dataset.fx = out;
          raf = requestAnimationFrame(step);
        } else {
          delete el.dataset.fx;
        }
      };
      raf = requestAnimationFrame(step);
    }, delay);

    return () => {
      window.clearTimeout(timer);
      cancelAnimationFrame(raf);
      delete el.dataset.fx;
    };
  }, [text, delay, duration]);

  return (
    <span ref={ref} className={className}>
      {text}
    </span>
  );
}
