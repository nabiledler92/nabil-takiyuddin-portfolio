import Link from "next/link";
import type { Article } from "@/content/articles";
import { profile } from "@/content/profile";

/*
 * Parts shared by every article page. They render the same dates, author, findings and sources that
 * articleLd() puts in the JSON-LD, so the markup always matches what readers see.
 */

/** "2026-11-28" → "28 November 2026". */
export function formatDay(day: string) {
  return new Date(`${day}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

const Slash = () => (
  <span aria-hidden="true" className="text-line-strong">
    /
  </span>
);

/** Kind of article, exact publish and update dates, and the author linked to the profile page. */
export function ArticleByline({ article, kind }: { article: Article; kind: string }) {
  return (
    <p className="label rise flex flex-wrap items-center gap-x-3 gap-y-1">
      <span className="flex items-center gap-2 text-teal">
        <span aria-hidden="true" className="blink size-1.5 rounded-full bg-teal shadow-[0_0_10px_var(--color-teal)]" />
        {kind}
      </span>
      <Slash />
      <span>
        Published <time dateTime={article.published}>{formatDay(article.published)}</time>
      </span>
      {article.updated !== article.published ? (
        <>
          <Slash />
          <span>
            Updated <time dateTime={article.updated}>{formatDay(article.updated)}</time>
          </span>
        </>
      ) : null}
      <Slash />
      <span>
        By{" "}
        <Link
          href="/"
          rel="author"
          className="text-cyan underline decoration-line-strong underline-offset-4 hover:decoration-cyan"
        >
          {profile.name}
        </Link>
      </span>
    </p>
  );
}

/** The results up front, for readers who want the answer before the method. */
export function KeyFindings({ article }: { article: Article }) {
  return (
    <section
      aria-labelledby="key-findings"
      className="rise mt-8 max-w-3xl rounded-xl border border-line-strong bg-cyan/5 px-4 py-4 sm:px-6 sm:py-5"
    >
      <h2 id="key-findings" className="font-display text-lg font-semibold tracking-tight text-ink">
        Key findings
      </h2>
      <ul className="mt-3 space-y-2.5">
        {article.findings.map((f) => (
          <li key={f} className="relative pl-5 text-base leading-relaxed text-pretty text-soft">
            <span aria-hidden="true" className="absolute top-[0.75em] left-0 h-px w-2.5 bg-cyan" />
            {f}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function ArticleSources({ article }: { article: Article }) {
  return (
    <ul className="max-w-3xl space-y-3">
      {article.sources.map((s) => (
        <li key={s.url} className="relative pl-5 text-base leading-relaxed text-pretty text-soft">
          <span aria-hidden="true" className="absolute top-[0.75em] left-0 h-px w-2.5 bg-cyan" />
          <a
            href={s.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-cyan underline decoration-line-strong underline-offset-4 hover:decoration-cyan"
          >
            {s.name}
          </a>
          : {s.note}
        </li>
      ))}
    </ul>
  );
}
