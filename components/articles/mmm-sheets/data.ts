/*
 * Chart data for the Google Sheets MMM article. All values come from the synthetic workbook
 * (mmm_template.xlsx, seed 1) and the benchmark's spreadsheet_vs_bayesian.csv. No real campaign data.
 */

/** First 26 weeks of seed 1: YouTube spend and its adstock with decay 0.6. */
export const adstockWeeks = {
  decay: 0.6,
  spend: [
    6809, 11387, 10572, 12794, 12808, 45304, 0, 10715, 22148, 14569, 14641, 10285, 7319, 12618, 0, 0, 9776,
    11743, 9038, 11651, 12349, 0, 20618, 0, 0, 13212,
  ],
  adstock: [
    2723, 6189, 7942, 9883, 11053, 24754, 14852, 13197, 16777, 15894, 15393, 13350, 10938, 11610, 6966, 4180,
    6418, 8548, 8744, 9907, 10884, 6530, 12165, 7299, 4380, 7913,
  ],
};

/** YouTube's saturation setting in seed 1: K = 1 x average weekly spend. */
export const saturation = { avgSpend: 8441, kMultiple: 1 };

/** Seed-1 results from the workbook's Results tab. */
export const seed1 = [
  { channel: "YouTube", truth: 1.8, sheet: 2.11, low: 1.8, high: 2.42, meridian: 1.81, pymc: 1.44 },
  { channel: "TikTok", truth: 1.2, sheet: 1.14, low: 0.91, high: 1.38, meridian: 1.25, pymc: 1.13 },
  { channel: "Meta", truth: 2.6, sheet: 2.83, low: 2.67, high: 2.99, meridian: 2.69, pymc: 2.55 },
];
export const seed1Fit = { r2: 0.927, holdout: 2.3 };

/** Tuning grid (seed 1): YouTube decay (rows) x K multiple (columns). */
export const tuning = {
  decays: [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
  kMultiples: [0.25, 0.5, 0.75, 1, 1.5, 2, 3],
  r2: [
    [0.9065, 0.9073, 0.9076, 0.9077, 0.9076, 0.9073, 0.9065],
    [0.9149, 0.9146, 0.9143, 0.9139, 0.9132, 0.9125, 0.9113],
    [0.9181, 0.9185, 0.9184, 0.9181, 0.9174, 0.9167, 0.9154],
    [0.9208, 0.9218, 0.9219, 0.9217, 0.9211, 0.9204, 0.9191],
    [0.9227, 0.9246, 0.9249, 0.9248, 0.9242, 0.9236, 0.9223],
    [0.9234, 0.9263, 0.9269, 0.9269, 0.9264, 0.9257, 0.9244],
    [0.923, 0.9262, 0.927, 0.927, 0.9265, 0.9258, 0.9245],
    [0.9209, 0.923, 0.9235, 0.9234, 0.9229, 0.9223, 0.9212],
    [0.9102, 0.912, 0.9126, 0.9127, 0.9125, 0.9123, 0.9118],
  ],
  roi: [
    [0.78, 0.78, 0.78, 0.77, 0.76, 0.75, 0.73],
    [1.09, 1.01, 0.97, 0.95, 0.91, 0.88, 0.85],
    [1.31, 1.2, 1.14, 1.1, 1.05, 1.01, 0.97],
    [1.55, 1.4, 1.32, 1.27, 1.2, 1.16, 1.1],
    [1.87, 1.65, 1.55, 1.48, 1.39, 1.33, 1.25],
    [2.34, 2, 1.84, 1.74, 1.62, 1.54, 1.44],
    [3.13, 2.53, 2.27, 2.11, 1.92, 1.81, 1.69],
    [4.55, 3.35, 2.89, 2.63, 2.35, 2.19, 2.01],
    [6.35, 4.41, 3.69, 3.31, 2.9, 2.68, 2.45],
  ],
  /** The best-fit cell, used on the Settings tab: decay 0.6, K x1.0. */
  best: { row: 6, col: 3 },
  trueRoi: 1.8,
  /** Settings within this much R-squared of the best count as "fits about as well". */
  tolerance: 0.005,
};

export type Setup = { name: string; kind: "sheet" | "meridian" | "pymc"; note?: string };

export const setups: Setup[] = [
  { name: "Sheet, one guess", kind: "sheet", note: "decay 0.5, K = average spend for every channel" },
  { name: "Sheet, tuned", kind: "sheet", note: "grid search for the best R², as Solver would" },
  { name: "Sheet, true settings", kind: "sheet", note: "the simulator's real decay and K: not possible in practice" },
  { name: "Meridian", kind: "meridian" },
  { name: "PyMC-Marketing", kind: "pymc" },
];

/** From spreadsheet_vs_bayesian.csv, 5 seeds per scenario. */
export const comparison = [
  {
    id: "base",
    label: "Easy data",
    detail: "true ROIs near typical values (YouTube 1.8)",
    error: [47.8, 13.4, 11.6, 10.2, 10.4],
    covered: [3, 9, 7, 13, 13],
    youtube: [2.0, 1.98, 1.88, 1.81, 1.53],
    youtubeTrue: 1.8,
  },
  {
    id: "far",
    label: "Weak, low-ROI channel",
    detail: "YouTube loses money (true ROI 0.4)",
    error: [85.7, 61.3, 19.3, 19.6, 14.3],
    covered: [3, 7, 4, 13, 11],
    youtube: [0.8, 1.07, 0.51, 0.58, 0.25],
    youtubeTrue: 0.4,
  },
];
