import type { Metadata } from "next";
import Link from "next/link";
import { AdstockChart, ComparisonChart, SaturationChart, TuningHeatmap } from "@/components/articles/mmm-sheets/Charts";
import { seed1, seed1Fit } from "@/components/articles/mmm-sheets/data";
import { ArticleByline, ArticleSources, KeyFindings } from "@/components/articles/ArticleParts";
import { ArrowLeft, ArrowRight } from "@/components/Icons";
import { JsonLd } from "@/components/JsonLd";
import { getArticle } from "@/content/articles";
import { profile } from "@/content/profile";
import { getCaseStudy } from "@/content/projects";
import { articleLd, dateTime } from "@/lib/jsonld";
import { SITE_NAME } from "@/lib/site";
import { trackAttrs } from "@/lib/track";

const SLUG = "mmm-google-sheets";
const WORKBOOK = "/downloads/mmm-google-sheets-template.xlsx";
const BENCHMARK = "/articles/mmm-benchmark-meridian-pymc";
const article = getArticle(SLUG)!;
const caseStudy = article.caseStudy ? getCaseStudy(article.caseStudy) : undefined;

export const metadata: Metadata = {
  title: article.metaTitle,
  description: article.metaDescription,
  keywords: article.keywords,
  alternates: { canonical: `/articles/${SLUG}` },
  openGraph: {
    type: "article",
    url: `/articles/${SLUG}`,
    siteName: SITE_NAME,
    locale: "en_MY",
    title: article.metaTitle,
    description: article.metaDescription,
    authors: [profile.name],
    publishedTime: dateTime(article.published),
    modifiedTime: dateTime(article.updated),
  },
  twitter: { card: "summary_large_image", title: article.metaTitle, description: article.metaDescription },
};

const toc = [
  { id: "why", label: "Why a spreadsheet" },
  { id: "workbook", label: "The workbook" },
  { id: "carryover", label: "1 · Carryover" },
  { id: "saturation", label: "2 · Saturation" },
  { id: "regression", label: "3 · LINEST" },
  { id: "roi", label: "4 · ROI" },
  { id: "tuning", label: "5 · Decay and K" },
  { id: "compare", label: "Vs Bayesian tools" },
  { id: "limits", label: "Where formulas break" },
  { id: "decisions", label: "Business decisions" },
  { id: "try", label: "Try it" },
  { id: "sources", label: "Sources" },
];

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  const i = String(toc.findIndex((t) => t.id === id) + 1).padStart(2, "0");
  const label = toc.find((t) => t.id === id)?.label;
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="scroll-mt-28" data-reveal>
      <div className="flex items-center gap-4">
        <p className="label label-cyan shrink-0">
          <span className="text-dim">{"// "}</span>
          {i} · {label}
        </p>
        <span aria-hidden="true" className="h-px flex-1 bg-gradient-to-r from-line-strong to-transparent" />
      </div>
      <h2 id={`${id}-title`} className="mt-4 font-display text-2xl font-semibold tracking-tight text-ink sm:text-[2rem]">
        {title}
      </h2>
      <div className="mt-5 space-y-5">{children}</div>
    </section>
  );
}

function P({ children }: { children: React.ReactNode }) {
  return <p className="max-w-3xl text-base leading-relaxed text-pretty text-soft sm:text-lg">{children}</p>;
}

function Bullets({ items }: { items: React.ReactNode[] }) {
  return (
    <ul className="max-w-3xl space-y-3">
      {items.map((n, i) => (
        <li key={i} className="relative pl-5 text-base leading-relaxed text-pretty text-soft sm:text-lg">
          <span aria-hidden="true" className="absolute top-[0.75em] left-0 h-px w-2.5 bg-cyan" />
          {n}
        </li>
      ))}
    </ul>
  );
}

/** A formula as it is typed into the sheet. */
function Formula({ children, where }: { children: string; where: string }) {
  return (
    <figure className="max-w-3xl overflow-x-auto rounded-xl border border-line-strong bg-deep/80 px-4 py-3">
      <code className="font-mono text-sm whitespace-pre text-cyan">{children}</code>
      <figcaption className="mt-1.5 font-mono text-[0.6875rem] tracking-[0.08em] text-muted uppercase">{where}</figcaption>
    </figure>
  );
}

