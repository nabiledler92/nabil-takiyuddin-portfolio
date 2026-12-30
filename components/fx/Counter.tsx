"use client";

import { useEffect, useRef } from "react";

type Props = {
  value: number;
  prefix?: string;
  suffix?: string;
  className?: string;
};

const fmt = new Intl.NumberFormat("en-US");

/**
 * Animated metric counter. The final value stays in the DOM the whole time, so
 * crawlers always read the real number, even mid-animation. The count-up runs
 * once on scroll and is drawn over it from the `data-fx` attribute (see "Text
 * effects" in globals.css). The parent element needs the `fx-host` class.
 */
export function Counter({ value, prefix = "", suffix = "", className }: Props) {
  const ref = useRef<HTMLSpanElement>(null);
  const final = `${prefix}${fmt.format(value)}${suffix}`;

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!("IntersectionObserver" in window)) return;

    let raf = 0;
    let started = false;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting || started) return;
        started = true;
        io.disconnect();
        // Timed from the first frame: performance.now() can be ahead of the frame clock.
        let t0: number | undefined;
        const dur = 1400;
        const tick = (now: number) => {
          t0 ??= now;
          const p = Math.min(1, Math.max(0, (now - t0) / dur));
          const eased = 1 - Math.pow(1 - p, 4);
          if (p < 1) {
            el.dataset.fx = `${prefix}${fmt.format(Math.round(value * eased))}${suffix}`;
            raf = requestAnimationFrame(tick);
          } else {
            delete el.dataset.fx;
          }
        };
        raf = requestAnimationFrame(tick);
      },
      { threshold: 0.6 },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      cancelAnimationFrame(raf);
      delete el.dataset.fx;
    };
  }, [value, prefix, suffix]);

  return (
    <span ref={ref} className={`tabular-nums ${className ?? ""}`}>
      {final}
    </span>
  );
}
