import { caseStudies, moreProjects } from "@/content/projects";
import type { ProjectEntry } from "@/lib/findProjects";
import { absoluteUrl } from "@/lib/site";

export const dynamic = "force-static";

/** /projects.json: every project, loaded by the WebMCP tool only when an AI assistant calls it. */
export function GET() {
  const entries: ProjectEntry[] = [
    ...caseStudies.map((c) => ({
      title: c.title,
      type: "Case study" as const,
      url: absoluteUrl(`/projects/${c.slug}`),
      summary: c.summary,
      result: `${c.highlight.value} ${c.highlight.label}`,
      topics: c.tags,
      tools: c.tools,
      keywords: c.keywords,
    })),
    ...moreProjects.map((p) => ({
      title: p.title,
      type: "Smaller project" as const,
      url: absoluteUrl("/#projects"),
      summary: p.summary,
      result: p.result,
      topics: p.tags,
      tools: p.tools,
    })),
  ];
  return Response.json(entries, {
    headers: { "Cache-Control": "public, max-age=3600, s-maxage=86400", "X-Robots-Tag": "noindex" },
  });
}
