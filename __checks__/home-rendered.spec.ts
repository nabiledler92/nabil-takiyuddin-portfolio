import { expect, test, type Page } from "@playwright/test";

/**
 * Opens the home page in a real browser and records the name, role and impact
 * numbers on every change while the animations run. Each must always match the
 * HTML the server sent, because tools that render the page can read it at any
 * moment. The expected values come from that HTML, so editing content never
 * needs a change here.
 */
const SITE = process.env.ENVIRONMENT_URL || "https://nabil-takiyuddin.dev";
const NAME = "Nabil Takiyuddin";
const TARGETS = ["#hero-title", "#hero-title + p", "#impact .num-gradient"];

type Recorder = { __seen: string[][]; __read: (root: ParentNode) => string[] };

/** Real page loads would show up as visits in GA4, Clarity, Datadog and Vercel. */
async function blockAnalytics(page: Page) {
  const { origin } = new URL(SITE);
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    const isPage = url.origin === origin && !url.pathname.startsWith("/_vercel/");
    return isPage && route.request().method() === "GET" ? route.continue() : route.abort();
  });
}

test("name and key numbers stay readable while the home page animates", async ({ page }) => {
  await blockAnalytics(page);

  await page.addInitScript((targets) => {
    const w = window as unknown as Recorder;
    w.__seen = [];
    w.__read = (root) =>
      targets.flatMap((selector) =>
        [...root.querySelectorAll(selector)].map((el) => (el.textContent ?? "").replace(/\s+/g, " ").trim()),
      );
    // Wait for the full document, so half-parsed text is never recorded.
    document.addEventListener("DOMContentLoaded", () => {
      const record = () => w.__seen.push(w.__read(document));
      record();
      new MutationObserver(record).observe(document.body, {
        subtree: true,
        childList: true,
        characterData: true,
        attributes: true,
        attributeFilter: ["data-fx"],
      });
    });
  }, TARGETS);

  const response = await page.goto(SITE);
  expect(response?.status(), "home page status").toBe(200);

  const expected = await page.evaluate(
    (html) => (window as unknown as Recorder).__read(new DOMParser().parseFromString(html, "text/html")),
    await response!.text(),
  );
  expect(expected[0], "name in the server HTML").toBe(NAME);
  expect(expected.length, "impact numbers found in the server HTML").toBeGreaterThan(TARGETS.length);

  // The heading animates on load and each number when it scrolls into view.
  await page.waitForTimeout(2500);
  for (const metric of await page.locator("#impact .num-gradient").all()) {
    await metric.evaluate((el) => el.scrollIntoView({ block: "center", behavior: "instant" }));
    await page.waitForTimeout(250);
  }
  await page.waitForTimeout(2000);

  const seen = await page.evaluate(() => (window as unknown as Recorder).__seen);
  // One example per item keeps the alert short.
  const wrong = new Map<number, string>();
  for (const values of seen) {
    expected.forEach((value, i) => {
      if (values[i] !== value && !wrong.has(i)) wrong.set(i, `"${value}" was shown as "${values[i]}"`);
    });
  }
  expect([...wrong.values()], "text that changed while the page animated").toEqual([]);
});
