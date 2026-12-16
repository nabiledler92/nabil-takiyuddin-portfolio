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
};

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
    updated: "2026-11-27",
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
    updated: "2026-11-28",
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
    updated: "2026-12-01",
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
