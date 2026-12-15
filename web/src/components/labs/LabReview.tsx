"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileText,
  LoaderCircle,
  RotateCcw,
  Send,
  Sparkles,
  Undo2,
  XCircle,
} from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { formatDateTime, formatSize, formatTimeLeft } from "@/lib/format";
import {
  submissionFileUrl,
  type LabSubmissions,
  type RosterRow,
  type SubmissionStatus,
  type TeacherSubmission,
} from "@/lib/types";

const POLL_MS = 3000;

const STATUS: Record<
  SubmissionStatus | "none",
  { label: string; cls: string }
> = {
  none: { label: "Илгээгээгүй", cls: "bg-slate-500/10 text-slate-700" },
  submitted: {
    label: "AI шалгаж байна",
    cls: "bg-amber-500/10 text-amber-800",
  },
  ai_reviewed: {
    label: "Шалгах",
    cls: "bg-primary-soft text-primary-soft-foreground",
  },
  ai_failed: {
    label: "Гараар шалгах",
    cls: "bg-orange-500/10 text-orange-800",
  },
  returned: { label: "Буцаасан", cls: "bg-emerald-500/10 text-emerald-800" },
};

const AI_ERROR: Record<string, string> = {
  llm_limit: "Өнөөдрийн AI ашиглалтын хязгаар дууссан.",
  no_text: "Файлаас текст уншигдсангүй (скан зураг байж магадгүй).",
  interrupted: "Сервер дахин эхэлсэн тул AI шалгалт тасарсан.",
  ai_error: "AI шалгах үед алдаа гарлаа.",
};

/** Feedback text prefilled from the AI review — the teacher edits it before returning. */
function draftFeedback(sub: TeacherSubmission): string {
  const r = sub.ai_review;
  if (!r) return "";
  const parts = [r.summary];
  if (r.strengths.length)
    parts.push(`Сайн тал:\n${r.strengths.map((s) => `- ${s}`).join("\n")}`);
  if (r.issues.length)
    parts.push(`Засах зүйл:\n${r.issues.map((s) => `- ${s}`).join("\n")}`);
  if (r.suggestions.length)
    parts.push(`Зөвлөмж:\n${r.suggestions.map((s) => `- ${s}`).join("\n")}`);
  return parts.join("\n\n");
}

/**
 * Teacher's review of one lab: every enrolled student with their hand-in status.
 * Picking a student shows the file, the AI's review (only the teacher sees it) and a
 * grade form prefilled from the AI — the teacher decides and returns it to the student.
 */
