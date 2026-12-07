"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Check, CheckCheck, FileText, LoaderCircle, Pencil, Plus, Sparkles, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import type { DraftJobStats, DraftQuiz, DraftSummary, DraftTerm, Drafts, Material, ReviewStatus } from "@/lib/types";

const inputClass =
  "w-full rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/30";
const POLL_MS = 3000;
const LETTERS = ["A", "B", "C", "D"];

const STATUS: Record<ReviewStatus, { label: string; className: string }> = {
  draft: { label: "Ноорог", className: "border-amber-400/30 bg-amber-500/10 text-amber-800" },
  approved: { label: "Батлагдсан", className: "border-blue-400/40 bg-blue-500/10 text-blue-700" },
  rejected: { label: "Татгалзсан", className: "border-border bg-surface-2 text-muted" },
};

/** Teacher's review page: generate AI drafts per material, then edit / approve / reject them. */
export default function DraftReview({
  courseId,
  materials,
  drafts,
}: {
  courseId: number;
  materials: Material[];
  drafts: Drafts;
}) {
  const router = useRouter();
  const ready = materials.filter((m) => m.status === "ready");
  const [selected, setSelected] = useState<number | null>(ready[0]?.id ?? null);
  const [busy, setBusy] = useState<string | null>(null);
  const [editing, setEditing] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const running = drafts.jobs.some((j) => j.status === "running");
  // While Gemini is writing, reload the page data every few seconds.
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => router.refresh(), POLL_MS);
    return () => clearInterval(timer);
  }, [running, router]);

  async function run(key: string, url: string, init: RequestInit): Promise<boolean> {
    setBusy(key);
    setError(null);
    try {
      const res = await fetch(url, init);
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return false;
      }
      router.refresh();
      return true;
    } catch {
      setError(NETWORK_ERROR);
      return false;
    } finally {
      setBusy(null);
    }
  }

  function patch(kind: "summaries" | "glossary" | "quiz", id: number, body: object, key = `${kind}-${id}`) {
    return run(key, `/api/courses/${courseId}/${kind}/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  if (ready.length === 0) {
    return (
      <p className="glass rounded-2xl p-6 text-center text-sm text-muted">
        Эхлээд хичээлийн хуудаснаас материал оруулна уу. Файл боловсруулагдаж «Бэлэн» болсны дараа энд ноорог үүсгэнэ.
      </p>
    );
  }

  const material = ready.find((m) => m.id === selected) ?? ready[0];
  const job = drafts.jobs.find((j) => j.material_id === material.id);
  const mine = <T extends { material_id: number }>(items: T[]) => items.filter((i) => i.material_id === material.id);
  const summaries = sortByStatus(mine(drafts.summaries));
  const glossary = sortByStatus(mine(drafts.glossary));
  const quiz = sortByStatus(mine(drafts.quiz));
  const waiting = [...summaries, ...glossary, ...quiz].filter((i) => i.review_status === "draft").length;
  const hasAny = summaries.length + glossary.length + quiz.length > 0;
  const isRunning = job?.status === "running";

  return (
    <div className="grid gap-6 lg:grid-cols-[16rem_1fr]">
      {/* Materials */}
      <nav className="glass h-fit divide-y divide-border overflow-hidden rounded-2xl">
        {ready.map((m) => {
          const count = [...drafts.summaries, ...drafts.glossary, ...drafts.quiz].filter(
            (i) => i.material_id === m.id && i.review_status === "draft",
          ).length;
          const mJob = drafts.jobs.find((j) => j.material_id === m.id);
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => {
                setSelected(m.id);
                setEditing(null);
              }}
              className={`flex w-full min-w-0 items-center gap-2 px-4 py-3 text-left text-sm hover:bg-surface-2/60 ${
                m.id === material.id ? "bg-surface-2/80" : ""
              }`}
            >
              <FileText className="h-4 w-4 shrink-0 text-muted" />
              <span className="min-w-0 flex-1 truncate">{m.filename}</span>
              {mJob?.status === "running" ? (
                <LoaderCircle className="h-4 w-4 shrink-0 animate-spin text-primary-soft-foreground" />
              ) : count > 0 ? (
                <span className="shrink-0 rounded-full bg-amber-500/15 px-2 text-xs text-amber-800">{count}</span>
              ) : null}
            </button>
          );
        })}
      </nav>

      <div className="min-w-0 space-y-6">
        {/* Generate */}
        <div className="glass rounded-2xl p-5">
          <div className="flex flex-wrap items-center gap-3">
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium">{material.filename}</p>
              <p className="mt-0.5 text-sm text-muted">
                <JobLine job={job} />
              </p>
            </div>
            {waiting > 0 && !isRunning && (
              <button
                type="button"
                disabled={busy !== null}
                onClick={() => {
                  if (confirm(`Үлдсэн ${waiting} ноорог бүгдийг батлах уу? Та уншиж шалгасан гэдэгт итгэлтэй байна уу?`))
                    run("approve-all", `/api/courses/${courseId}/materials/${material.id}/drafts/approve-all`, {
                      method: "POST",
                    });
                }}
                className="inline-flex items-center gap-1.5 rounded-xl border border-blue-400/40 px-4 py-2 text-sm text-blue-700 hover:bg-blue-500/10 disabled:opacity-60"
              >
                {busy === "approve-all" ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <CheckCheck className="h-4 w-4" />}
                Бүгдийг батлах ({waiting})
              </button>
            )}
            <button
              type="button"
              disabled={busy !== null || isRunning}
              title={
                hasAny ? "Байгаа зүйлсийг устгахгүй. Зөвхөн шинэ нэр томьёо, асуулт нэмнэ; давхардлыг алгасна." : undefined
              }
              onClick={() => {
                run("generate", `/api/courses/${courseId}/materials/${material.id}/drafts`, { method: "POST" });
              }}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-gradient px-5 py-2 text-sm font-medium text-white disabled:opacity-60"
            >
              {busy === "generate" || isRunning ? (
                <LoaderCircle className="h-4 w-4 animate-spin" />
              ) : hasAny ? (
                <Plus className="h-4 w-4" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {isRunning ? "Бэлтгэж байна…" : hasAny ? "Шинээр нэмж үүсгэх" : "AI ноорог үүсгэх"}
            </button>
          </div>
          {isRunning && (
            <p className="mt-3 text-sm text-muted">
              {hasAny
                ? "Gemini байгаа нэр томьёо, асуултыг давтахгүйгээр шинийг бичиж байна. Давхардсаныг автоматаар алгасна."
                : "Gemini материалыг уншиж хураангуй, нэр томьёо, сорилын асуулт бичиж байна."}{" "}
              Ихэвчлэн 20–90 секунд болно.
            </p>
          )}
        </div>

        {error && <FormAlert message={error} />}

        {!hasAny && !isRunning && (
          <p className="text-center text-sm text-muted">
            Энэ материалд ноорог алга. «AI ноорог үүсгэх» дарахад Gemini нэг удаа уншаад ноорог бэлтгэнэ — та шалгаж
            батлах хүртэл оюутанд харагдахгүй.
          </p>
        )}

        {summaries.length > 0 && (
          <Section title="Хураангуй" count={summaries.length}>
            {summaries.map((s) => (
              <ItemShell key={s.id} status={s.review_status}>
                {editing === `s-${s.id}` ? (
                  <SummaryForm
                    item={s}
                    busy={busy === `summaries-${s.id}`}
                    onCancel={() => setEditing(null)}
                    onSave={async (content) => {
                      if (await patch("summaries", s.id, { content, review_status: "approved" })) setEditing(null);
                    }}
                  />
                ) : (
                  <ItemRow
                    status={s.review_status}
                    busy={busy === `summaries-${s.id}`}
                    onApprove={() => patch("summaries", s.id, { review_status: "approved" })}
                    onReject={() => patch("summaries", s.id, { review_status: "rejected" })}
                    onEdit={() => setEditing(`s-${s.id}`)}
                  >
                    <p className="text-sm break-words whitespace-pre-line">{s.content}</p>
                  </ItemRow>
                )}
              </ItemShell>
            ))}
          </Section>
        )}

        {glossary.length > 0 && (
          <Section title="Нэр томьёо" count={glossary.length}>
            {glossary.map((t) => (
              <ItemShell key={t.id} status={t.review_status}>
                {editing === `g-${t.id}` ? (
                  <TermForm
                    item={t}
                    busy={busy === `glossary-${t.id}`}
                    onCancel={() => setEditing(null)}
                    onSave={async (body) => {
                      if (await patch("glossary", t.id, { ...body, review_status: "approved" })) setEditing(null);
                    }}
                  />
                ) : (
                  <ItemRow
                    status={t.review_status}
                    busy={busy === `glossary-${t.id}`}
                    onApprove={() => patch("glossary", t.id, { review_status: "approved" })}
                    onReject={() => patch("glossary", t.id, { review_status: "rejected" })}
                    onEdit={() => setEditing(`g-${t.id}`)}
                  >
                    <p className="font-medium break-words">{t.term}</p>
                    <p className="mt-1 text-sm break-words text-muted">{t.definition}</p>
                    <PageLink courseId={courseId} materialId={material.id} page={t.page} />
                  </ItemRow>
                )}
              </ItemShell>
            ))}
          </Section>
        )}

        {quiz.length > 0 && (
          <Section title="Сорилын асуулт" count={quiz.length}>
            {quiz.map((q) => (
              <ItemShell key={q.id} status={q.review_status}>
                {editing === `q-${q.id}` ? (
                  <QuizForm
                    item={q}
                    busy={busy === `quiz-${q.id}`}
                    onCancel={() => setEditing(null)}
                    onSave={async (body) => {
                      if (await patch("quiz", q.id, { ...body, review_status: "approved" })) setEditing(null);
                    }}
                  />
                ) : (
                  <ItemRow
                    status={q.review_status}
                    busy={busy === `quiz-${q.id}`}
                    onApprove={() => patch("quiz", q.id, { review_status: "approved" })}
                    onReject={() => patch("quiz", q.id, { review_status: "rejected" })}
                    onEdit={() => setEditing(`q-${q.id}`)}
                  >
                    <p className="font-medium break-words">{q.question}</p>
                    <ol className="mt-2 space-y-1 text-sm">
                      {q.options.map((o, i) => (
                        <li
                          key={i}
                          className={`flex gap-2 rounded-lg px-2 py-1 ${
                            i === q.correct_index ? "bg-blue-500/10 text-blue-700" : "text-muted"
                          }`}
                        >
                          <span className="font-mono">{LETTERS[i]}.</span>
                          <span className="min-w-0 break-words">{o}</span>
                          {i === q.correct_index && <Check className="ml-auto h-4 w-4 shrink-0" />}
                        </li>
                      ))}
                    </ol>
                    {q.explanation && <p className="mt-2 text-sm break-words text-muted">💡 {q.explanation}</p>}
                    <PageLink courseId={courseId} materialId={material.id} page={q.page} />
                  </ItemRow>
                )}
              </ItemShell>
            ))}
          </Section>
        )}
      </div>
    </div>
  );
}

/** Drafts first (they need attention), then approved, then rejected. */
function sortByStatus<T extends { review_status: ReviewStatus; id: number }>(items: T[]): T[] {
  const order: Record<ReviewStatus, number> = { draft: 0, approved: 1, rejected: 2 };
  return [...items].sort((a, b) => order[a.review_status] - order[b.review_status] || a.id - b.id);
}

function JobLine({ job }: { job: Drafts["jobs"][number] | undefined }) {
  if (!job) return <>Ноорог үүсгээгүй байна.</>;
  if (job.status === "running") return <>Ноорог бэлтгэж байна…</>;
  if (job.status === "failed")
    return (
      <span className="text-red-700">
        Амжилтгүй: {job.error?.includes("429") || job.error?.includes("503") ? "Gemini завгүй байна, дараа дахин оролдоно уу." : job.error}
      </span>
    );
  const tokens = (job.prompt_tokens ?? 0) + (job.output_tokens ?? 0);
  return (
    <>
      Бэлэн · {job.llm_model} · {tokens.toLocaleString("en-US")} токен
      {job.pages_used ? ` · ${job.pages_used} хуудас уншсан` : ""}
      {job.stats && <StatsLine stats={job.stats} />}
    </>
  );
}

/** «Нэмсэн: 3 нэр томьёо, 2 асуулт · Давхардсан тул алгассан: 1 нэр томьёо» */
function StatsLine({ stats }: { stats: DraftJobStats }) {
  const list = (terms: number, quiz: number) =>
    [terms && `${terms} нэр томьёо`, quiz && `${quiz} асуулт`].filter(Boolean).join(", ");
  const added = list(stats.terms_added, stats.quiz_added);
  const skipped = list(stats.terms_skipped, stats.quiz_skipped);
  return (
    <span className="mt-1 block">
      {stats.summary === "added" && "Шинэ хураангуй · "}
      {added ? `Нэмсэн: ${added}` : "Шинэ нэр томьёо, асуулт нэмэгдээгүй"}
      {skipped && ` · Давхардсан тул алгассан: ${skipped}`}
      {stats.summary === "kept" && " · Хураангуй байгаа тул дахин бичээгүй"}
    </span>
  );
}

function Section({ title, count, children }: { title: string; count: number; children: ReactNode }) {
  return (
    <section>
      <h2 className="mb-2 text-sm font-semibold tracking-wide text-muted uppercase">
        {title} <span className="font-normal">({count})</span>
      </h2>
      <ul className="space-y-3">{children}</ul>
    </section>
  );
}

function ItemShell({ status, children }: { status: ReviewStatus; children: ReactNode }) {
  return (
    <li className={`glass rounded-2xl p-4 sm:p-5 ${status === "rejected" ? "opacity-60" : ""}`}>{children}</li>
  );
}

function ItemRow({
  status,
  busy,
  onApprove,
  onReject,
  onEdit,
  children,
}: {
  status: ReviewStatus;
  busy: boolean;
  onApprove: () => void;
  onReject: () => void;
  onEdit: () => void;
  children: ReactNode;
}) {
  const s = STATUS[status];
  return (
    <div className="flex flex-col gap-3 sm:flex-row">
      <div className="min-w-0 flex-1">{children}</div>
      <div className="flex shrink-0 items-start gap-1 sm:flex-col sm:items-end">
        <span className={`rounded-full border px-2.5 py-0.5 text-xs ${s.className}`}>{s.label}</span>
        <div className="flex items-center">
          {busy && <LoaderCircle className="mx-2 h-4 w-4 animate-spin text-muted" />}
          {status !== "approved" && (
            <IconButton label="Батлах" onClick={onApprove} disabled={busy} className="hover:bg-blue-500/10 hover:text-blue-700">
              <Check className="h-4 w-4" />
            </IconButton>
          )}
          <IconButton label="Засаад батлах" onClick={onEdit} disabled={busy} className="hover:bg-surface-2 hover:text-foreground">
            <Pencil className="h-4 w-4" />
          </IconButton>
          {status !== "rejected" && (
            <IconButton label="Татгалзах" onClick={onReject} disabled={busy} className="hover:bg-red-500/10 hover:text-red-700">
              <X className="h-4 w-4" />
            </IconButton>
          )}
        </div>
      </div>
    </div>
  );
}

function IconButton({
  label,
  className,
  children,
  ...props
}: { label: string; className: string; children: ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type="button" aria-label={label} title={label} className={`rounded-lg p-2 text-muted disabled:opacity-50 ${className}`} {...props}>
      {children}
    </button>
  );
}

function PageLink({ courseId, materialId, page }: { courseId: number; materialId: number; page: number | null }) {
  if (!page) return null;
  return (
    <Link
      href={`/teacher/courses/${courseId}/materials/${materialId}?page=${page}`}
      className="mt-2 inline-block text-xs text-primary-soft-foreground hover:underline"
    >
      {page}-р хуудсыг шалгах →
    </Link>
  );
}

function FormButtons({ busy, onCancel }: { busy: boolean; onCancel: () => void }) {
  return (
    <div className="flex gap-2">
      <button
        type="submit"
        disabled={busy}
        className="inline-flex items-center gap-2 rounded-xl bg-brand-gradient px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
      >
        {busy && <LoaderCircle className="h-4 w-4 animate-spin" />}
        Хадгалаад батлах
      </button>
      <button type="button" onClick={onCancel} className="rounded-xl border border-border px-4 py-2 text-sm hover:bg-surface-2">
        Болих
      </button>
    </div>
  );
}

function SummaryForm({
  item,
  busy,
  onSave,
  onCancel,
}: {
  item: DraftSummary;
  busy: boolean;
  onSave: (content: string) => void;
  onCancel: () => void;
}) {
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    onSave(String(new FormData(e.currentTarget).get("content") ?? "").trim());
  }
  return (
    <form onSubmit={submit} className="space-y-3">
      <textarea name="content" defaultValue={item.content} rows={10} required className={inputClass} />
      <FormButtons busy={busy} onCancel={onCancel} />
    </form>
  );
}

function TermForm({
  item,
  busy,
  onSave,
  onCancel,
}: {
  item: DraftTerm;
  busy: boolean;
  onSave: (body: object) => void;
  onCancel: () => void;
}) {
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const page = String(data.get("page") ?? "").trim();
    onSave({
      term: String(data.get("term") ?? "").trim(),
      definition: String(data.get("definition") ?? "").trim(),
      ...(page ? { page: Number(page) } : { clear_page: true }),
    });
  }
  return (
    <form onSubmit={submit} className="space-y-3">
      <input name="term" defaultValue={item.term} required maxLength={200} className={inputClass} aria-label="Нэр томьёо" />
      <textarea name="definition" defaultValue={item.definition} rows={3} required className={inputClass} aria-label="Тодорхойлолт" />
      <input name="page" type="number" min={1} defaultValue={item.page ?? ""} placeholder="Хуудас" className={`${inputClass} max-w-32`} aria-label="Хуудас" />
      <FormButtons busy={busy} onCancel={onCancel} />
    </form>
  );
}

function QuizForm({
  item,
  busy,
  onSave,
  onCancel,
}: {
  item: DraftQuiz;
  busy: boolean;
  onSave: (body: object) => void;
  onCancel: () => void;
}) {
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const page = String(data.get("page") ?? "").trim();
    onSave({
      question: String(data.get("question") ?? "").trim(),
      options: [0, 1, 2, 3].map((i) => String(data.get(`option${i}`) ?? "").trim()),
      correct_index: Number(data.get("correct")),
      explanation: String(data.get("explanation") ?? "").trim(),
      ...(page ? { page: Number(page) } : { clear_page: true }),
    });
  }
  return (
    <form onSubmit={submit} className="space-y-3">
      <textarea name="question" defaultValue={item.question} rows={2} required className={inputClass} aria-label="Асуулт" />
      <fieldset className="space-y-2">
        <legend className="mb-1 text-xs text-muted">Сонголтууд (зөв хариултыг тэмдэглэнэ үү)</legend>
        {item.options.map((o, i) => (
          <label key={i} className="flex items-center gap-2">
            <input type="radio" name="correct" value={i} defaultChecked={i === item.correct_index} className="accent-blue-600" />
            <span className="w-5 font-mono text-sm text-muted">{LETTERS[i]}.</span>
            <input name={`option${i}`} defaultValue={o} required className={inputClass} />
          </label>
        ))}
      </fieldset>
      <textarea name="explanation" defaultValue={item.explanation ?? ""} rows={2} placeholder="Тайлбар" className={inputClass} aria-label="Тайлбар" />
      <input name="page" type="number" min={1} defaultValue={item.page ?? ""} placeholder="Хуудас" className={`${inputClass} max-w-32`} aria-label="Хуудас" />
      <FormButtons busy={busy} onCancel={onCancel} />
    </form>
  );
}
