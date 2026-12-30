import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, ArrowRight } from "@/components/Icons";
import { formatDay } from "@/components/articles/ArticleParts";
import { JsonLd } from "@/components/JsonLd";
import { articles } from "@/content/articles";
import { profile } from "@/content/profile";
import { getCaseStudy } from "@/content/projects";
import { articlesIndexLd } from "@/lib/jsonld";
import { SITE_NAME } from "@/lib/site";

const TITLE = "Articles on Marketing Analytics & AI | Nabil Takiyuddin";
const DESCRIPTION =
  "Long-form write-ups by Nabil Takiyuddin: marketing mix model benchmarks, an MMM built in Google Sheets, and an AI ontology layer tested on CRM funnel data.";

export const metadata: Metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: "/articles" },
  openGraph: {
    type: "website",
    url: "/articles",
    siteName: SITE_NAME,
    locale: "en_MY",
    title: TITLE,
    description: DESCRIPTION,
  },
  twitter: { card: "summary_large_image", title: TITLE, description: DESCRIPTION },
};

/** Newest first. */
const list = [...articles].sort((a, b) => b.published.localeCompare(a.published));

export default function ArticlesIndex() {
  return (
    <>
      <JsonLd data={articlesIndexLd(list)} />
      <div className="relative mx-auto max-w-[1180px] px-5 pt-[calc(var(--nav-h)+2rem)] pb-10 sm:px-8 sm:pt-[calc(var(--nav-h)+3.5rem)]">
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <Link
            href="/"
            className="group inline-flex h-10 items-center gap-2.5 rounded-lg border border-line-strong bg-cyan/5 px-3.5 font-mono text-[0.6875rem] tracking-[0.14em] text-cyan uppercase transition-colors hover:border-cyan hover:bg-cyan/10"
          >
            <ArrowLeft className="transition-transform duration-300 group-hover:-translate-x-1" />
            Back to mission control
          </Link>
          <nav aria-label="Breadcrumb">
            <ol className="flex flex-wrap items-center gap-2 font-mono text-[0.6875rem] tracking-[0.12em] text-dim uppercase">
              <li>
                <Link href="/" className="transition-colors hover:text-cyan">
                  Home
                </Link>
              </li>
              <li aria-hidden="true">/</li>
              <li aria-current="page" className="text-soft">
                Articles
              </li>
            </ol>
          </nav>
        </div>

        <header className="mt-10 sm:mt-14">
          <p className="label rise flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="flex items-center gap-2 text-teal">
              <span aria-hidden="true" className="blink size-1.5 rounded-full bg-teal shadow-[0_0_10px_var(--color-teal)]" />
              Field notes
            </span>
            <span aria-hidden="true" className="text-line-strong">
              /
            </span>
            <span>
              {list.length} articles
            </span>
            <span aria-hidden="true" className="text-line-strong">
              /
            </span>
            <span>{profile.name}</span>
          </p>
          <h1 className="mt-5 max-w-4xl font-display text-[2rem] leading-[1.06] font-semibold tracking-[-0.03em] text-balance text-ink sm:text-5xl lg:text-[3.25rem]">
            Articles
          </h1>
          <p
            className="rise mt-6 max-w-3xl text-lg leading-relaxed text-pretty text-soft sm:text-xl"
            style={{ "--d": "100ms" } as React.CSSProperties}
          >
            Full write-ups of the experiments behind my case studies: what I tested, the numbers, and what they mean for
            marketing decisions.
          </p>
        </header>

        <ol className="mt-12 grid gap-5 sm:mt-16">
          {list.map((a, i) => {
            const cs = a.caseStudy ? getCaseStudy(a.caseStudy) : undefined;
            return (
              <li key={a.slug} data-reveal>
                <Link
                  href={`/articles/${a.slug}`}
                  className="group relative flex flex-col gap-4 rounded-2xl border border-line bg-cyan/[0.03] p-5 transition-colors hover:border-cyan sm:p-7"
                >
                  <p className="label flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span className="text-cyan tabular-nums">{String(i + 1).padStart(2, "0")}</span>
                    <span aria-hidden="true" className="text-line-strong">
                      /
                    </span>
                    <time dateTime={a.published}>{formatDay(a.published)}</time>
                    {cs ? (
                      <>
                        <span aria-hidden="true" className="text-line-strong">
                          /
                        </span>
                        <span>Case file {cs.code}</span>
                      </>
                    ) : null}
                  </p>
                  <h2 className="max-w-4xl font-display text-xl leading-snug font-semibold tracking-tight text-balance text-ink transition-colors group-hover:text-cyan sm:text-2xl">
                    {a.title}
                  </h2>
                  <p className="max-w-3xl text-base leading-relaxed text-pretty text-soft">{a.summary}</p>
                  <span className="inline-flex items-center gap-2 font-mono text-[0.6875rem] tracking-[0.14em] text-cyan uppercase">
                    Read the article
                    <ArrowRight className="transition-transform duration-300 group-hover:translate-x-1" />
                  </span>
                </Link>
              </li>
            );
          })}
        </ol>
      </div>
    </>
  );
}