export default function LabReview({
  courseId,
  initial,
}: {
  courseId: number;
  initial: LabSubmissions;
}) {
  const [data, setData] = useState(initial);
  const [openId, setOpenId] = useState<number | null>(
    initial.rows.find((r) => r.submission?.status === "ai_reviewed")
      ?.student_id ?? null,
  );
  const lab = data.lab;
  const url = `/api/courses/${courseId}/labs/${lab.id}/submissions`;

  async function reload() {
    try {
      const res = await fetch(url, { cache: "no-store" });
      if (res.ok) setData((await res.json()) as LabSubmissions);
    } catch {
      // next tick
    }
  }

  const anyRunning = data.rows.some(
    (r) => r.submission?.status === "submitted",
  );
  useEffect(() => {
    if (!anyRunning) return;
    const timer = setInterval(reload, POLL_MS);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [anyRunning]);

  function replace(sub: TeacherSubmission) {
    setData((d) => ({
      ...d,
      rows: d.rows.map((r) =>
        r.submission?.id === sub.id ? { ...r, submission: sub } : r,
      ),
    }));
  }

  const open = data.rows.find((r) => r.student_id === openId) ?? null;
  const counts = lab.counts;

  return (
    <div className="space-y-5">
      <div className="glass rounded-2xl p-5">
        <div className="flex flex-wrap items-start gap-4">
          <div className="min-w-0 flex-1">
            <h1 className="text-2xl font-bold tracking-tight">{lab.title}</h1>
            <p className="mt-1 text-sm text-muted">
              {lab.week ? `${lab.week}-р 7 хоног · ` : ""}
              {lab.max_score} оноо ·{" "}
              {lab.due_at
                ? `Хугацаа: ${formatDateTime(lab.due_at)} (${formatTimeLeft(lab.due_at)})`
                : "Хугацаагүй"}
              {lab.due_at && !lab.allow_late && " · Хоцорч илгээхгүй"}
            </p>
            {lab.material_id && lab.material_filename && (
              <Link
                href={`/teacher/courses/${courseId}/materials/${lab.material_id}`}
                className="mt-2 inline-flex max-w-full items-center gap-1.5 text-sm font-medium text-primary hover:underline"
              >
                <FileText className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span className="truncate">
                  Даалгавар: {lab.material_filename}
                </span>
              </Link>
            )}
          </div>
          {counts && (
            <dl className="flex gap-5 text-center text-sm">
              <Stat
                label="Илгээсэн"
                value={`${counts.submitted}/${counts.students}`}
              />
              <Stat label="Хоцорсон" value={counts.late} />
              <Stat label="Шалгах" value={counts.ai_reviewed} />
              <Stat label="Буцаасан" value={counts.returned} />
            </dl>
          )}
        </div>
        {lab.instructions && (
          <p className="mt-3 text-sm whitespace-pre-line text-muted">
            {lab.instructions}
          </p>
        )}
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]">
        <ul
          className="glass h-fit divide-y divide-border overflow-hidden rounded-2xl"
          aria-label="Оюутнууд"
        >
          {data.rows.length === 0 && (
            <li className="px-4 py-6 text-center text-sm text-muted">
              Хичээлд оюутан алга.
            </li>
          )}
          {data.rows.map((row) => (
            <li key={row.student_id}>
              <button
                type="button"
                onClick={() => setOpenId(row.student_id)}
                aria-current={row.student_id === openId ? "true" : undefined}
                className={`flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-surface-2/60 ${
                  row.student_id === openId ? "bg-primary-soft/60" : ""
                }`}
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium">
                    {row.student_name}
                  </span>
                  <span className="block truncate text-xs text-muted">
                    {row.submission
                      ? `${formatDateTime(row.submission.submitted_at)}${row.submission.is_late ? " · хоцорсон" : ""}`
                      : row.student_email}
                  </span>
                </span>
                {row.submission?.status === "returned" &&
                row.submission.score != null ? (
                  <span className="text-sm font-semibold">
                    {row.submission.score}/{lab.max_score}
                  </span>
                ) : row.submission?.ai_review ? (
                  <span
                    className="text-xs text-muted"
                    title="AI санал болгосон оноо"
                  >
                    AI {row.submission.ai_review.score}
                  </span>
                ) : null}
                <StatusBadge row={row} />
              </button>
            </li>
          ))}
        </ul>

        <div className="min-w-0">
          {open?.submission ? (
            <SubmissionPanel
              key={`${open.submission.id}-${open.submission.attempt}-${open.submission.ai_reviewed_at ?? ""}`}
              courseId={courseId}
              labId={lab.id}
              maxScore={lab.max_score}
              sub={open.submission}
              onChange={replace}
            />
          ) : (
            <div className="glass rounded-2xl px-6 py-10 text-center text-sm text-muted">
              {open
                ? `${open.student_name} одоогоор ажлаа илгээгээгүй байна.`
                : "Зүүн талаас оюутан сонгоно уу."}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="text-lg font-bold">{value}</dd>
    </div>
  );
}

function StatusBadge({ row }: { row: RosterRow }) {
  const s = STATUS[row.submission?.status ?? "none"];
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${s.cls}`}
    >
      {row.submission?.status === "submitted" && (
        <LoaderCircle
          className="h-3 w-3 animate-spin motion-reduce:animate-none"
          aria-hidden="true"
        />
      )}
      {s.label}
    </span>
  );
}

function SubmissionPanel({
  courseId,
  labId,
  maxScore,
  sub,
  onChange,
}: {
  courseId: number;
  labId: number;
  maxScore: number;
  sub: TeacherSubmission;
  onChange: (sub: TeacherSubmission) => void;
}) {
  const [score, setScore] = useState<string>(
    String(sub.score ?? sub.ai_review?.score ?? ""),
  );
  const [feedback, setFeedback] = useState(sub.feedback ?? draftFeedback(sub));
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const base = `/api/courses/${courseId}/labs/${labId}/submissions/${sub.id}`;
  const review = sub.ai_review;
  const returned = sub.status === "returned";

  async function call(path: string, init: RequestInit, done: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await fetch(`${base}${path}`, init);
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return;
      }
      onChange((await res.json()) as TeacherSubmission);
      setNotice(done);
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(false);
    }
  }

  function grade(returnToStudent: boolean) {
    call(
      "",
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          score: Number(score),
          feedback: feedback.trim() || null,
          return_to_student: returnToStudent,
        }),
      },
      returnToStudent
        ? "Оюутанд буцаалаа — оноо, санал нь харагдана."
        : "Ноорог хадгаллаа (оюутанд харагдахгүй).",
    );
  }

  return (
    <div className="space-y-4">
      <div className="glass rounded-2xl p-5">
        <div className="flex flex-wrap items-center gap-3">
          <div className="min-w-0 flex-1">
            <h2 className="font-semibold">{sub.student_name}</h2>
            <p className="text-xs text-muted">
              {formatDateTime(sub.submitted_at)}
              {sub.is_late && (
                <span className="font-medium text-red-700"> · хоцорсон</span>
              )}
              {sub.attempt > 1 && ` · ${sub.attempt}-р илгээлт`}
            </p>
          </div>
          <div className="flex min-w-0 max-w-full flex-wrap gap-2">
            {sub.files.map((f) => (
              <a
                key={f.id}
                href={submissionFileUrl(courseId, labId, sub.id, f.id)}
                target="_blank"
                rel="noopener"
                className="inline-flex h-10 min-w-0 max-w-full items-center gap-2 rounded-xl border border-border px-3 text-sm hover:bg-surface-2"
              >
                <ExternalLink className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span className="truncate">{f.filename}</span>
                <span className="shrink-0 text-xs text-muted">
                  {formatSize(f.size_bytes)}
                </span>
              </a>
            ))}
          </div>
        </div>
        {sub.note && (
          <p className="mt-3 rounded-xl bg-surface-2/60 px-3 py-2 text-sm">
            <span className="font-medium">Оюутны тайлбар: </span>
            {sub.note}
          </p>
        )}
      </div>

      {/* AI review — teacher only */}
      <section
        className="glass rounded-2xl p-5"
        aria-labelledby={`ai-${sub.id}`}
      >
        <div className="flex flex-wrap items-center gap-2">
          <h3
            id={`ai-${sub.id}`}
            className="flex items-center gap-1.5 font-semibold"
          >
            <Sparkles className="h-4 w-4 text-primary" aria-hidden="true" />{" "}
            AI-ийн дүгнэлт
          </h3>
          <span className="text-xs text-muted">зөвхөн танд харагдана</span>
          {!returned && sub.status !== "submitted" && (
            <button
              type="button"
              onClick={() =>
                call("/review", { method: "POST" }, "AI дахин шалгаж байна…")
              }
              disabled={busy}
              className="ml-auto inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg px-2.5 text-sm text-muted hover:bg-surface-2 hover:text-foreground disabled:opacity-50"
            >
              <RotateCcw className="h-4 w-4" aria-hidden="true" /> Дахин
              шалгуулах
            </button>
          )}
        </div>

        {sub.status === "submitted" && (
          <p className="mt-3 flex items-center gap-2 text-sm text-muted">
            <LoaderCircle
              className="h-4 w-4 animate-spin motion-reduce:animate-none"
              aria-hidden="true"
            />
            AI ажлыг даалгавартай харьцуулж байна…
          </p>
        )}
        {!review && sub.ai_error && (
          <p className="mt-3 flex items-start gap-2 text-sm text-orange-800">
            <AlertTriangle
              className="mt-0.5 h-4 w-4 shrink-0"
              aria-hidden="true"
            />
            {AI_ERROR[sub.ai_error] ?? AI_ERROR.ai_error} Та файлыг нээж гараар
            үнэлж болно.
          </p>
        )}
        {review && (
          <div className="mt-3 space-y-3 text-sm">
            <div className="flex flex-wrap items-center gap-3">
              <span className="rounded-xl bg-primary-soft px-3 py-1.5 font-semibold text-primary-soft-foreground">
                Санал болгох оноо: {review.score}/{maxScore}
              </span>
              <span
                className={`inline-flex items-center gap-1 text-sm font-medium ${
                  review.meets_requirements
                    ? "text-emerald-800"
                    : "text-red-700"
                }`}
              >
                {review.meets_requirements ? (
                  <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <XCircle className="h-4 w-4" aria-hidden="true" />
                )}
                {review.meets_requirements
                  ? "Гол шаардлагыг хангасан"
                  : "Гол шаардлага дутуу"}
              </span>
            </div>
            <p>{review.summary}</p>
            <ReviewList
              title="Сайн тал"
              items={review.strengths}
              tone="text-emerald-800"
            />
            <ReviewList
              title="Алдаа, дутуу зүйл"
              items={review.issues}
              tone="text-red-700"
            />
            <ReviewList
              title="Зөвлөмж"
              items={review.suggestions}
              tone="text-primary-soft-foreground"
            />
          </div>
        )}
      </section>

      {/* Teacher's grade */}
      <section className="glass space-y-3 rounded-2xl p-5" aria-label="Үнэлгээ">
        <h3 className="font-semibold">Таны үнэлгээ</h3>
        {error && <FormAlert message={error} />}
        {notice && (
          <p
            role="status"
            className="rounded-xl bg-primary-soft px-3 py-2 text-sm font-medium text-primary-soft-foreground"
          >
            {notice}
          </p>
        )}
        {returned && (
          <p className="flex items-center gap-2 text-sm text-emerald-800">
            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
            {sub.returned_at
              ? `${formatDateTime(sub.returned_at)}-д оюутанд буцаасан.`
              : "Оюутанд буцаасан."}
          </p>
        )}
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Оноо (дээд {maxScore})</span>
          <input
            type="number"
            min={0}
            max={maxScore}
            step={0.5}
            required
            value={score}
            onChange={(e) => setScore(e.target.value)}
            className="h-11 w-32 rounded-xl border border-border bg-surface px-3 text-sm outline-none focus:border-primary"
          />
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Оюутанд өгөх санал</span>
          <textarea
            rows={8}
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            className="w-full rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary"
          />
          {review && !sub.feedback && (
            <span className="mt-1 block text-xs text-muted">
              AI-ийн дүгнэлтээс урьдчилан бөглөсөн — засаад илгээнэ үү.
            </span>
          )}
        </label>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => grade(true)}
            disabled={busy || score === ""}
            className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
          >
            <Send className="h-4 w-4" aria-hidden="true" />{" "}
            {returned ? "Шинэчилж буцаах" : "Оюутанд буцаах"}
          </button>
          {!returned && (
            <button
              type="button"
              onClick={() => grade(false)}
              disabled={busy || score === ""}
              className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl border border-border px-4 text-sm font-medium hover:bg-surface-2 disabled:opacity-50"
            >
              <Clock className="h-4 w-4" aria-hidden="true" /> Ноорог хадгалах
            </button>
          )}
          {returned && (
            <button
              type="button"
              onClick={() =>
                call(
                  "/reopen",
                  { method: "POST" },
                  "Буцаалтыг цуцаллаа — оюутан дахин илгээж болно.",
                )
              }
              disabled={busy}
              className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl border border-border px-4 text-sm font-medium hover:bg-surface-2 disabled:opacity-50"
            >
              <Undo2 className="h-4 w-4" aria-hidden="true" /> Дахин илгээлгэх
            </button>
          )}
        </div>
      </section>
    </div>
  );
}

function ReviewList({
  title,
  items,
  tone,
}: {
  title: string;
  items: string[];
  tone: string;
}) {
  if (!items.length) return null;
  return (
    <div>
      <p className={`font-medium ${tone}`}>{title}</p>
      <ul className="mt-1 list-disc space-y-0.5 pl-5">
        {items.map((x, i) => (
          <li key={i}>{x}</li>
        ))}
      </ul>
    </div>
  );
}
