/**
 * Architecture of the customer golden record project (case study CS-08).
 * Inline SVG drawn with theme colour classes, so it follows the light and dark themes.
 */

type Box = { x: number; y: number; w: number; h: number; title: string; sub?: string; accent?: "cyan" | "teal" | "violet" };

const BOXES: Box[] = [
  { x: 10, y: 30, w: 150, h: 46, title: "CRM", sub: "accounts, contacts" },
  { x: 10, y: 92, w: 150, h: 46, title: "ERP", sub: "sold-to, bill-to" },
  { x: 10, y: 154, w: 150, h: 46, title: "Marketing", sub: "form fills" },
  { x: 200, y: 92, w: 150, h: 46, title: "Staging", sub: "dbt + DuckDB", accent: "cyan" },
  { x: 390, y: 92, w: 150, h: 46, title: "Matching", sub: "Splink 5 clusters", accent: "cyan" },
  { x: 580, y: 30, w: 170, h: 46, title: "Track A: OWL + SHACL", sub: "parents, households", accent: "teal" },
  { x: 580, y: 154, w: 170, h: 46, title: "Track B: Auto Ontology", sub: "Postgres + chat", accent: "violet" },
  { x: 790, y: 30, w: 170, h: 46, title: "Golden record", sub: "survivorship, lineage", accent: "teal" },
  { x: 790, y: 154, w: 170, h: 46, title: "Scorecard", sub: "same answer key", accent: "violet" },
  { x: 790, y: 92, w: 170, h: 46, title: "HubSpot", sub: "upsert by golden_id", accent: "cyan" },
];

// [x1, y1, x2, y2]
const ARROWS: [number, number, number, number][] = [
  [160, 53, 200, 108],
  [160, 115, 200, 115],
  [160, 177, 200, 122],
  [350, 115, 390, 115],
  [540, 108, 580, 60],
  [540, 122, 580, 170],
  [750, 53, 790, 53],
  [875, 76, 875, 92],
  [750, 177, 790, 177],
  [750, 60, 790, 165],
];

const ACCENT = { cyan: "stroke-cyan", teal: "stroke-teal", violet: "stroke-violet" } as const;

export function GoldenRecordArchitecture() {
  return (
    <figure className="panel ticks overflow-hidden p-4 sm:p-6">
      {/* Narrower than 760px the labels get too small to read, so the diagram keeps that width and scrolls on its own. */}
      <div className="-mx-1 overflow-x-auto px-1 pb-1" tabIndex={0} aria-label="Architecture diagram, scrolls sideways on small screens">
      <svg
        viewBox="0 0 970 220"
        role="img"
        aria-labelledby="gr-arch-title gr-arch-desc"
        className="h-auto w-full min-w-[760px]"
      >
        <title id="gr-arch-title">Customer golden record architecture</title>
        <desc id="gr-arch-desc">
          CRM, ERP and marketing exports are staged with dbt in DuckDB and matched with Splink. Two ontology tracks
          read the same clusters: a hand-built OWL ontology with SHACL rules, and NVIDIA Auto Ontology on Postgres.
          Both are scored on one answer key. Track A&apos;s facts feed the golden record, which is synced to HubSpot.
        </desc>
        <defs>
          <marker id="gr-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className="fill-muted" />
          </marker>
        </defs>
        {ARROWS.map(([x1, y1, x2, y2], i) => (
          <line
            key={i}
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            className="stroke-muted"
            strokeWidth="1.5"
            markerEnd="url(#gr-arrow)"
          />
        ))}
        {BOXES.map((b) => (
          <g key={b.title}>
            <rect
              x={b.x}
              y={b.y}
              width={b.w}
              height={b.h}
              rx="8"
              className={`fill-deep ${b.accent ? ACCENT[b.accent] : "stroke-line-strong"}`}
              strokeWidth="1.5"
            />
            <text x={b.x + b.w / 2} y={b.y + 20} textAnchor="middle" className="fill-ink text-[14px] font-semibold">
              {b.title}
            </text>
            {b.sub ? (
              <text x={b.x + b.w / 2} y={b.y + 37} textAnchor="middle" className="fill-muted font-mono text-[12px]">
                {b.sub}
              </text>
            ) : null}
          </g>
        ))}
      </svg>
      </div>
      <figcaption className="mt-3 font-mono text-[0.6875rem] leading-relaxed tracking-[0.06em] text-muted">
        Both ontology tracks read the same Splink clusters and are scored on one answer key. Track A&apos;s facts feed
        the golden record that syncs to HubSpot.
      </figcaption>
    </figure>
  );
}
