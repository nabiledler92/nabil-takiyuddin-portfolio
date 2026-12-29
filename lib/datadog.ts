import { datadogRum, type RumInitConfiguration } from "@datadog/browser-rum";
import { nextjsPlugin } from "@datadog/browser-rum-nextjs";
import { SITE_URL } from "@/lib/site";

const applicationId = process.env.NEXT_PUBLIC_DD_RUM_APPLICATION_ID;
const clientToken = process.env.NEXT_PUBLIC_DD_RUM_CLIENT_TOKEN;

const stripQuery = (url: string) => url.replace(/[?#].*$/, "");

/** Drops query strings and hashes, matching `urlQueryParams: false` in lib/sentry-privacy.ts. */
const removeQueryStrings: NonNullable<RumInitConfiguration["beforeSend"]> = (event) => {
  event.view.url = stripQuery(event.view.url);
  if (event.view.referrer) event.view.referrer = stripQuery(event.view.referrer);
  if (event.type === "resource") event.resource.url = stripQuery(event.resource.url);
  if (event.type === "error" && event.error.resource) {
    event.error.resource.url = stripQuery(event.error.resource.url);
  }
  return true;
};

/**
 * Datadog Real User Monitoring: page loads, requests, clicks and errors per visit.
 * Off unless both NEXT_PUBLIC_DD_RUM_* variables are set at build time, and only on the
 * SITE_URL host: bots open each deployment's .vercel.app address and would count as visits.
 * To test locally, also set NEXT_PUBLIC_SITE_URL to the local address.
 *
 * The site (US1) must match the Datadog host in the CSP in next.config.ts.
 */
export function initDatadog() {
  if (!applicationId || !clientToken) return;
  if (window.location.hostname !== new URL(SITE_URL).hostname) return;

  datadogRum.init({
    applicationId,
    clientToken,
    site: "datadoghq.com",
    service: "nabil-portfolio",
    env: process.env.NEXT_PUBLIC_VERCEL_ENV ?? "development",
    version: process.env.NEXT_PUBLIC_VERCEL_GIT_COMMIT_SHA,
    plugins: [nextjsPlugin()],
    sessionSampleRate: 100,
    // No session recordings. Turning them on also needs `worker-src blob:` in the CSP.
    sessionReplaySampleRate: 0,
    trackUserInteractions: true,
    trackResources: true,
    trackLongTasks: true,
    // No personal data: page text and form input are masked, visitors are not linked
    // across visits. Clicks are named by their data-track event (see lib/track.ts).
    defaultPrivacyLevel: "mask",
    actionNameAttribute: "data-track",
    trackAnonymousUser: false,
    beforeSend: removeQueryStrings,
  });
}
