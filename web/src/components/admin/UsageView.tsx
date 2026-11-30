import { DayBars, RouteBreakdown, Stat, formatNumber } from "@/components/analytics/charts";
import type { Usage } from "@/lib/types";

/** Admin: LLM calls and tokens for the whole system, today vs the limit, per course. */
export default function UsageView({ usage }: { usage: Usage }) {
  const s = usage.summary;
  const chatTokens = s.prompt_tokens + s.output_tokens;
  const draftTokens = usage.drafts.prompt_tokens + usage.drafts.output_tokens;
  const { llm_calls, limit } = usage.today;
  const used = limit ? Math.min(100, Math.round((100 * llm_calls) / limit)) : 0;
  return (
    <div className="space-y-6">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="glass rounded-2xl p-5">
          <p className="text-sm text-muted">Өнөөдрийн AI дуудлага</p>
          <p className="mt-1 text-2xl font-bold">
            {llm_calls}
            <span className="text-base font-normal text-muted"> / {limit || "∞"}</span>
          </p>
          {limit > 0 && (
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-2">
              <div className={`h-full ${used >= 90 ? "bg-red-400" : used >= 70 ? "bg-amber-400" : "bg-emerald-400"}`} style={{ width: `${used}%` }} />
            </div>
          )}
        </div>
        <Stat
          label="AI-гүйгээр хариулсан"
          value={s.total ? `${Math.round((100 * s.without_llm) / s.total)}%` : "—"}
          hint={`${formatNumber(s.total)} асуултаас ${formatNumber(s.without_llm)}`}
        />
        <Stat label="Токен" value={formatNumber(chatTokens + draftTokens)} hint={`Чат ${formatNumber(chatTokens)} · ноорог ${formatNumber(draftTokens)}`} />
        <Stat
          label="Хэрэглэгч"
          value={formatNumber(usage.users.student + usage.users.teacher + usage.users.admin)}
          hint={`${usage.users.student} оюутан · ${usage.users.teacher} багш · ${usage.users.admin} админ${usage.users.inactive ? ` · ${usage.users.inactive} идэвхгүй` : ""}`}
        />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <RouteBreakdown summary={s} />
        <DayBars days={usage.per_day} />
      </div>
      <div className="glass overflow-x-auto rounded-2xl">
        <table className="w-full min-w-[40rem] text-sm">
          <thead className="text-left text-xs text-muted">
            <tr className="border-b border-border">
              <th className="px-4 py-3 font-medium">Хичээл</th>
              <th className="px-4 py-3 font-medium">Асуулт</th>
              <th className="px-4 py-3 font-medium">AI дуудлага</th>
              <th className="px-4 py-3 font-medium">Ноорог</th>
              <th className="px-4 py-3 font-medium">Токен</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {usage.courses.map((c) => (
              <tr key={c.course_id}>
                <td className="px-4 py-3">
                  <p className="font-medium">{c.title}</p>
                  <p className="text-xs text-muted">{c.teacher_name}</p>
                </td>
                <td className="px-4 py-3">{formatNumber(c.questions)}</td>
                <td className="px-4 py-3">
                  {c.llm_calls} {c.llm_share !== null && <span className="text-xs text-muted">({c.llm_share}%)</span>}
                </td>
                <td className="px-4 py-3">{c.draft_jobs}</td>
                <td className="px-4 py-3">{formatNumber(c.tokens)}</td>
              </tr>
            ))}
            {usage.courses.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-muted">
                  Хичээл алга.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
