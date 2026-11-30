import { formatDate } from "@/lib/format";
import type { StudentsProgress } from "@/lib/types";

/** Teacher: every enrolled student's quizzes and flashcards. */
export default function StudentsProgressTable({ data }: { data: StudentsProgress }) {
  if (data.students.length === 0) {
    return <p className="glass rounded-2xl p-6 text-center text-sm text-muted">Хичээлд оюутан нэгдээгүй байна.</p>;
  }
  return (
    <div className="glass overflow-x-auto rounded-2xl">
      <table className="w-full min-w-[40rem] text-sm">
        <thead className="text-left text-xs text-muted">
          <tr className="border-b border-border">
            <th className="px-4 py-3 font-medium">Оюутан</th>
            <th className="px-4 py-3 font-medium">Сорил</th>
            <th className="px-4 py-3 font-medium">Дундаж оноо</th>
            <th className="px-4 py-3 font-medium">Нэр томьёо ({data.term_count})</th>
            <th className="px-4 py-3 font-medium">Сүүлд идэвхтэй</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {data.students.map((s) => (
            <tr key={s.student_id}>
              <td className="px-4 py-3">
                <p className="font-medium">{s.full_name}</p>
                <p className="text-xs break-all text-muted">{s.email}</p>
              </td>
              <td className="px-4 py-3">{s.attempts}</td>
              <td className="px-4 py-3">
                {s.average_percent === null ? (
                  <span className="text-muted">—</span>
                ) : (
                  <span className={s.average_percent >= 80 ? "text-emerald-300" : s.average_percent >= 50 ? "text-amber-300" : "text-red-300"}>
                    {s.average_percent}%
                  </span>
                )}
              </td>
              <td className="px-4 py-3">
                {s.mastered} цээжилсэн <span className="text-xs text-muted">/ {s.cards_seen} үзсэн</span>
              </td>
              <td className="px-4 py-3 text-muted">{s.last_activity ? formatDate(s.last_activity) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
