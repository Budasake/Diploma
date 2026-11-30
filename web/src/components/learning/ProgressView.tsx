import type { Progress, TopicProgress } from "@/lib/types";

/** Student's own progress: whole course on top, then one row per topic. */
export default function ProgressView({ progress }: { progress: Progress }) {
  const t = progress.total;
  if (t.term_count === 0 && t.quiz_count === 0) {
    return (
      <p className="glass rounded-2xl p-6 text-center text-sm text-muted">
        Багш одоогоор сорил, нэр томьёо баталгаажуулаагүй байна.
      </p>
    );
  }
  return (
    <div className="space-y-6">
      <div className="grid gap-3 sm:grid-cols-3">
        <Stat label="Цээжилсэн нэр томьёо" value={`${t.mastered} / ${t.term_count}`} hint="4–5-р хайрцагт орсон карт" />
        <Stat label="Өгсөн сорил" value={String(t.attempts)} hint={t.best_percent !== null ? `Хамгийн сайн ${t.best_percent}%` : "Одоогоор алга"} />
        <Stat label="Өнөөдөр давтах" value={String(t.due_now)} hint="Шинэ болон хугацаа нь болсон карт" />
      </div>
      {progress.topics.length > 0 && (
        <div className="glass overflow-x-auto rounded-2xl">
          <table className="w-full min-w-[36rem] text-sm">
            <thead className="text-left text-xs text-muted">
              <tr className="border-b border-border">
                <th className="px-4 py-3 font-medium">Сэдэв</th>
                <th className="px-4 py-3 font-medium">Нэр томьёо</th>
                <th className="px-4 py-3 font-medium">Сорил</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {progress.topics.map((row) => (
                <Row key={row.topic_id ?? "none"} row={row} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="glass rounded-2xl p-5">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-2xl font-bold">{value}</p>
      <p className="mt-1 text-xs text-muted">{hint}</p>
    </div>
  );
}

function Row({ row }: { row: TopicProgress }) {
  const mastered = row.term_count ? Math.round((100 * row.mastered) / row.term_count) : 0;
  const seen = row.term_count ? Math.round((100 * row.cards_seen) / row.term_count) : 0;
  return (
    <tr>
      <td className="px-4 py-3 font-medium">{row.title}</td>
      <td className="px-4 py-3">
        {row.term_count === 0 ? (
          <span className="text-muted">—</span>
        ) : (
          <div className="w-48">
            <div className="relative h-2 overflow-hidden rounded-full bg-surface-2" title={`Үзсэн ${seen}%, цээжилсэн ${mastered}%`}>
              <div className="absolute inset-y-0 left-0 bg-primary/40" style={{ width: `${seen}%` }} />
              <div className="absolute inset-y-0 left-0 bg-emerald-400" style={{ width: `${mastered}%` }} />
            </div>
            <p className="mt-1 text-xs text-muted">
              {row.mastered}/{row.term_count} цээжилсэн · {row.cards_seen} үзсэн
            </p>
          </div>
        )}
      </td>
      <td className="px-4 py-3">
        {row.quiz_count === 0 ? (
          <span className="text-muted">—</span>
        ) : row.attempts === 0 ? (
          <span className="text-muted">Өгөөгүй ({row.quiz_count} асуулт)</span>
        ) : (
          <span>
            Сүүлийн {row.last_percent}% · Шилдэг {row.best_percent}%{" "}
            <span className="text-xs text-muted">({row.attempts} удаа)</span>
          </span>
        )}
      </td>
    </tr>
  );
}
