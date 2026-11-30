"use client";

import { useState } from "react";
import Link from "next/link";
import { FileSearch, HelpCircle, LoaderCircle, MessageSquare } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { DayBars, ROUTE_STYLE, RouteBreakdown, Stat, formatNumber } from "@/components/analytics/charts";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { formatDate } from "@/lib/format";
import type { CourseAnalytics } from "@/lib/types";

const PERIODS = [7, 30, 90];

/** Teacher: what students ask, which router step answered, what is missing from the materials. */
export default function AnalyticsView({ courseId, initial }: { courseId: number; initial: CourseAnalytics }) {
  const [data, setData] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load(days: number, studentsOnly: boolean) {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(`/api/courses/${courseId}/analytics?days=${days}&students_only=${studentsOnly}`, {
        cache: "no-store",
      });
      if (!res.ok) setError(await errorMessageFrom(res));
      else setData((await res.json()) as CourseAnalytics);
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(false);
    }
  }

  const s = data.summary;
  const tokens = s.prompt_tokens + s.output_tokens;
  const draftTokens = data.drafts.prompt_tokens + data.drafts.output_tokens;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2">
        {PERIODS.map((d) => (
          <button
            key={d}
            type="button"
            onClick={() => load(d, data.students_only)}
            disabled={busy}
            className={`rounded-xl border px-3 py-1.5 text-sm ${data.days === d ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-2"}`}
          >
            Сүүлийн {d} хоног
          </button>
        ))}
        <label className="ml-auto inline-flex cursor-pointer items-center gap-2 text-sm text-muted">
          <input
            type="checkbox"
            checked={data.students_only}
            onChange={(e) => load(data.days, e.target.checked)}
            disabled={busy}
            className="accent-violet-500"
          />
          Зөвхөн оюутны асуулт
        </label>
        {busy && <LoaderCircle className="h-4 w-4 animate-spin text-muted" />}
      </div>
      {error && <FormAlert message={error} />}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Асуулт" value={formatNumber(s.total)} hint={`${data.days} хоногт`} />
        <Stat
          label="AI-гүйгээр хариулсан"
          value={s.total ? `${Math.round((100 * s.without_llm) / s.total)}%` : "—"}
          hint={`${s.without_llm} асуулт: FAQ, кэш, багшийн баталсан…`}
        />
        <Stat label="AI дуудлага" value={formatNumber(s.llm_calls)} hint={s.llm_share !== null ? `Нийт асуултын ${s.llm_share}%` : undefined} />
        <Stat
          label="Токен"
          value={formatNumber(tokens + draftTokens)}
          hint={`Чат ${formatNumber(tokens)} · ноорог ${formatNumber(draftTokens)} (${data.drafts.jobs} удаа)`}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <RouteBreakdown summary={s} />
        <DayBars days={data.per_day} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="glass min-w-0 rounded-2xl p-5">
          <p className="flex items-center gap-2 font-semibold">
            <MessageSquare className="h-4 w-4 text-primary-soft-foreground" /> Хамгийн их асуусан
          </p>
          <p className="mt-1 text-sm text-muted">Олон дахин асуусан асуултыг FAQ-д нэмбэл шууд, AI-гүй хариулна.</p>
          {data.top_questions.length === 0 ? (
            <p className="mt-4 text-sm text-muted">Асуулт алга.</p>
          ) : (
            <ol className="mt-3 divide-y divide-border text-sm">
              {data.top_questions.map((q) => (
                <li key={q.question} className="flex items-start gap-3 py-2">
                  <span className="min-w-0 flex-1 break-words">{q.question}</span>
                  <span className="flex shrink-0 gap-1">
                    {ROUTE_STYLE.filter((r) => q.routes[r.route]).map((r) => (
                      <span key={r.route} title={`${r.label}: ${q.routes[r.route]}`} className={`mt-1.5 h-2 w-2 rounded-full ${r.className}`} />
                    ))}
                  </span>
                  <span className="w-8 shrink-0 text-right font-medium">{q.count}×</span>
                </li>
              ))}
            </ol>
          )}
        </section>

        <section className="glass min-w-0 rounded-2xl p-5">
          <p className="flex items-center gap-2 font-semibold">
            <FileSearch className="h-4 w-4 text-amber-300" /> Материалд олдоогүй асуулт
          </p>
          <p className="mt-1 text-sm text-muted">
            Эдгээрт хариулт материалд байхгүй байна — шинэ материал эсвэл{" "}
            <Link href={`/teacher/courses/${courseId}/faq`} className="text-primary-soft-foreground hover:underline">
              FAQ нэмэх
            </Link>{" "}
            боломж.
          </p>
          {data.not_found.length === 0 ? (
            <p className="mt-4 text-sm text-muted">Олдоогүй асуулт алга. 🎉</p>
          ) : (
            <ol className="mt-3 divide-y divide-border text-sm">
              {data.not_found.map((q) => (
                <li key={q.question} className="flex items-start gap-3 py-2">
                  <span className="min-w-0 flex-1 break-words">{q.question}</span>
                  <span className="shrink-0 text-xs text-muted">{formatDate(q.last_asked)}</span>
                  <span className="w-8 shrink-0 text-right font-medium">{q.count}×</span>
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>

      {data.faq_hits.length > 0 && (
        <section className="glass rounded-2xl p-5">
          <p className="flex items-center gap-2 font-semibold">
            <HelpCircle className="h-4 w-4 text-emerald-300" /> Хамгийн их ашиглагдсан FAQ
          </p>
          <ol className="mt-3 divide-y divide-border text-sm">
            {data.faq_hits.map((f) => (
              <li key={f.faq_item_id} className="flex gap-3 py-2">
                <span className="min-w-0 flex-1 break-words">{f.question}</span>
                <span className="shrink-0 font-medium">{f.count}×</span>
              </li>
            ))}
          </ol>
        </section>
      )}
    </div>
  );
}
