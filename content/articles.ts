/**
 * Long-form articles. Each one has its own page under app/articles/<slug>/page.tsx;
 * this list feeds the sitemap, /llms.txt, JSON-LD and the link from the related case study.
 */
export type Article = {
  slug: string;
  title: string;
  /** Shorter name for links and breadcrumbs. */
  shortTitle: string;
  /** 50–60 characters. */
  metaTitle: string;
  /** 150–160 characters. */
  metaDescription: string;
  /** One or two sentences for the page intro and /llms.txt. */
  summary: string;
  /** Human-readable publish date, e.g. "November 2026". */
  date: string;
  /** First published (YYYY-MM-DD). */
  published: string;
  /** Last time the article changed (YYYY-MM-DD); used as the sitemap lastmod. */
  updated: string;
  /** Slug of the case study this article expands on, if any. */
  caseStudy?: string;
  keywords: string[];
  /** The main results, shown at the top of the page. Every number must also appear in the article. */
  findings: string[];
  /** What the article is about, for JSON-LD; url is a page that identifies the topic. */
  topics: { name: string; url: string }[];
  /** External sources listed at the end of the page and cited in JSON-LD. */
  sources: { name: string; url: string; note: string }[];
};

/** Renders of a chart from each article, for JSON-LD: public/images/articles/<slug>/chart-<ratio>.png. */
export const CHART_RATIOS = ["16x9", "4x3", "1x1"] as const;