const B = ({ children }: { children: React.ReactNode }) => <strong className="text-ink">{children}</strong>;
const C = ({ children }: { children: React.ReactNode }) => (
  <code className="rounded bg-line/40 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">{children}</code>
);

function DownloadButton({ primary = false }: { primary?: boolean }) {
  return (
    <a
      href={WORKBOOK}
      download
      className={primary ? "btn btn-primary" : "btn btn-ghost"}
      {...trackAttrs("case_study_link_click", { case_study: SLUG, link_type: "download" })}
    >
      Download the workbook (.xlsx) <ArrowRight />
    </a>
  );
}

const ext = "text-cyan underline decoration-line-strong underline-offset-4 hover:decoration-cyan";

export default function MmmSheetsArticle() {
  return (
    <>
      <JsonLd data={articleLd(article)} />
      <article className="relative mx-auto max-w-[1180px] px-5 pt-[calc(var(--nav-h)+2rem)] pb-10 sm:px-8 sm:pt-[calc(var(--nav-h)+3.5rem)]">
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <Link
            href={caseStudy ? `/projects/${caseStudy.slug}` : "/"}
            className="group inline-flex h-10 items-center gap-2.5 rounded-lg border border-line-strong bg-cyan/5 px-3.5 font-mono text-[0.6875rem] tracking-[0.14em] text-cyan uppercase transition-colors hover:border-cyan hover:bg-cyan/10"
          >
            <ArrowLeft className="transition-transform duration-300 group-hover:-translate-x-1" />
            {caseStudy ? `Back to case file ${caseStudy.code}` : "Back to mission control"}
          </Link>
          <nav aria-label="Breadcrumb">
            <ol className="flex flex-wrap items-center gap-2 font-mono text-[0.6875rem] tracking-[0.12em] text-dim uppercase">
              <li>
                <Link href="/" className="transition-colors hover:text-cyan">
                  Home
                </Link>
              </li>
              <li aria-hidden="true">/</li>
              <li>
                <Link href="/articles" className="transition-colors hover:text-cyan">
                  Articles
                </Link>
              </li>
              <li aria-hidden="true">/</li>
              <li aria-current="page" className="text-soft">
                Article
              </li>
            </ol>
          </nav>
        </div>

        <header className="mt-10 sm:mt-14">
          <ArticleByline article={article} kind="Use case" />
          <h1 className="mt-5 max-w-4xl font-display text-[2rem] leading-[1.06] font-semibold tracking-[-0.03em] text-balance text-ink sm:text-5xl lg:text-[3.25rem]">
            {article.title}
          </h1>
          <p
            className="rise mt-6 max-w-3xl text-lg leading-relaxed text-pretty text-soft sm:text-xl"
            style={{ "--d": "100ms" } as React.CSSProperties}
          >
            {article.summary}
          </p>
          <ul className="rise mt-6 flex flex-wrap gap-3" style={{ "--d": "140ms" } as React.CSSProperties}>
            <li>
              <DownloadButton primary />
            </li>
            <li>
              <Link href={BENCHMARK} className="btn btn-ghost">
                The full Meridian vs PyMC-Marketing benchmark <ArrowRight />
              </Link>
            </li>
          </ul>
          <KeyFindings article={article} />
          <p className="rise mt-5 max-w-3xl rounded-xl border border-line bg-cyan/5 px-4 py-3 text-sm leading-relaxed text-soft">
            <span className="font-semibold text-ink">About the data.</span> Everything here is simulated, so the true
            ROI of every channel is known and each answer can be scored. The workbook holds the same synthetic data
            (156 weeks, three channels) and opens in Google Sheets or Excel. It is a companion to{" "}
            <Link href={BENCHMARK} className={ext}>
              the Meridian vs PyMC-Marketing benchmark
            </Link>
            , which uses the same datasets.
          </p>
        </header>

        <div className="mt-16 grid gap-12 sm:mt-20 lg:grid-cols-[11rem_minmax(0,1fr)] lg:gap-16">
          <nav aria-label="On this page" className="hidden lg:block">
            <div className="sticky top-28">
              <p className="label">On this page</p>
              <ol className="mt-4 space-y-1 border-l border-line">
                {toc.map((t, i) => (
                  <li key={t.id}>
                    <a
                      href={`#${t.id}`}
                      className="-ml-px flex items-center gap-3 border-l border-transparent py-1.5 pl-4 font-mono text-[0.6875rem] tracking-[0.12em] text-muted uppercase transition-colors hover:border-cyan hover:text-cyan"
                    >
                      <span className="text-dim tabular-nums">{String(i + 1).padStart(2, "0")}</span>
                      {t.label}
                    </a>
                  </li>
                ))}
              </ol>
            </div>
          </nav>

          <div className="min-w-0 space-y-16 sm:space-y-20">
            <Section id="why" title="Why build an MMM in a spreadsheet?">
              <P>
                Marketing mix models usually arrive as a black box: a Python library, a vendor dashboard, a slide with
                ROIs per channel. Most marketers who act on those numbers have never seen what happens inside. A
                spreadsheet changes that. Every step is a formula you can click on, change and watch ripple through.
              </P>
              <P>
                So I rebuilt the model behind my{" "}
                <Link href={BENCHMARK} className={ext}>
                  Meridian vs PyMC-Marketing benchmark
                </Link>{" "}
                in plain Google Sheets formulas: no add-ons, no code. Then I asked two questions. <B>How does an MMM
                actually work, step by step?</B> And <B>what are the limits of doing it with formulas?</B> Because the
                data is simulated with known true ROIs, the second question has a measurable answer.
              </P>
              <P>
                Short version: the formulas are easy and, tuned well, the sheet comes within about 3 points of the
                Bayesian tools on easy data. But a spreadsheet has no defence against a weak signal, and on a channel
                that was losing money it called the channel profitable in 2 of 5 runs.
              </P>
            </Section>

            <Section id="workbook" title="The workbook: six tabs, one model">
              <div className="overflow-x-auto">
                <table className="viz-table">
                  <thead>
                    <tr>
                      <th>Tab</th>
                      <th>What it does</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>How it works</td>
                      <td>The whole model in plain English, plus a step-by-step guide to the Tuning tab</td>
                    </tr>
                    <tr>
                      <td>Settings</td>
                      <td>The only inputs: decay and K per channel, in yellow cells</td>
                    </tr>
                    <tr>
                      <td>Data</td>
                      <td>156 weeks of simulated spend on YouTube, TikTok and Meta, revenue, trend and seasonality</td>
                    </tr>
                    <tr>
                      <td>Model</td>
                      <td>Adstock and saturation per channel, then fitted revenue and each channel’s contribution</td>
                    </tr>
                    <tr>
                      <td>Results</td>
                      <td>One LINEST regression, ROI per channel with a 90% range, fit and holdout error</td>
                    </tr>
                    <tr>
                      <td>Tuning</td>
                      <td>63 settings for YouTube, with the fit and the ROI each one gives</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <P>
                The model says: revenue each week = baseline (trend and seasonality) + the effect of each channel +
                noise. Each channel’s effect = a coefficient × saturation(adstock(spend)). The regression’s only job
                is to find those coefficients. The rest of this article follows the workbook one step at a time.
              </P>
            </Section>

            <Section id="carryover" title="Step 1: carryover (adstock)">
              <P>
                An ad doesn’t stop working the week it runs. People remember it, search later, come back.{" "}
                <a href="https://developers.google.com/meridian/docs/advanced-modeling/media-saturation-lagging" target="_blank" rel="noopener noreferrer" className={ext}>
                  Adstock
                </a>{" "}
                captures that with one recursive formula, filled down the Model tab:
              </P>
              <Formula where="Model tab, columns B–D">{"=(1-decay)*spend this week + decay*adstock last week"}</Formula>
              <P>
                With decay 0.6, 60% of last week’s pressure carries into this week. The <C>(1-decay)</C> keeps adstock
                in the same units as spend, so the next step’s K stays comparable across channels.
              </P>
              <AdstockChart />
            </Section>

            <Section id="saturation" title="Step 2: diminishing returns (saturation)">
              <P>
                Doubling a budget rarely doubles results: the most responsive people see the ad first. The workbook
                uses a Hill curve with slope 1, the simplest form:
              </P>
              <Formula where="Model tab, columns E–G">{"=adstock/(adstock+K)"}</Formula>
              <P>
                It runs from 0 to 1. <B>K is the adstock level where the channel gives half its maximum effect.</B> On
                the Settings tab K is set as a multiple of the channel’s average weekly spend, so “K × 1” means a
                normal week already reaches half the maximum.
              </P>
              <SaturationChart />
            </Section>

            <Section id="regression" title="Step 3: one regression with LINEST">
              <P>
                With each channel turned into a 0-to-1 saturated series, revenue becomes a straight-line problem.
                One array formula,{" "}
                <a href="https://support.google.com/docs/answer/3094249" target="_blank" rel="noopener noreferrer" className={ext}>
                  LINEST
                </a>
                , fits it on the first 143 weeks; the last 13 are held out to test prediction:
              </P>
              <Formula where="Results tab, yellow block">{"=LINEST(Model!M2:M144, Model!E2:L144, TRUE, TRUE)"}</Formula>
              <P>Three spreadsheet gotchas worth knowing before you trust the output:</P>
              <Bullets
                items={[
                  <>
                    <B>LINEST returns coefficients in reverse column order</B>, with the intercept last. The first
                    output column is cos2, the last input column. The Results tab labels each one so you don’t have to
                    count.
                  </>,
                  <>
                    <B>The #N/A cells are normal.</B> With the statistics flag on, LINEST fills only the first two
                    columns of its last three rows (R², F, sums of squares).
                  </>,
                  <>
                    <B>It is ordinary least squares, nothing more.</B> A coefficient can come out negative, which
                    would mean “these ads reduced revenue”. Nothing in the sheet stops that.
                  </>,
                ]}
              />
            </Section>

            <Section id="roi" title="Step 4: from coefficients to ROI">
              <P>A channel’s contribution is its coefficient times its saturated series; ROI divides that by spend:</P>
              <Formula where="Results tab">{"Contribution = coefficient × SUM(saturated)      ROI = contribution / SUM(spend)"}</Formula>
              <P>
                ROI 1.8 means each unit spent brought back 1.8 in revenue; below 1.0 the channel loses money. The 90%
                range is the coefficient ± 1.645 standard errors from LINEST. On the workbook’s data (seed 1), with the
                best-fit settings filled in:
              </P>
              <div className="overflow-x-auto">
                <table className="viz-table">
                  <caption className="mb-3 text-left text-sm text-muted">
                    Seed 1 of the synthetic data. Meridian and PyMC-Marketing are their estimates on the same data.
                  </caption>
                  <thead>
                    <tr>
                      <th>Channel</th>
                      <th>True ROI</th>
                      <th>Sheet ROI</th>
                      <th>Sheet 90% range</th>
                      <th>Meridian</th>
                      <th>PyMC-Marketing</th>
                    </tr>
                  </thead>
                  <tbody>
                    {seed1.map((r) => (
                      <tr key={r.channel}>
                        <td>{r.channel}</td>
                        <td>{r.truth.toFixed(2)}</td>
                        <td>{r.sheet.toFixed(2)}</td>
                        <td>
                          {r.low.toFixed(2)} to {r.high.toFixed(2)}
                          {r.truth < r.low || r.truth > r.high ? " (misses the truth)" : ""}
                        </td>
                        <td>{r.meridian.toFixed(2)}</td>
                        <td>{r.pymc.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <P>
                The fit looks excellent: R² {seed1Fit.r2} on training weeks and {seed1Fit.holdout}% error on the 13
                held-out weeks, as good as either Bayesian tool. Yet YouTube is 17% too high, and Meta’s range sits
                entirely above its true ROI. A good fit is not a correct ROI, and the next step shows why.
              </P>
            </Section>

            <Section id="tuning" title="Step 5: choosing decay and K, where it gets hard">
              <P>
                LINEST can only find coefficients. It cannot choose each channel’s decay and K, and those drive the
                answer more than anything else. In a spreadsheet the options are trial and error, or the Solver add-on
                set to maximise R². The workbook’s Tuning tab shows what that search looks like for YouTube: every
                pair of decay and K, each one a full model run.
              </P>
              <TuningHeatmap />
              <P>
                The left grid barely moves: R² stays between 0.907 and 0.927 across the whole grid. The right grid
                swings from 0.73 to 6.35. <B>26 of the 63 settings fit within 0.005 R² of the best, and their YouTube
                ROIs range from 1.25 to 3.35</B> against a truth of 1.8. Decay 0.4 with K × 3 and decay 0.7 with K ×
                0.75 fit almost identically (0.9223 vs 0.9235) but give ROIs of 1.25 and 2.89.
              </P>
              <P>
                The reason: decay and K can stand in for each other. High carryover with gentle saturation looks much
                like low carryover with fast saturation in a weekly revenue line, and the noise is bigger than the
                difference. The data can’t pin both down, so the fit is flat while the ROI is not. Solver picks one
                cell and reports its ROI as if it were certain.
              </P>
              <p className="max-w-3xl rounded-xl border border-line bg-cyan/5 px-4 py-3 text-sm leading-relaxed text-soft">
                <span className="font-semibold text-ink">Try it in the workbook.</span> Set <C>Settings!B4</C> to 0.4
                and <C>C4</C> to 3, then to 0.7 and 0.75. <C>Results!B19</C> (R²) barely moves while{" "}
                <C>Results!G13</C> (YouTube ROI) jumps.
              </p>
            </Section>

            <Section id="compare" title="How the spreadsheet compares with Meridian and PyMC-Marketing">
              <P>
                I ran the spreadsheet model on the same 10 synthetic datasets as the benchmark of{" "}
                <a href="https://github.com/google/meridian" target="_blank" rel="noopener noreferrer" className={ext}>
                  Meridian
                </a>{" "}
                and{" "}
                <a href="https://github.com/pymc-labs/pymc-marketing" target="_blank" rel="noopener noreferrer" className={ext}>
                  PyMC-Marketing
                </a>
                , in three versions:{" "}
                <B>one guess</B> (decay 0.5 and K = average spend for every channel), <B>tuned</B> (the grid search,
                which is what Solver does), and <B>true settings</B> (the simulator’s real decay and K, a ceiling
                nobody can reach on real data).
              </P>
              <ComparisonChart />
              <Bullets
                items={[
                  <>
                    <B>On easy data, a tuned sheet comes close:</B> 13.4% error against 10.2% for Meridian and 10.4%
                    for PyMC-Marketing, with the same channel ranking every time and as good a holdout fit.
                  </>,
                  <>
                    <B>Decay and K matter more than the regression.</B> With one guess for every channel the error is
                    47.8%. Tuning them is most of the work.
                  </>,
                  <>
                    <B>Its ranges are overconfident.</B> They treat decay and K as known, so the truth falls inside
                    them in 9 of 15 cases at best, against 13 of 15 for both Bayesian tools.
                  </>,
                  <>
                    <B>Tuning for fit breaks on a weak channel.</B> With YouTube’s true ROI at 0.4, the grid search
                    chased R² to the corner of the grid (decay 0.8, K × 0.25). In 2 of 5 runs it then put YouTube at
                    1.75 and 1.99: a money-losing channel called profitable. Mean error rose to 61.3%. Meridian’s
                    default prior pulled the same channel to 0.58 at worst, still below break-even.
                  </>,
                ]}
              />
            </Section>

            <Section id="limits" title="Where formulas break">
              <P>
                The formulas themselves are right. What a spreadsheet lacks is everything around them that protects
                an answer when the data is weak:
              </P>
              <div className="overflow-x-auto">
                <table className="viz-table">
                  <thead>
                    <tr>
                      <th>Limit</th>
                      <th>What happens in the sheet</th>
                      <th>What Meridian and PyMC-Marketing do instead</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Honest ranges</td>
                      <td>The 90% range treats decay and K as known, so it is too narrow</td>
                      <td>Sample decay and K along with the coefficients, so every setting that fits feeds the range</td>
                    </tr>
                    <tr>
                      <td>Runaway settings</td>
                      <td>Maximising R² can land on an extreme corner of the grid</td>
                      <td>Priors down-weight implausible decay and saturation</td>
                    </tr>
                    <tr>
                      <td>Experiments</td>
                      <td>No way to feed in a lift test</td>
                      <td>Lift tests become priors, which cut error to 6.6–8.7% in the benchmark</td>
                    </tr>
                    <tr>
                      <td>Constraints</td>
                      <td>A coefficient can turn negative (“ads reduced revenue”)</td>
                      <td>Media effects are constrained to be positive</td>
                    </tr>
                    <tr>
                      <td>Markets</td>
                      <td>One national regression</td>
                      <td>Hierarchical models by market, which made a channel readable in the real-campaign test</td>
                    </tr>
                    <tr>
                      <td>Search</td>
                      <td>63 settings for one channel needs code or Solver; the sheet can’t rerun itself</td>
                      <td>Explore all channels’ settings together, automatically</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </Section>

            <Section id="decisions" title="What it means for business decisions">
              <P>
                A spreadsheet MMM is a good teacher and a risky decision-maker. The danger is not that its numbers
                look wrong; it’s that they look exactly as confident as a correct model’s, with a tidy R² and a narrow
                range, right when the signal is weakest.
              </P>
              <div className="overflow-x-auto">
                <table className="viz-table">
                  <thead>
                    <tr>
                      <th>Use</th>
                      <th>Spreadsheet?</th>
                      <th>Why</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Teaching the team how an MMM works</td>
                      <td>Yes</td>
                      <td>Every step is visible and editable; nobody needs Python</td>
                    </tr>
                    <tr>
                      <td>Sanity-checking a vendor’s or a Bayesian model’s ROIs</td>
                      <td>Yes</td>
                      <td>If the sheet and the model disagree wildly on a strong channel, ask why</td>
                    </tr>
                    <tr>
                      <td>Ranking strong, well-funded channels</td>
                      <td>With care</td>
                      <td>On easy data it ranked channels correctly every time, within about 3 points of the Bayesian tools</td>
                    </tr>
                    <tr>
                      <td>Cutting or keeping a weak channel</td>
                      <td>No</td>
                      <td>It called a money-losing channel profitable in 2 of 5 runs</td>
                    </tr>
                    <tr>
                      <td>Moving budget on a single ROI number</td>
                      <td>No</td>
                      <td>Settings that fit equally well gave ROIs from 1.25 to 3.35 for one channel</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <P>
                If you do use a spreadsheet MMM for a real decision, report <B>the range of ROIs across every setting
                that fits nearly as well as the best</B>, not the best cell alone. And when a channel’s decision
                matters, run a lift test: that is what fixed both Bayesian tools in{" "}
                <Link href={BENCHMARK} className={ext}>
                  the benchmark
                </Link>
                .
              </P>
            </Section>

            <Section id="try" title="Try it yourself">
              <Bullets
                items={[
                  <>
                    <B>Google Sheets:</B> download the workbook, then File › Import › Upload, and choose “Replace
                    spreadsheet” or “Insert new sheet(s)”. The LINEST array recalculates on its own.
                  </>,
                  <>
                    <B>Excel:</B> open it directly. It recalculates to exactly the numbers in this article.
                  </>,
                  <>
                    <B>Solver:</B> in Google Sheets, Extensions › Add-ons › Solver. Set <C>Results!B19</C> to Max by
                    changing <C>Settings!B4:C6</C>, with decay between 0 and 0.9 and K multiple between 0.1 and 5. Then
                    try the Tuning tab’s near-ties and watch the ROI move.
                  </>,
                ]}
              />
              <div className="flex flex-wrap gap-3">
                <DownloadButton primary />
                {caseStudy ? (
                  <Link href={`/projects/${caseStudy.slug}`} className="btn btn-ghost">
                    Case file {caseStudy.code} <ArrowRight />
                  </Link>
                ) : null}
              </div>
              <p className="max-w-3xl text-sm leading-relaxed text-muted">
                Synthetic data only. Model: geometric adstock, Hill saturation (slope 1), ordinary least squares. The
                simulator uses the same Hill curve, which flatters the “true settings” version. Not affiliated with or
                endorsed by Google or PyMC Labs.
              </p>
            </Section>

            <Section id="sources" title="Sources and further reading">
              <ArticleSources article={article} />
            </Section>
          </div>
        </div>

        <nav aria-label="More" className="mt-20 flex flex-wrap gap-3 border-t border-line pt-10 sm:mt-28">
          <Link href="/" className="btn btn-ghost">
            <ArrowLeft /> Back to mission control
          </Link>
          <Link href={BENCHMARK} className="btn btn-ghost">
            Meridian vs PyMC-Marketing benchmark <ArrowRight />
          </Link>
          <Link href="/#contact" className="btn btn-primary">
            Contact Nabil <ArrowRight />
          </Link>
        </nav>
      </article>
    </>
  );
}
