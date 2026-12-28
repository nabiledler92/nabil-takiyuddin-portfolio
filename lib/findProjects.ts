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

/** Short words ("r", "bi", "ga4") must match exactly; longer ones also match "forecast" to "forecasting". */
function hits(term: string, list: string[]): boolean {
  return list.some((w) => w === term || (term.length > 3 && w.startsWith(term)) || (w.length > 4 && term.startsWith(w)));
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

  const terms = [...new Set(words(query))].filter((w) => !FILLER.has(w));
  const indexed = all.map((p) => ({
    p,
    // The last part of the address often names the subject, e.g. "food-insecurity-forecasting".
    strong: words([p.title, p.url.split("/").pop(), ...p.tools, ...p.topics].join(" ")),
    weak: words([p.summary, p.result ?? "", ...(p.keywords ?? [])].join(" ")),
  }));
  const weighted = terms.map((term) => {
    const found = indexed.filter((x) => hits(term, x.strong) || hits(term, x.weak)).length;
    return { term, weight: Math.log(1 + all.length / Math.max(found, 1)) };
  });

  const matches = indexed
    .filter(({ p }) => !topic || p.topics.some((t) => t === topic))
    .map(({ p, strong, weak }) => ({
      p,
      score: weighted.reduce((n, { term, weight }) => n + weight * (hits(term, strong) ? 2 : hits(term, weak) ? 1 : 0), 0),
    }))
    .filter(({ score }) => !terms.length || score > 0)
    .sort((a, b) => b.score - a.score);

  const hint = !matches.length
    ? `No match. Try another word, or one of these topics: ${topics.join(", ")}.`
    : matches.length > MAX_RESULTS
      ? `Showing the best ${MAX_RESULTS}. Add a query or topic to narrow the list.`
      : "";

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