export const articles: Article[] = [
  {
    slug: "auto-ontology-marketing-crm",
    title: "Can an AI Ontology Layer Answer Marketing Funnel Questions? From 3 to 8 Correct out of 8 on CRM Data",
    shortTitle: "Auto Ontology use case: marketing funnel on CRM data",
    metaTitle: "Use Case: AI Ontology for CRM Funnels | Nabil Takiyuddin",
    metaDescription:
      "NVIDIA Auto Ontology on CRM funnel data: the same question, asked 8 times per setup, went from 3 to 8 correct once the rules moved into database views.",
    summary:
      "I tested whether NVIDIA Auto Ontology could answer marketing funnel questions on a real CRM export, correctly and every time. Longer descriptions and a bigger model only helped partly; removing choices from the AI took the same question from 3 of 8 to 8 of 8 correct. Plus a side test of Kumo Engine for lead scoring.",
    date: "November 2026",
    published: "2026-11-25",
    updated: "2026-12-30",
    caseStudy: "auto-ontology-marketing-crm",
    keywords: [
      "NVIDIA Auto Ontology",
      "ontology",
      "semantic layer",
      "marketing funnel",
      "CRM analytics",
      "text-to-SQL",
      "LLM evaluation",
      "Kumo Engine",
      "lead scoring",
      "data-driven decision making",
      "use case",
    ],    findings: [
      "The same funnel question, asked 8 times per setup, went from 3 correct answers to 8 out of 8.",
      "Longer descriptions and a bigger model only helped partly. The best setup without the new views scored 6 of 8.",
      "What worked was removing choices: narrow metrics, database views with the rules built in, and two confusing tables hidden.",
      "The fix carried over to 17 plain-language questions on the real data, from 15 to 17 correct, and the median answer time fell from 59.5 to 21 seconds.",
      "It is not production-ready: 8 runs per setup is a small sample, and the SQL behind each answer still needs a human check.",
    ],
    topics: [
      { name: "NVIDIA Auto Ontology", url: "https://github.com/NVIDIA/auto-ontology" },
      { name: "Semantic layer", url: "https://en.wikipedia.org/wiki/Semantic_layer" },
      { name: "Customer relationship management", url: "https://en.wikipedia.org/wiki/Customer_relationship_management" },
    ],
    sources: [
      {
        name: "NVIDIA Auto Ontology on GitHub",
        url: "https://github.com/NVIDIA/auto-ontology",
        note: "the open-source tool tested here.",
      },
      {
        name: "Synthetic CRM and test log on GitHub",
        url: "https://github.com/nabiledler92/auto-ontology-marketing-showcase",
        note: "my code for this article: the data generator, funnel SQL, views and anonymized results.",
      },
    ],

  },
  {
    slug: "mmm-benchmark-meridian-pymc",
    title: "Can You Trust a Marketing Mix Model? Benchmarking Google Meridian and PyMC-Marketing on Known ROIs",
    shortTitle: "MMM benchmark: Meridian vs PyMC-Marketing",
    metaTitle: "Meridian vs PyMC-Marketing MMM Benchmark | Nabil Takiyuddin",
    metaDescription:
      "Meridian vs PyMC-Marketing on simulated data with known ROIs: a tie out of the box, prior bias at low ROI, 7–9% error with lift tests, and a real campaign test.",
    summary:
      "I benchmarked Google Meridian against PyMC-Marketing on simulated data where the true ROIs were known. Out of the box they tied; a low-ROI channel exposed Meridian's default prior; the same lift tests cut both to 7–9% error. Then a real music-video campaign turned out to be unmeasurable by design, which became a measurement playbook.",
    date: "November 2026",
    published: "2026-11-28",
    updated: "2026-12-30",
    caseStudy: "mmm-benchmark-meridian-pymc",
    keywords: [
      "marketing mix modeling",
      "MMM",
      "Google Meridian",
      "PyMC-Marketing",
      "Bayesian MMM",
      "ROI",
      "lift test",
      "incrementality",
      "media measurement",
      "simulation benchmark",
      "music marketing",
    ],    findings: [
      "Out of the box the tools tied: mean ROI error was 10.2% for Meridian and 10.4% for PyMC-Marketing.",
      "A good fit did not prove the ROIs. Both predicted held-out revenue within about 2.5%, yet their ROIs for one channel differed by up to 25%.",
      "On a channel with a true ROI of 0.4, Meridian’s default prior pulled the estimate up to 0.58.",
      "The same lift tests cut the error to 6.6% for Meridian and 8.7% for PyMC-Marketing, or 7.0% with matching Hill curves.",
      "Meridian fitted about 5x faster on CPU: 14–17 seconds per run against 60–90 seconds.",
      "On a real campaign’s spend schedule, TikTok was measurable, Meta was unclear and YouTube was effectively not, because it started on release day.",
    ],
    topics: [
      { name: "Marketing mix modeling", url: "https://en.wikipedia.org/wiki/Marketing_mix_modeling" },
      { name: "Google Meridian", url: "https://github.com/google/meridian" },
      { name: "PyMC-Marketing", url: "https://github.com/pymc-labs/pymc-marketing" },
    ],
    sources: [
      {
        name: "Google Meridian on GitHub",
        url: "https://github.com/google/meridian",
        note: "version 2.2 was used here.",
      },
      {
        name: "Meridian: default prior distributions",
        url: "https://developers.google.com/meridian/docs/advanced-modeling/default-prior-distributions",
        note: "the default ROI prior that pulled the low-ROI channel up.",
      },
      {
        name: "Meridian: calibrate treatment priors",
        url: "https://developers.google.com/meridian/docs/advanced-modeling/roi-priors-and-calibration",
        note: "how experiment results become ROI priors.",
      },
      {
        name: "Meridian: media saturation and lagging",
        url: "https://developers.google.com/meridian/docs/advanced-modeling/media-saturation-lagging",
        note: "the adstock and Hill functions.",
      },
      {
        name: "PyMC-Marketing on GitHub",
        url: "https://github.com/pymc-labs/pymc-marketing",
        note: "version 0.19 was used here.",
      },
      {
        name: "PyMC-Marketing: lift test calibration",
        url: "https://www.pymc-marketing.io/en/stable/notebooks/mmm/mmm_lift_test.html",
        note: "how lift tests are added to the model as points on the saturation curve.",
      },
      {
        name: "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects",
        url: "https://research.google/pubs/bayesian-methods-for-media-mix-modeling-with-carryover-and-shape-effects/",
        note: "the Google research paper on modeling carryover and diminishing returns together.",
      },
    ],

  },
  {
    slug: "mmm-google-sheets",
    title: "A Marketing Mix Model in Google Sheets: How It Works, and Where Formulas Break",
    shortTitle: "MMM in Google Sheets",
    metaTitle: "Marketing Mix Model in Google Sheets | Nabil Takiyuddin",
    metaDescription:
      "Build an MMM from Google Sheets formulas: adstock, saturation, LINEST and ROI, scored on data with known ROIs. Close on easy data, misleading on a weak channel.",
    summary:
      "I rebuilt a marketing mix model from plain Google Sheets formulas (carryover, diminishing returns, one LINEST) and scored it on data where the true ROIs are known. Tuned, it came within about 3 points of Meridian and PyMC-Marketing on easy data. On a weak, money-losing channel it called the channel profitable in 2 of 5 runs. Free workbook included.",
    date: "December 2026",
    published: "2026-12-01",
    updated: "2026-12-30",
    caseStudy: "mmm-benchmark-meridian-pymc",
    keywords: [
      "marketing mix modeling",
      "MMM",
      "Google Sheets",
      "spreadsheet MMM",
      "adstock",
      "saturation",
      "LINEST",
      "ROI",
      "Google Meridian",
      "PyMC-Marketing",
      "marketing analytics tutorial",
    ],    findings: [
      "A marketing mix model fits in a spreadsheet: one formula for carryover, one for diminishing returns and one LINEST regression.",
      "Tuned on easy data, it came close to the Bayesian tools: 13.4% mean ROI error, against 10.2% for Meridian and 10.4% for PyMC-Marketing.",
      "The fit cannot choose the settings. 26 of 63 fitted almost equally well, but gave YouTube ROIs from 1.25 to 3.35 against a true 1.8.",
      "On a money-losing channel with a true ROI of 0.4, it called the channel profitable in 2 of 5 runs.",
      "Use it to teach the method or sanity-check another model, not to decide whether to cut a weak channel.",
    ],
    topics: [
      { name: "Marketing mix modeling", url: "https://en.wikipedia.org/wiki/Marketing_mix_modeling" },
      { name: "Google Sheets", url: "https://en.wikipedia.org/wiki/Google_Sheets" },
      { name: "Adstock", url: "https://en.wikipedia.org/wiki/Advertising_adstock" },
    ],
    sources: [
      {
        name: "Google Sheets: LINEST function",
        url: "https://support.google.com/docs/answer/3094249",
        note: "syntax and the statistics it returns.",
      },
      {
        name: "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects",
        url: "https://research.google/pubs/bayesian-methods-for-media-mix-modeling-with-carryover-and-shape-effects/",
        note: "the Google research paper on modeling carryover and diminishing returns together.",
      },
      {
        name: "Meridian: media saturation and lagging",
        url: "https://developers.google.com/meridian/docs/advanced-modeling/media-saturation-lagging",
        note: "the adstock and Hill functions.",
      },
      {
        name: "Meridian: default prior distributions",
        url: "https://developers.google.com/meridian/docs/advanced-modeling/default-prior-distributions",
        note: "the priors that keep implausible settings in check.",
      },
      {
        name: "PyMC-Marketing: end-to-end MMM example",
        url: "https://www.pymc-marketing.io/en/stable/notebooks/mmm/mmm_example.html",
        note: "the library’s own walkthrough of a full model.",
      },
      {
        name: "PyMC-Marketing: lift test calibration",
        url: "https://www.pymc-marketing.io/en/stable/notebooks/mmm/mmm_lift_test.html",
        note: "how lift tests are added to the model as points on the saturation curve.",
      },
    ],

  },
];

export function getArticle(slug: string): Article | undefined {
  return articles.find((a) => a.slug === slug);
}

/** Every article that expands on a case study, the main one first. */
export function articlesForCaseStudy(caseSlug: string): Article[] {
  return articles.filter((a) => a.caseStudy === caseSlug);
}
