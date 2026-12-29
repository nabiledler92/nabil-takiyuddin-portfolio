// Sentry in the browser. Errors only: no tracing or session replay, which keeps
// the bundle small and the free Developer plan's quota for real errors.
import * as Sentry from "@sentry/nextjs";
import { onRouterTransitionStart as datadogRouterTransitionStart } from "@datadog/browser-rum-nextjs";
import { initDatadog } from "@/lib/datadog";
import { sentryDataCollection } from "@/lib/sentry-privacy";

Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  environment: process.env.NEXT_PUBLIC_VERCEL_ENV ?? "development",
  // Send events through this site (the server forwards them), so ad blockers
  // don't drop them and the CSP needs no Sentry hosts. See sentry.server.config.ts.
  tunnel: true,
  tracesSampleRate: 0,
  // idss-web reports to the same Sentry project with site: "idss-web".
  initialScope: { tags: { site: "portfolio" } },
  // No personal data: see lib/sentry-privacy.ts.
  dataCollection: sentryDataCollection,
});

initDatadog();

// Next.js allows one export with this name, so it notifies both tools.
export function onRouterTransitionStart(...args: Parameters<typeof Sentry.captureRouterTransitionStart>) {
  Sentry.captureRouterTransitionStart(...args);
  datadogRouterTransitionStart(args[0]);
}
