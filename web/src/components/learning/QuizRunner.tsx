"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, Check, ListChecks, LoaderCircle, RotateCcw, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { formatDate } from "@/lib/format";
import type { QuizAttempt, QuizResult, QuizStart, TopicProgress } from "@/lib/types";

const LETTERS = ["A", "B", "C", "D"];
const SIZES = [5, 10, 20];

/** Student quiz: choose topic → answer one question at a time → score, right answers, sources. */
export default function QuizRunner({
  courseId,
  scopes,
  attempts,
}: {
  courseId: number;
  scopes: TopicProgress[]; // [whole course, ...topics] with question counts
  attempts: QuizAttempt[];
}) {
  const router = useRouter();
  const [scope, setScope] = useState<number | null>(null); // topic id, null = whole course
  const [size, setSize] = useState(10);
  const [quiz, setQuiz] = useState<QuizStart | null>(null);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [index, setIndex] = useState(0);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function call<T>(url: string, body: object): Promise<T | null> {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return null;
      }
      return (await res.json()) as T;
    } catch {
      setError(NETWORK_ERROR);
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function begin() {
    const started = await call<QuizStart>(`/api/courses/${courseId}/quiz`, { topic_id: scope, size });
    if (started) {
      setQuiz(started);
      setAnswers({});
      setIndex(0);
      setResult(null);
    }
  }

  async function finish() {
    if (!quiz) return;
    const unanswered = quiz.questions.length - Object.keys(answers).length;
    if (unanswered > 0 && !confirm(`${unanswered} асуултад хариулаагүй байна. Дуусгах уу?`)) return;
    const graded = await call<QuizResult>(`/api/courses/${courseId}/quiz/${quiz.attempt_id}/submit`, { answers });
    if (graded) {
      setResult(graded);
      setQuiz(null);
      router.refresh(); // update the history list
    }
  }

  // ---------- result ----------
  if (result) {
    const percent = Math.round((100 * result.score) / result.total);
    return (
      <div className="space-y-6">
        <div className="glass flex flex-wrap items-center gap-5 rounded-2xl p-6">
          <div
            className={`flex h-20 w-20 shrink-0 items-center justify-center rounded-full border-4 text-xl font-bold ${
              percent >= 80 ? "border-blue-500 text-blue-700" : percent >= 50 ? "border-amber-400 text-amber-800" : "border-red-400 text-red-700"
            }`}
          >
            {percent}%
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xl font-semibold">
              {result.score} / {result.total} зөв
            </p>
            <p className="mt-1 text-sm text-muted">
              {percent >= 80 ? "Маш сайн! 🎉" : percent >= 50 ? "Сайн байна. Алдсан асуултуудаа доороос давтаарай." : "Материалаа дахин уншаад оролдоорой."}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setResult(null)}
            className="inline-flex items-center gap-2 rounded-xl bg-primary px-5 py-2 text-sm font-medium text-white"
          >
            <RotateCcw className="h-4 w-4" /> Дахин сорил
          </button>
        </div>
        <ol className="space-y-3">
          {result.items.map((item, n) => (
            <li key={item.question_id} className="glass rounded-2xl p-4 sm:p-5">
              <p className="flex gap-2 font-medium">
                {item.is_correct ? (
                  <Check className="mt-0.5 h-5 w-5 shrink-0 text-blue-700" aria-label="Зөв" />
                ) : (
                  <X className="mt-0.5 h-5 w-5 shrink-0 text-red-700" aria-label="Буруу" />
                )}
                <span className="min-w-0 break-words">
                  {n + 1}. {item.question ?? "(Энэ асуултыг багш устгасан)"}
                </span>
              </p>
              <ul className="mt-3 space-y-1 text-sm">
                {item.options.map((o, i) => {
                  const correct = i === item.correct_index;
                  const chosen = i === item.chosen_index;
                  return (
                    <li
                      key={i}
                      className={`flex gap-2 rounded-lg px-2 py-1 ${
                        correct ? "bg-blue-500/10 text-blue-700" : chosen ? "bg-red-500/10 text-red-700" : "text-muted"
                      }`}
                    >
                      <span className="font-mono">{LETTERS[i]}.</span>
                      <span className="min-w-0 flex-1 break-words">{o}</span>
                      {chosen && <span className="shrink-0 text-xs">таны хариулт</span>}
                    </li>
                  );
                })}
              </ul>
              {item.chosen_index === null && item.question && <p className="mt-2 text-xs text-amber-800">Хариулаагүй</p>}
              {item.explanation && <p className="mt-2 text-sm break-words text-muted">💡 {item.explanation}</p>}
              {item.material_id && (
                <Link
                  href={`/student/courses/${courseId}/materials/${item.material_id}${item.page ? `?page=${item.page}` : ""}`}
                  className="mt-2 inline-block text-xs text-primary-soft-foreground hover:underline"
                >
                  {item.filename}
                  {item.page ? `, ${item.page}-р хуудсыг нээх` : " — материалыг нээх"} →
                </Link>
              )}
            </li>
          ))}
        </ol>
      </div>
    );
  }

  // ---------- answering ----------
  if (quiz) {
    const q = quiz.questions[index];
    const last = index === quiz.questions.length - 1;
    const answered = Object.keys(answers).length;
    return (
      <div className="grid gap-6 lg:grid-cols-[1fr_18rem]">
        <section className="min-w-0 space-y-4">
          <div className="flex items-center justify-between text-sm text-muted">
            <span>
              <strong className="text-foreground">Асуулт {index + 1}</strong> / {quiz.questions.length}
            </span>
            <span>{answered} хариулсан</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-surface-2">
            <div className="h-full rounded-full bg-primary transition-[width]" style={{ width: `${((index + 1) / quiz.questions.length) * 100}%` }} />
          </div>
          <div className="glass rounded-3xl p-6 sm:p-8">
            <h2 id="quiz-question" className="text-xl leading-snug font-extrabold break-words sm:text-2xl">
              {q.question}
            </h2>
            <div className="mt-6 space-y-2.5" role="radiogroup" aria-labelledby="quiz-question">
              {q.options.map((o, i) => {
                const selected = answers[q.id] === i;
                return (
                  <button
                    key={i}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    onClick={() => setAnswers((a) => ({ ...a, [q.id]: i }))}
                    className={`flex w-full items-center gap-3.5 rounded-2xl border-2 px-4 py-3.5 text-left transition-colors ${
                      selected ? "border-primary bg-primary-soft" : "border-border bg-surface hover:border-primary/40"
                    }`}
                  >
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg font-bold ${
                        selected ? "bg-primary text-white" : "bg-surface-2 text-muted"
                      }`}
                    >
                      {LETTERS[i]}
                    </span>
                    <span className="min-w-0 break-words">{o}</span>
                  </button>
                );
              })}
            </div>
          </div>
          {error && <FormAlert message={error} />}
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setIndex((i) => i - 1)}
              disabled={index === 0}
              className="inline-flex items-center gap-1.5 rounded-xl border border-border bg-surface px-4 py-2.5 text-sm font-semibold hover:bg-surface-2 disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" /> Өмнөх
            </button>
            {last ? (
              <button
                type="button"
                onClick={finish}
                disabled={busy}
                className="inline-flex items-center gap-2 rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
              >
                {busy && <LoaderCircle className="h-4 w-4 animate-spin" />} Дуусгах
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setIndex((i) => i + 1)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover"
              >
                Дараах <ArrowRight className="h-4 w-4" />
              </button>
            )}
          </div>
        </section>

        <aside aria-labelledby="quiz-nav" className="glass h-fit rounded-2xl p-5">
          <h2 id="quiz-nav" className="font-extrabold">Асуултууд</h2>
          <div className="mt-3 grid grid-cols-5 gap-2">
            {quiz.questions.map((item, i) => {
              const isCurrent = i === index;
              const isAnswered = answers[item.id] !== undefined;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setIndex(i)}
                  aria-current={isCurrent ? "step" : undefined}
                  aria-label={`${i + 1}-р асуулт${isAnswered ? ", хариулсан" : ""}`}
                  className={`h-11 rounded-xl text-sm font-bold ${
                    isCurrent
                      ? "bg-primary text-white"
                      : isAnswered
                        ? "bg-primary-soft text-primary-soft-foreground"
                        : "border border-border bg-surface text-muted hover:border-primary/40"
                  }`}
                >
                  {i + 1}
                </button>
              );
            })}
          </div>
          <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded bg-primary-soft" /> Хариулсан
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded border border-border" /> Хариулаагүй
            </span>
          </div>
          <button
            type="button"
            onClick={finish}
            disabled={busy}
            className="mt-4 w-full rounded-xl border border-primary py-2.5 text-sm font-semibold text-primary hover:bg-primary-soft disabled:opacity-60"
          >
            Сорилыг дуусгах
          </button>
          <p className="mt-3 text-xs leading-relaxed text-muted">
            Зөв хариултыг дуусгасны дараа тайлбар болон эх хуудасны хамт харуулна.
          </p>
        </aside>
      </div>
    );
  }

  // ---------- choose ----------
  const available = scopes.filter((s) => s.quiz_count > 0);
  return (
    <div className="grid gap-8 lg:grid-cols-[1fr_22rem]">
      <section className="glass h-fit rounded-2xl p-5 sm:p-6">
        <p className="flex items-center gap-2 font-semibold">
          <ListChecks className="h-5 w-5 text-primary-soft-foreground" /> Шинэ сорил
        </p>
        {available.length === 0 ? (
          <p className="mt-3 text-sm text-muted">Багш сорилын асуулт баталгаажуулаагүй байна.</p>
        ) : (
          <>
            <p className="mt-4 mb-2 text-sm text-muted">Сэдэв</p>
            <div className="flex flex-wrap gap-2">
              {available.map((s) => (
                <button
                  key={s.topic_id ?? "all"}
                  type="button"
                  onClick={() => setScope(s.topic_id)}
                  className={`rounded-xl border px-3 py-1.5 text-sm ${
                    scope === s.topic_id ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-2"
                  }`}
                >
                  {s.title} <span className="text-muted">({s.quiz_count})</span>
                </button>
              ))}
            </div>
            <p className="mt-4 mb-2 text-sm text-muted">Асуултын тоо</p>
            <div className="flex gap-2">
              {SIZES.map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setSize(n)}
                  className={`rounded-xl border px-3 py-1.5 text-sm ${size === n ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-2"}`}
                >
                  {n}
                </button>
              ))}
            </div>
            {error && (
              <div className="mt-4">
                <FormAlert message={error} />
              </div>
            )}
            <button
              type="button"
              onClick={begin}
              disabled={busy || !available.some((s) => s.topic_id === scope)}
              className="mt-6 inline-flex items-center gap-2 rounded-xl bg-primary px-6 py-2.5 text-sm font-medium text-white disabled:opacity-60"
            >
              {busy && <LoaderCircle className="h-4 w-4 animate-spin" />} Сорил эхлүүлэх
            </button>
          </>
        )}
      </section>
      <section className="min-w-0">
        <h2 className="mb-3 font-semibold">Өмнөх сорилууд</h2>
        {attempts.length === 0 ? (
          <p className="text-sm text-muted">Одоогоор сорил өгөөгүй байна.</p>
        ) : (
          <ul className="glass divide-y divide-border overflow-hidden rounded-2xl">
            {attempts.map((a) => (
              <li key={a.id} className="flex items-center gap-3 px-4 py-3 text-sm">
                <span className="min-w-0 flex-1">
                  <span className="block truncate">{a.topic_title ?? "Бүх хичээл"}</span>
                  <span className="text-xs text-muted">{formatDate(a.finished_at)}</span>
                </span>
                <span className="shrink-0 font-medium">
                  {a.score}/{a.total}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
