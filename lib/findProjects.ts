import type { ProjectTag } from "@/content/projects";

/** One project as served by /projects.json and returned to AI assistants. */
export type ProjectEntry = {
  title: string;
  type: "Case study" | "Smaller project";
  url: string;
  summary: string;
  result?: string;
  topics: ProjectTag[];
  tools: string[];
  keywords?: string[];
};

export type FindProjectsInput = { query?: unknown; topic?: unknown };

const MAX_RESULTS = 8;

/** Results scoring below this share of the best one are dropped: they match only a minor word. */
const MIN_SHARE = 0.45;

/** A related word counts for less than the word that was asked for. */
const RELATED_SHARE = 0.6;

/** Phrases that the projects write another way. */
const PHRASES: [RegExp, string][] = [
  [/\bmachine[ -]learning\b/gi, "ml"],
  [/\bbusiness[ -]intelligence\b/gi, "bi"],
  [/\bf ?& ?b\b/gi, "food"],
  [/\be-?commerce\b/gi, "commerce"],
  [/\bgoogle ads\b/gi, "ads"],
];

/** What people may ask for, and the words the projects use for it. One-way: "coffee" is not "food". */
const RELATED = new Map(
  Object.entries({
    "ad ads advert advertising ppc": "ads campaign",
    "campaign campaigns": "ads",
    "measurement measuring": "attribution roi",
    "farm farms farmer farmers farming agricultural agriculture": "agriculture crop",
    "food beverage beverages cafe coffee restaurant restaurants": "kopi",
    "health healthcare medical medicine disease": "health fertility tuberculosis",
    "forecast forecasting forecasts prediction predictions predicting": "forecasting predict predictive",
    "retail retailer shop shops store stores": "supermarket grocer commerce",
    "hr staff workforce": "employee",
    "spreadsheet spreadsheets excel": "sheets",
    "sustainability sustainable environment environmental": "esg air",
    "chatbot chatbots llms genai": "llm assistant",
    "map maps gis": "mapping maps geospatial",
    "visualization visualizations visualisations": "visualisation dashboard",
    "optimization optimizing": "optimisation",
    "optimisation optimising": "optimization",
    "modeling": "modelling",
    "modelling": "modeling",
  }).flatMap(([asked, used]) => asked.split(" ").map((w) => [w, used.split(" ")] as const)),
);

/** Words that say nothing about which project is wanted ("show me his work with Python"). */
const FILLER = new Set(
  "a about all an and any are by case did do does etc find for from has have he her his i in is it me my nabil nabil's of on or project projects show some studies study that the their they this to used uses using was what which with work worked".split(
    " ",
  ),
);

/** Lowercase words, keeping "+", "#", "'" and inner dots so "c++" and "node.js" survive. */
function words(text: string): string[] {
  return text.toLowerCase().match(/[\p{L}\p{N}][\p{L}\p{N}+#'.]*/gu)?.map((w) => w.replace(/[.']+$/, "")) ?? [];
}

/** Short words ("r", "bi", "ga4") must match exactly, or as a plural; longer ones also match "forecast" to "forecasting". */
function hits(term: string, list: string[]): boolean {
  return list.some((w) => w === term || (w.length > 2 && term === `${w}s`) || (term.length > 3 && w.startsWith(term)) || (w.length > 4 && term.startsWith(w)));
}

/**
 * Best matches first; rare words count for more than common ones such as "Python".
 * An empty query lists everything in the topic. Problems come back as a `hint`, not an
 * exception, because Chrome hides exception messages from the assistant.
 */
export function findProjects(all: ProjectEntry[], topics: readonly string[], input: FindProjectsInput) {
  const query = typeof input.query === "string" ? input.query : "";
  const wanted = typeof input.topic === "string" ? input.topic.trim().toLowerCase() : "";
  const topic = topics.find((t) => t.toLowerCase() === wanted);
  if (wanted && !topic) {
    return { totalMatches: 0, projects: [], hint: `Unknown topic. Use one of: ${topics.join(", ")}.` };
  }

  const terms = [...new Set(words(PHRASES.reduce((q, [from, to]) => q.replace(from, to), query)))].filter((w) => !FILLER.has(w));
  const indexed = all.map((p) => ({
    p,
    // The last part of the address often names the subject, e.g. "food-insecurity-forecasting".
    strong: words([p.title, p.url.split("/").pop(), ...p.tools, ...p.topics].join(" ")),
    weak: words([p.summary, p.result ?? "", ...(p.keywords ?? [])].join(" ")),
  }));
  /** 2 for a title, address, tool or topic; 1 for the description; less for a related word; 0 for no match. */
  const strength = (term: string, { strong, weak }: { strong: string[]; weak: string[] }) => {
    const direct = hits(term, strong) ? 2 : hits(term, weak) ? 1 : 0;
    const related = RELATED.get(term) ?? [];
    const indirect = related.some((w) => hits(w, strong)) ? 2 : related.some((w) => hits(w, weak)) ? 1 : 0;
    return Math.max(direct, indirect * RELATED_SHARE);
  };
  const weighted = terms.map((term) => {
    const found = indexed.filter((x) => strength(term, x) > 0).length;
    return { term, found, weight: Math.log(1 + all.length / Math.max(found, 1)) };
  });

  const scored = indexed
    .filter(({ p }) => !topic || p.topics.some((t) => t === topic))
    .map((x) => ({ p: x.p, score: weighted.reduce((n, { term, weight }) => n + weight * strength(term, x), 0) }))
    .sort((a, b) => b.score - a.score);
  const best = scored[0]?.score ?? 0;
  const matches = terms.length ? scored.filter(({ score }) => score > 0 && score >= best * MIN_SHARE) : scored;

  const unknown = weighted.filter(({ found }) => !found).map(({ term }) => `"${term}"`);
  const hint = !matches.length
    ? `No match. Try another word, or one of these topics: ${topics.join(", ")}.`
    : [
        unknown.length && `No project mentions ${unknown.join(" or ")}; these match only the other words.`,
        matches.length > MAX_RESULTS && `Showing the best ${MAX_RESULTS}. Add a query or topic to narrow the list.`,
      ]
        .filter(Boolean)
        .join(" ");

  return {
    totalMatches: matches.length,
    projects: matches.slice(0, MAX_RESULTS).map(({ p }) => ({
      title: p.title,
      type: p.type,
      url: p.url,
      summary: p.summary,
      ...(p.result ? { result: p.result } : {}),
      topics: p.topics,
      tools: p.tools,
    })),
    ...(hint ? { hint } : {}),
  };
}
