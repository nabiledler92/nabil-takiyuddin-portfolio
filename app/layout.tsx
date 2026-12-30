import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import { Analytics } from "@vercel/analytics/next";
import { SpeedInsights } from "@vercel/speed-insights/next";
import { GoogleTagManager } from "@next/third-parties/google";
import { DatadogAppRouter } from "@datadog/browser-rum-nextjs";
import { Footer } from "@/components/Footer";
import { ClickTracker } from "@/components/ClickTracker";
import { WebMcpTools } from "@/components/WebMcpTools";
import { RevealObserver } from "@/components/fx/RevealObserver";
import { CommandPalette } from "@/components/nav/CommandPalette";
import { HudNav } from "@/components/nav/HudNav";
import { profile } from "@/content/profile";
import { caseStudies, projectTags } from "@/content/projects";
import { SITE_NAME, SITE_URL } from "@/lib/site";
import { THEME_COLOR, THEME_INIT_SCRIPT } from "@/lib/theme";
import "./globals.css";

// Self-hosted variable fonts (SIL Open Font License), so builds never depend on a font CDN.
/** Google Tag Manager container. Unset locally and on previews so test traffic stays out of reports. */
const GTM_ID = process.env.NEXT_PUBLIC_GTM_ID;

/**
 * Chrome's WebMCP origin trial, which turns on <WebMcpTools /> for visitors. Public by design and
 * valid only on https://nabil-takiyuddin.dev. Expires 2027-05-25; renew or remove it (see README).
 */
const WEBMCP_TRIAL_TOKEN =
  "AszuO00vFqKirRGcEd7WUaR9+NxXyxq9qVjGBUcSUzIlVYEwvAj0p7i4iY5VQKMN4oIg9AxQUmxl6ITggu9xTwkAAABUeyJvcmlnaW4iOiJodHRwczovL25hYmlsLXRha2l5dWRkaW4uZGV2OjQ0MyIsImZlYXR1cmUiOiJXZWJNQ1AiLCJleHBpcnkiOjE4MTEyMDMyMDB9";

const grotesk = localFont({
  src: "./fonts/space-grotesk-latin-wght-normal.woff2",
  weight: "300 700",
  display: "swap",
  variable: "--font-grotesk",
  fallback: ["ui-sans-serif", "system-ui", "sans-serif"],
});

const jetbrains = localFont({
  src: "./fonts/jetbrains-mono-latin-wght-normal.woff2",
  weight: "100 800",
  display: "swap",
  variable: "--font-jetbrains",
  preload: false,
  fallback: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  applicationName: SITE_NAME,
  authors: [{ name: profile.name, url: SITE_URL }],
  creator: profile.name,
  publisher: profile.name,
  formatDetection: { telephone: false, address: false, email: false },
  robots: {
    index: true,
    follow: true,
    googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1, "max-video-preview": -1 },
  },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: THEME_COLOR.light },
    { media: "(prefers-color-scheme: dark)", color: THEME_COLOR.dark },
  ],
  colorScheme: "dark light",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const paletteCases = caseStudies.map((c) => ({
    slug: c.slug,
    code: c.code,
    title: c.shortTitle,
    course: `${c.course.code} ${c.course.name}`,
  }));

  return (
    <html lang="en" className={`${grotesk.variable} ${jetbrains.variable}`} suppressHydrationWarning>
      <head>
        <meta httpEquiv="origin-trial" content={WEBMCP_TRIAL_TOKEN} />
        {/* Before first paint: marks JS as available (scroll reveals only hide content when they can also
            show it) and applies the saved Light / Dark / System theme so the page never flashes. */}
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      {GTM_ID ? <GoogleTagManager gtmId={GTM_ID} /> : null}
      <body>
        {GTM_ID ? (
          <noscript>
            <iframe
              src={`https://www.googletagmanager.com/ns.html?id=${GTM_ID}`}
              height="0"
              width="0"
              style={{ display: "none", visibility: "hidden" }}
              title="Google Tag Manager"
            />
          </noscript>
        ) : null}
        <div className="atmosphere" aria-hidden="true" />
        <HudNav email={profile.email} linkedin={profile.linkedin} />
        <main id="main">{children}</main>
        <Footer />
        <CommandPalette
          cases={paletteCases}
          email={profile.email}
          linkedin={profile.linkedin}
          profiles={profile.profiles}
        />
        <RevealObserver />
        <ClickTracker />
        <WebMcpTools topics={projectTags} />
        <Analytics />
        <SpeedInsights />
        <DatadogAppRouter />
      </body>
    </html>
  );
}
