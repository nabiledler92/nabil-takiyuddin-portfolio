import type { MetadataRoute } from "next";
import { articles } from "@/content/articles";
import { profile } from "@/content/profile";
import { caseStudies } from "@/content/projects";
import { absoluteUrl } from "@/lib/site";

/**
 * Dates come from the content files. Fixed dates matter: if lastmod changed on
 * every deploy, Google would learn to ignore it.
 */
export default function sitemap(): MetadataRoute.Sitemap {
  // The home page lists every case study, so it changes when any of them does.
  const homeUpdated = [profile.updated, ...caseStudies.map((c) => c.updated)].sort().at(-1)!;
  return [
    { url: absoluteUrl("/"), lastModified: homeUpdated, changeFrequency: "monthly", priority: 1 },
    ...caseStudies.map((c) => ({
      url: absoluteUrl(`/projects/${c.slug}`),
      lastModified: c.updated,
      changeFrequency: "yearly" as const,
      priority: 0.8,
    })),
    {
      url: absoluteUrl("/articles"),
      lastModified: articles.map((a) => a.updated).sort().at(-1)!,
      changeFrequency: "monthly" as const,
      priority: 0.8,
    },
    ...articles.map((a) => ({
      url: absoluteUrl(`/articles/${a.slug}`),
      lastModified: a.updated,
      changeFrequency: "yearly" as const,
      priority: 0.7,
    })),
  ];
}
