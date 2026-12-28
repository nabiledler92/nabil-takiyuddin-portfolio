"use client";

import { useEffect } from "react";
import { findProjects, type FindProjectsInput, type ProjectEntry } from "@/lib/findProjects";
import { track } from "@/lib/track";

/** The small part of the WebMCP draft API used here: https://developer.chrome.com/docs/ai/webmcp */
type ModelContext = {
  registerTool(
    tool: {
      name: string;
      description: string;
      inputSchema: object;
      annotations: { readOnlyHint: boolean };
      execute(input: FindProjectsInput | undefined, options?: { signal?: AbortSignal }): Promise<unknown>;
    },
    options: { signal: AbortSignal },
  ): Promise<void> | void;
};

/**
 * Trial: offers a read-only "find_projects" tool to AI assistants in browsers that support
 * WebMCP. Everywhere else `document.modelContext` is missing and this does nothing.
 */
export function WebMcpTools({ topics }: { topics: readonly string[] }) {
  useEffect(() => {
    const modelContext = (document as Document & { modelContext?: ModelContext }).modelContext;
    if (!modelContext) return;
    const controller = new AbortController();

    async function register(context: ModelContext) {
      await context.registerTool(
        {
          name: "find_projects",
          description:
            "Searches Nabil Takiyuddin's portfolio projects by skill, tool, industry or subject, and returns each match's summary, result, tools and link.",
          inputSchema: {
            type: "object",
            properties: {
              query: {
                type: "string",
                description: 'What to look for, in plain words, such as "Python forecasting" or "Google Ads". Leave empty to list all.',
              },
              topic: { type: "string", enum: topics, description: "Limits results to one topic." },
            },
          },
          annotations: { readOnlyHint: true },
          async execute(input, options) {
            const res = await fetch("/projects.json", { signal: options?.signal });
            if (!res.ok) throw new Error("The project list could not be loaded. Try again in a moment.");
            const found = findProjects((await res.json()) as ProjectEntry[], topics, input ?? {});
            // Counts only: what the visitor asked for is never sent to analytics.
            track("webmcp_find_projects", { results: found.totalMatches });
            return found;
          },
        },
        { signal: controller.signal },
      );
    }

    // An experimental API must never break the page.
    register(modelContext).catch(() => {});
    return () => controller.abort();
  }, [topics]);

  return null;
}
