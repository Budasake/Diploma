import type { DayCount, Route, RouteSummary } from "@/lib/types";

/** Router steps in order, with the colour used in every chart. Green = no LLM, purple = LLM. */
export const ROUTE_STYLE: { route: Route; label: string; className: string }[] = [
  { route: "rule", label: "Дүрэм", className: "bg-slate-400" },
  { route: "precomputed", label: "Багшийн баталсан", className: "bg-teal-400" },
  { route: "faq", label: "FAQ", className: "bg-emerald-400" },
  { route: "cache", label: "Кэш", className: "bg-cyan-400" },
  { route: "not_found", label: "Олдсонгүй", className: "bg-amber-400" },
  { route: "llm", label: "AI (Gemini)", className: "bg-violet-500" },
  { route: "error", label: "Алдаа / хязгаар", className: "bg-red-400" },
];

export function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="glass rounded-2xl p-5">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-2xl font-bold">{value}</p>
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </div>
  );
}

/** One horizontal bar split by router step + a legend with counts, % and average time. */
export function RouteBreakdown({ summary }: { summary: RouteSummary }) {
  const total = summary.total || 1;
  const shown = ROUTE_STYLE.filter((r) => summary.by_route[r.route] > 0);
  return (
    <div className="glass rounded-2xl p-5">
      <p className="font-semibold">Хариултын эх сурвалж</p>
      <p className="mt-1 text-sm text-muted">Асуулт бүрийг чиглүүлэгчийн аль алхам хариулсан бэ</p>
      {summary.total === 0 ? (
        <p className="mt-4 text-sm text-muted">Энэ хугацаанд асуулт ирээгүй.</p>
      ) : (
        <>
          <div className="mt-4 flex h-4 overflow-hidden rounded-full bg-surface-2">
            {shown.map((r) => (
              <div
                key={r.route}
                className={r.className}
                style={{ width: `${(100 * summary.by_route[r.route]) / total}%` }}
                title={`${r.label}: ${summary.by_route[r.route]}`}
              />
            ))}
          </div>
          <ul className="mt-4 grid gap-2 text-sm sm:grid-cols-2">
            {shown.map((r) => {
              const n = summary.by_route[r.route];
              const ms = summary.avg_latency_ms[r.route];
              return (
                <li key={r.route} className="flex items-center gap-2">
                  <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${r.className}`} />
                  <span className="min-w-0 flex-1 truncate">{r.label}</span>
                  <span className="font-medium">{n}</span>
                  <span className="w-10 text-right text-muted">{Math.round((100 * n) / total)}%</span>
                  <span className="w-16 text-right text-xs text-muted">{ms !== undefined ? formatMs(ms) : ""}</span>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </div>
  );
}

/** Questions per day: full bar = all questions, purple part = the ones that needed the LLM. */
export function DayBars({ days }: { days: DayCount[] }) {
  const max = Math.max(1, ...days.map((d) => d.total));
  return (
    <div className="glass rounded-2xl p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-semibold">Өдөр бүрийн асуулт</p>
        <p className="flex items-center gap-3 text-xs text-muted">
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-emerald-400/70" /> AI-гүй
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-violet-500" /> AI
          </span>
        </p>
      </div>
      <div className="mt-4 flex h-32 items-end gap-px">
        {days.map((d) => (
          <div
            key={d.date}
            className="flex h-full min-w-0 flex-1 flex-col justify-end"
            title={`${d.date}: ${d.total} асуулт, ${d.llm} нь AI`}
          >
            <div className="rounded-t-sm bg-emerald-400/70" style={{ height: `${(100 * (d.total - d.llm)) / max}%` }} />
            <div className="bg-violet-500" style={{ height: `${(100 * d.llm) / max}%` }} />
          </div>
        ))}
      </div>
      <div className="mt-2 flex justify-between text-xs text-muted">
        <span>{days[0]?.date.slice(5)}</span>
        <span>{days.at(-1)?.date.slice(5)}</span>
      </div>
    </div>
  );
}

export function formatMs(ms: number): string {
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)} с` : `${ms} мс`;
}

export function formatNumber(n: number): string {
  return n.toLocaleString("en-US");
}
