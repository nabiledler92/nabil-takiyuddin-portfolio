"use client";

import { useRef, useState } from "react";
import { DataTable, Legend, tipAt, Tooltip, type Tip } from "../auto-ontology/Charts";
import { adstockWeeks, comparison, saturation, setups, tuning } from "./data";

/*
 * Charts for the Google Sheets MMM article. Same .viz tokens, legend, tooltip and table view as the
 * other articles: viz-1 is Meridian, viz-2 is PyMC-Marketing, neutral is the spreadsheet.
 */

const fmt = (n: number) => Math.round(n).toLocaleString("en-US");

function useTip() {
  const wrap = useRef<HTMLDivElement>(null);
  const [tip, setTip] = useState<Tip>(null);
  const bind = (content: React.ReactNode) => ({
    tabIndex: 0,
    onMouseEnter: (e: React.MouseEvent) => setTip({ ...tipAt(wrap.current, e.currentTarget), content }),
    onFocus: (e: React.FocusEvent) => setTip({ ...tipAt(wrap.current, e.currentTarget), content }),
    onBlur: () => setTip(null),
  });
  return { wrap, tip, setTip, bind };
}

/** Weekly spend (bars) and the adstock it builds (line): carryover in one picture. */
export function AdstockChart() {
  const { wrap, tip, setTip, bind } = useTip();
  const { spend, adstock, decay } = adstockWeeks;
  const W = 640;
  const H = 220;
  const pad = { l: 8, r: 8, t: 10, b: 24 };
  const max = 46000;
  const n = spend.length;
  const bw = (W - pad.l - pad.r) / n;
  const y = (v: number) => pad.t + (H - pad.t - pad.b) * (1 - v / max);
  const cx = (i: number) => pad.l + bw * i + bw / 2;
  const line = adstock.map((v, i) => `${i ? "L" : "M"}${cx(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");

  return (
    <figure className="panel ticks p-5 sm:p-7">
      <figcaption>
        <p className="font-display text-lg font-semibold tracking-tight text-ink">
          Step 1, carryover: an ad keeps working after the week it ran
        </p>
        <p className="mt-1 text-sm text-muted">
          YouTube, first 26 weeks of the synthetic data. Adstock with decay {decay}: each week keeps 60% of last
          week’s pressure and adds 40% of this week’s spend.
        </p>
      </figcaption>
      <div className="mt-4">
        <Legend
          items={[
            { label: "Spend that week", swatch: "bg-viz-neutral" },
            { label: "Adstock (carried-over pressure)", swatch: "bg-viz-1" },
          ]}
        />
      </div>
      <div ref={wrap} className="relative mt-5" onMouseLeave={() => setTip(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" role="img" aria-label="Weekly spend bars with the adstock line rising after each burst and fading in weeks without spend.">
          <line x1={pad.l} x2={W - pad.r} y1={y(0)} y2={y(0)} className="stroke-line-strong" strokeWidth={1} />
          {spend.map((v, i) => (
            <rect
              key={i}
              x={pad.l + bw * i + 1}
              y={y(v)}
              width={bw - 2}
              height={Math.max(y(0) - y(v), 0)}
              rx={2}
              className="fill-viz-neutral"
            />
          ))}
          <path d={line} fill="none" className="stroke-viz-1" strokeWidth={2} strokeLinejoin="round" />
          {adstock.map((v, i) => (
            <circle key={i} cx={cx(i)} cy={y(v)} r={2.5} className="fill-viz-1" />
          ))}
          {[1, 6, 7, 15, 16].map((w) => (
            <text key={w} x={cx(w - 1)} y={H - 6} textAnchor="middle" className="fill-muted font-mono text-[10px]">
              w{w}
            </text>
          ))}
          {spend.map((_, i) => (
            <rect
              key={`hit-${i}`}
              x={pad.l + bw * i}
              y={pad.t}
              width={bw}
              height={H - pad.t - pad.b}
              fill="transparent"
              className="outline-none"
              aria-label={`Week ${i + 1}: spend ${fmt(spend[i])}, adstock ${fmt(adstock[i])}`}
              {...bind(
                <>
                  <span className="font-semibold">Week {i + 1}</span>
                  <br />
                  Spend {fmt(spend[i])} · adstock {fmt(adstock[i])}
                </>,
              )}
            />
          ))}
        </svg>
        <Tooltip tip={tip} />
      </div>
      <p className="mt-3 text-xs text-muted">
        Week 6 has a burst of 45,304; in week 7 spend is 0, but adstock is still 14,852. Weeks 15 and 16 have no spend
        and adstock fades. Spend units are arbitrary.
      </p>
      <DataTable summary="Show as a table">
        <table className="viz-table">
          <thead>
            <tr>
              <th>Week</th>
              <th>Spend</th>
              <th>Adstock</th>
            </tr>
          </thead>
          <tbody>
            {spend.map((v, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>{fmt(v)}</td>
                <td>{fmt(adstock[i])}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </DataTable>
    </figure>
  );
}

/** The saturation curve adstock/(adstock+K), with K marked. */
export function SaturationChart() {
  const { wrap, tip, setTip, bind } = useTip();
  const K = saturation.avgSpend * saturation.kMultiple;
  const W = 640;
  const H = 220;
  const pad = { l: 36, r: 12, t: 12, b: 28 };
  const xMax = 4 * K;
  const x = (v: number) => pad.l + ((W - pad.l - pad.r) * v) / xMax;
  const y = (v: number) => pad.t + (H - pad.t - pad.b) * (1 - v);
  const f = (a: number) => a / (a + K);
  const path = Array.from({ length: 81 }, (_, i) => (xMax * i) / 80)
    .map((a, i) => `${i ? "L" : "M"}${x(a).toFixed(1)},${y(f(a)).toFixed(1)}`)
    .join(" ");
  const marks = [0.5, 1, 2, 4].map((m) => ({ m, a: m * K, s: f(m * K) }));

  return (
    <figure className="panel ticks p-5 sm:p-7">
      <figcaption>
        <p className="font-display text-lg font-semibold tracking-tight text-ink">
          Step 2, diminishing returns: each extra unit of spend adds less
        </p>
        <p className="mt-1 text-sm text-muted">
          =adstock/(adstock+K). At adstock = K the channel gives half its maximum effect. Here K = 1 × average weekly
          spend ({fmt(K)}).
        </p>
      </figcaption>
      <div ref={wrap} className="relative mt-5" onMouseLeave={() => setTip(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" role="img" aria-label="A curve rising quickly at first and flattening: half the maximum effect at K, two thirds at 2K, four fifths at 4K.">
          {[0, 0.5, 1].map((t) => (
            <g key={t}>
              <line x1={pad.l} x2={W - pad.r} y1={y(t)} y2={y(t)} className="stroke-line" strokeWidth={1} />
              <text x={pad.l - 6} y={y(t) + 3} textAnchor="end" className="fill-muted font-mono text-[10px]">
                {t}
              </text>
            </g>
          ))}
          <line x1={x(K)} x2={x(K)} y1={y(0)} y2={y(0.5)} className="stroke-muted" strokeWidth={1.5} strokeDasharray="4 4" />
          <path d={path} fill="none" className="stroke-viz-1" strokeWidth={2} />
          {[0, 1, 2, 3, 4].map((m) => (
            <text key={m} x={x(m * K)} y={H - 8} textAnchor="middle" className="fill-muted font-mono text-[10px]">
              {m === 0 ? "0" : m === 1 ? "K" : `${m}×K`}
            </text>
          ))}
          {marks.map((p) => (
            <circle
              key={p.m}
              cx={x(p.a)}
              cy={y(p.s)}
              r={5}
              className="fill-viz-1 stroke-deep outline-none"
              strokeWidth={2}
              aria-label={`Adstock ${p.m} times K: ${Math.round(p.s * 100)}% of the maximum effect`}
              {...bind(
                <>
                  <span className="font-semibold">Adstock = {p.m} × K</span>
                  <br />
                  {Math.round(p.s * 100)}% of the channel’s maximum effect
                </>,
              )}
            />
          ))}
        </svg>
        <Tooltip tip={tip} />
      </div>
      <p className="mt-3 text-xs text-muted">
        Doubling adstock from K to 2K lifts the effect from 50% to 67% of the maximum, not to 100%. Saturated output
        runs from 0 to 1; the regression scales it into revenue.
      </p>
    </figure>
  );
}

const within = (r: number) => tuning.r2[tuning.best.row][tuning.best.col] - r <= tuning.tolerance + 1e-9;

/** Two grids side by side: fit (R²) is flat while ROI is not. */
export function TuningHeatmap() {
  const { wrap, tip, setTip, bind } = useTip();
  const r2Min = 0.9065;
  const r2Max = 0.927;
  const fits = tuning.r2.flat().filter(within).length;
  const roisWithin = tuning.roi.flatMap((row, i) => row.filter((_, j) => within(tuning.r2[i][j])));
  const lo = Math.min(...roisWithin);
  const hi = Math.max(...roisWithin);

  const grid = (kind: "r2" | "roi") => (
    <div>
      <p className="text-sm font-medium text-ink">
        {kind === "r2" ? "Fit: training R²" : "YouTube ROI that setting gives"}{" "}
        <span className="font-normal text-muted">{kind === "r2" ? "· higher is better" : "· truth 1.8"}</span>
      </p>
      <div className="mt-3 grid grid-cols-[3.25rem_repeat(7,minmax(0,1fr))] gap-[2px] text-[0.6875rem]">
        <span className="self-end pb-1 font-mono text-dim">decay</span>
        {tuning.kMultiples.map((k) => (
          <span key={k} className="pb-1 text-center font-mono text-muted">
            ×{k}
          </span>
        ))}
        {tuning.decays.map((d, i) => (
          <div key={d} className="contents">
            <span className="self-center font-mono text-muted">{d.toFixed(1)}</span>
            {tuning.kMultiples.map((k, j) => {
              const r2 = tuning.r2[i][j];
              const roi = tuning.roi[i][j];
              const isBest = i === tuning.best.row && j === tuning.best.col;
              const ok = within(r2);
              const t =
                kind === "r2"
                  ? (r2 - r2Min) / (r2Max - r2Min)
                  : Math.min(Math.log(roi / 0.7) / Math.log(6.4 / 0.7), 1);
              const color = kind === "r2" ? "var(--color-viz-1)" : "var(--color-viz-2)";
              return (
                <span
                  key={k}
                  aria-label={`Decay ${d}, K times ${k}: R-squared ${r2.toFixed(4)}, YouTube ROI ${roi.toFixed(2)}${ok ? ", fits within 0.005 of the best" : ""}${isBest ? ", best fit" : ""}`}
                  className={`relative flex h-8 items-center justify-center rounded-[3px] font-mono text-[0.625rem] tracking-tight tabular-nums text-ink outline-offset-2 ${ok ? "ring-2 ring-ink/70 ring-inset" : ""}`}
                  style={{ background: `color-mix(in oklab, ${color} ${Math.round(8 + t * 47)}%, transparent)` }}
                  {...bind(
                    <>
                      <span className="font-semibold">
                        Decay {d.toFixed(1)}, K × {k}
                      </span>
                      <br />
                      R² {r2.toFixed(4)} · YouTube ROI {roi.toFixed(2)}
                      {isBest ? (
                        <>
                          <br />
                          Best fit: what the sheet reports
                        </>
                      ) : ok ? (
                        <>
                          <br />
                          Fits about as well as the best
                        </>
                      ) : null}
                    </>,
                  )}
                >
                  {kind === "r2" ? r2.toFixed(4).slice(1) : roi.toFixed(2)}
                  {isBest ? (
                    <span aria-hidden="true" className="absolute top-0 right-0.5 text-[0.5625rem]">
                      ★
                    </span>
                  ) : null}
                </span>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <figure className="panel ticks p-5 sm:p-7">
      <figcaption>
        <p className="font-display text-lg font-semibold tracking-tight text-ink">
          The fit is flat, the ROI is not: {fits} of 63 settings fit about as well
        </p>
        <p className="mt-1 text-sm text-muted">
          The workbook’s Tuning tab: every pair of YouTube decay and K, one full model run each. Outlined cells fit
          within 0.005 R² of the best (★); their YouTube ROIs run from {lo.toFixed(2)} to {hi.toFixed(2)}.
        </p>
      </figcaption>
      <div ref={wrap} className="relative mt-6 grid gap-8 lg:grid-cols-2" onMouseLeave={() => setTip(null)}>
        {grid("r2")}
        {grid("roi")}
        <Tooltip tip={tip} />
      </div>
      <p className="mt-4 text-xs text-muted">
        R² shown without the leading 0 (.9270 = 0.9270). The simulator’s true YouTube settings, decay 0.55 and K about
        ×1.4, sit between cells; the true ROI is 1.8 and the best-fit cell says 2.11.
      </p>
      <DataTable summary="Show as a table">
        <table className="viz-table">
          <thead>
            <tr>
              <th>Decay</th>
              {tuning.kMultiples.map((k) => (
                <th key={k}>K ×{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tuning.decays.map((d, i) => (
              <tr key={d}>
                <td>{d.toFixed(1)}</td>
                {tuning.kMultiples.map((k, j) => (
                  <td key={k}>
                    {tuning.r2[i][j].toFixed(4)} / {tuning.roi[i][j].toFixed(2)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-xs text-muted">Each cell: R² / YouTube ROI.</p>
      </DataTable>
    </figure>
  );
}

const KIND_CLASS = { sheet: "bg-viz-neutral", meridian: "bg-viz-1", pymc: "bg-viz-2" } as const;

/** ROI error for the three spreadsheet versions against the Bayesian tools, one panel per scenario. */
export function ComparisonChart() {
  const { wrap, tip, setTip, bind } = useTip();
  const MAX = 90;

  return (
    <figure className="panel ticks p-5 sm:p-7">
      <figcaption>
        <p className="font-display text-lg font-semibold tracking-tight text-ink">
          Spreadsheet vs Bayesian tools: close on easy data, far off on a weak channel
        </p>
        <p className="mt-1 text-sm text-muted">
          Mean ROI error over 15 channel estimates (3 channels × 5 seeds). Lower is better. Right column: how often the
          true ROI fell inside the 90% range.
        </p>
      </figcaption>
      <div className="mt-4">
        <Legend
          items={[
            { label: "Spreadsheet (formulas)", swatch: "bg-viz-neutral" },
            { label: "Meridian", swatch: "bg-viz-1" },
            { label: "PyMC-Marketing", swatch: "bg-viz-2" },
          ]}
        />
      </div>
      <div ref={wrap} className="relative mt-6 space-y-7" onMouseLeave={() => setTip(null)}>
        {comparison.map((c) => (
          <div key={c.id}>
            <p className="text-sm font-medium text-ink">
              {c.label} <span className="font-normal text-muted">· {c.detail}</span>
            </p>
            <ul className="mt-2 space-y-[2px]">
              {setups.map((s, i) => (
                <li
                  key={s.name}
                  className="grid grid-cols-[minmax(0,1fr)_3.5rem_3.75rem] items-center gap-x-3 gap-y-1 outline-offset-2 sm:grid-cols-[10.5rem_minmax(0,1fr)_3.5rem_3.75rem]"
                  aria-label={`${c.label}, ${s.name}: ${c.error[i]}% mean ROI error, truth inside the range ${c.covered[i]} of 15`}
                  {...bind(
                    <>
                      <span className="font-semibold">{s.name}</span>
                      {s.note ? (
                        <>
                          <br />
                          {s.note}
                        </>
                      ) : null}
                      <br />
                      {c.error[i].toFixed(1)}% error · YouTube {c.youtube[i].toFixed(2)} (true {c.youtubeTrue})
                    </>,
                  )}
                >
                  <span className="col-span-3 text-xs text-muted sm:col-span-1">{s.name}</span>
                  <span className="block h-5 rounded-[4px] bg-line/40">
                    <span
                      className={`block h-full rounded-r-[4px] ${KIND_CLASS[s.kind]} ${s.name.includes("true") ? "viz-hatch" : ""}`}
                      style={{ width: `${(c.error[i] / MAX) * 100}%` }}
                    />
                  </span>
                  <span className="text-right font-mono text-xs text-ink tabular-nums">{c.error[i].toFixed(1)}%</span>
                  <span className="text-right font-mono text-xs text-muted tabular-nums">{c.covered[i]}/15</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
        <Tooltip tip={tip} />
      </div>
      <p className="mt-4 text-xs text-muted">
        Hatched: the sheet with the simulator’s true decay and K, a ceiling no real analyst can reach.
      </p>
      <DataTable summary="Show as a table">
        <table className="viz-table">
          <thead>
            <tr>
              <th>Scenario</th>
              <th>Setup</th>
              <th>Mean ROI error</th>
              <th>Truth in 90% range</th>
              <th>YouTube estimate</th>
            </tr>
          </thead>
          <tbody>
            {comparison.flatMap((c) =>
              setups.map((s, i) => (
                <tr key={`${c.id}-${s.name}`}>
                  <td>{c.label}</td>
                  <td>{s.name}</td>
                  <td>{c.error[i].toFixed(1)}%</td>
                  <td>{c.covered[i]} of 15</td>
                  <td>
                    {c.youtube[i].toFixed(2)} (true {c.youtubeTrue})
                  </td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      </DataTable>
    </figure>
  );
}
