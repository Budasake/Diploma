"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  CalendarClock,
  CalendarPlus,
  ChevronRight,
  ClipboardList,
  Eye,
  EyeOff,
  FileUp,
  FlaskConical,
  LoaderCircle,
  Settings2,
  Trash2,
} from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import LabForm, { suggestedDue } from "@/components/labs/LabForm";
import {
  NETWORK_ERROR,
  errorMessageFrom,
  messageForCode,
} from "@/lib/api-errors";
import { formatDateTime, formatTimeLeft, toLocalInput } from "@/lib/format";
import {
  SEMESTER_WEEKS,
  WORK,
  type Course,
  type Lab,
  type WorkKind,
} from "@/lib/types";

const WEEKS = Array.from({ length: SEMESTER_WEEKS }, (_, i) => i + 1);

/**
 * Teacher's «Лаборатори» / «Бие даалт» tab. Uploading a task file is all it takes:
 * the work appears here with the file's name and week and opens with the file.
 * Deadline, points and grading notes are optional settings.
 */
export default function TeacherLabList({
  course,
  kind,
  labs: initialLabs,
}: {
  course: Course;
  kind: WorkKind;
  labs: Lab[];
}) {
  const router = useRouter();
  const [labs, setLabs] = useState(initialLabs);
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [week, setWeek] = useState<number | "">(course.current_week ?? "");
  // Deadline for the next upload ("" = none). Suggested from the week's dates when known.
  const [due, setDue] = useState(() => weekDue(course, course.current_week));
  const [dueFor, setDueFor] = useState<number | null>(null);
  const [uploading, setUploading] = useState<string | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const work = WORK[kind];
  const base = `/teacher/courses/${course.id}/${work.path}`;

  async function reload() {
    const res = await fetch(`/api/courses/${course.id}/labs?kind=${kind}`, {
      cache: "no-store",
    });
    if (res.ok) setLabs((await res.json()) as Lab[]);
  }

  /** Upload task files as materials of this kind — the work items follow by themselves. */
  async function upload(files: FileList | null) {
    if (!files?.length) return;
    setError(null);
    try {
      for (const file of Array.from(files)) {
        setUploading(file.name);
        const form = new FormData();
        form.append("file", file);
        form.append("kind", kind);
        if (week !== "") form.append("week", String(week));
        if (due) form.append("due_at", new Date(due).toISOString());
        const res = await fetch(`/api/courses/${course.id}/materials`, {
          method: "POST",
          body: form,
        });
        if (res.status !== 202) {
          const body = await res.json().catch(() => null);
          setError(`${file.name}: ${messageForCode(body?.detail)}`);
        }
      }
      await reload();
      router.refresh();
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setUploading(null);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  /** Open or hide the task file (and with it the work). */
  async function setOpen(lab: Lab, open: boolean) {
    if (!lab.material_id) return;
    setBusy(lab.id);
    setError(null);
    try {
      const res = await fetch(`/api/courses/${course.id}/materials/publish`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          material_ids: [lab.material_id],
          published_at: open ? new Date().toISOString() : null,
        }),
      });
      if (!res.ok) setError(await errorMessageFrom(res));
      else await reload();
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(null);
    }
  }

  async function remove(lab: Lab) {
    const n = lab.counts?.submitted ?? 0;
    const viaFile = lab.material_id !== null;
    if (
      !confirm(
        viaFile
          ? `«${lab.title}» файлыг устгах уу?${n ? ` Оюутнуудын илгээсэн ${n} ажил, дүн хадгалагдана.` : ""}`
          : `«${lab.title}»-ыг устгах уу?${n ? ` Оюутнуудын илгээсэн ${n} ажил хамт устна.` : ""}`,
      )
    )
      return;
    setBusy(lab.id);
    setError(null);
    try {
      // Deleting the task file removes the work too (or keeps it if students handed in).
      const res = await fetch(
        viaFile
          ? `/api/courses/${course.id}/materials/${lab.material_id}`
          : `/api/courses/${course.id}/labs/${lab.id}`,
        { method: "DELETE" },
      );
      if (!res.ok) setError(await errorMessageFrom(res));
      await reload();
      router.refresh();
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(null);
    }
  }

  const groups = [
    ...WEEKS.map((w) => ({
      key: `w${w}`,
      title: `${w}-р 7 хоног`,
      current: course.current_week === w,
      items: labs.filter((l) => l.week === w),
    })),
    {
      key: "none",
      title: "7 хоног оноогоогүй",
      current: false,
      items: labs.filter((l) => l.week == null),
    },
  ].filter((g) => g.items.length);
  const Icon = kind === "lab" ? FlaskConical : ClipboardList;

  return (
    <div className="space-y-4">
      {/* Upload bar */}
      <div className="glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-3 sm:px-5">
        <span className="min-w-0 flex-1 basis-48 text-sm text-muted">
          Файлаа оруулахад энд шууд нэмэгдэнэ. Хугацааг дараа нь ч тавьж болно.
        </span>
        <select
          value={week}
          onChange={(e) => {
            const w = e.target.value ? Number(e.target.value) : "";
            setWeek(w);
            setDue(weekDue(course, w || null));
          }}
          aria-label="Аль 7 хоногийнх"
          className="h-9 rounded-lg border border-border bg-surface px-2.5 text-sm outline-none focus:border-primary"
        >
          <option value="">7 хоног —</option>
          {WEEKS.map((w) => (
            <option key={w} value={w}>
              {w}-р 7 хоног{course.current_week === w ? " (одоо)" : ""}
            </option>
          ))}
        </select>
        <label className="flex items-center gap-2 text-sm">
          <CalendarClock className="h-4 w-4 text-muted" aria-hidden="true" />
          <span className="text-muted">Эцсийн хугацаа</span>
          <input
            type="datetime-local"
            value={due}
            onChange={(e) => setDue(e.target.value)}
            className="h-9 rounded-lg border border-border bg-surface px-2 text-sm outline-none focus:border-primary"
          />
        </label>
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={uploading !== null}
          className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg bg-primary px-4 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
        >
          {uploading ? (
            <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <FileUp className="h-4 w-4" aria-hidden="true" />
          )}
          {uploading ? "Оруулж байна…" : "Файл оруулах"}
        </button>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(e) => upload(e.target.files)}
          className="hidden"
        />
      </div>

      {error && <FormAlert message={error} />}

      {labs.length === 0 ? (
        <div className="glass flex flex-col items-center rounded-2xl px-6 py-12 text-center">
          <Icon className="h-8 w-8 text-muted" aria-hidden="true" />
          <p className="mt-3 font-medium">{work.label} одоогоор алга</p>
          <p className="mt-1 text-sm text-muted">
            Дээрх «Файл оруулах» эсвэл «Материал» хэсэгт «{work.label}» төрлөөр
            файл оруулна уу.
          </p>
        </div>
      ) : (
        <div className="glass overflow-hidden rounded-2xl">
          {groups.map((g) => (
            <section key={g.key} aria-label={g.title}>
              <h2
                className={`flex items-center gap-2 border-b border-border px-4 py-2.5 text-sm font-semibold sm:px-5 ${
                  g.current ? "bg-primary-soft/60" : "bg-surface-2/50"
                }`}
              >
                {g.title}
                {g.current && (
                  <span className="rounded-full bg-primary px-2 py-0.5 text-[11px] font-semibold text-white">
                    Одоо
                  </span>
                )}
              </h2>
              <ul className="divide-y divide-border border-b border-border">
                {g.items.map((lab) => (
                  <li key={lab.id}>
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-5">
                      <span
                        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
                          kind === "lab"
                            ? "bg-teal-500/10 text-teal-800"
                            : "bg-orange-500/10 text-orange-800"
                        }`}
                      >
                        <Icon className="h-4 w-4" aria-hidden="true" />
                      </span>
                      <div className="min-w-0 flex-1 basis-56">
                        <Link
                          href={`${base}/${lab.id}`}
                          className="block truncate text-sm font-medium hover:underline"
                        >
                          {lab.title}
                        </Link>
                        <p className="flex flex-wrap items-center gap-x-2 text-xs text-muted">
                          <span>{lab.max_score} оноо</span>
                          <span aria-hidden="true">·</span>
                          <button
                            type="button"
                            onClick={() =>
                              setDueFor(dueFor === lab.id ? null : lab.id)
                            }
                            aria-expanded={dueFor === lab.id}
                            title="Эцсийн хугацаа тавих"
                            className={`inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 font-medium ${
                              !lab.due_at
                                ? "bg-amber-500/10 text-amber-800 hover:bg-amber-500/20"
                                : lab.is_past_due
                                  ? "text-red-700 hover:bg-red-500/10"
                                  : "text-foreground hover:bg-surface-2"
                            }`}
                          >
                            {lab.due_at ? (
                              <>
                                <CalendarClock
                                  className="h-3.5 w-3.5"
                                  aria-hidden="true"
                                />
                                {formatDateTime(lab.due_at)} хүртэл (
                                {formatTimeLeft(lab.due_at)})
                              </>
                            ) : (
                              <>
                                <CalendarPlus
                                  className="h-3.5 w-3.5"
                                  aria-hidden="true"
                                />
                                Хугацаа тавих
                              </>
                            )}
                          </button>
                        </p>
                      </div>
                      <OpenState lab={lab} />
                      {lab.counts && (
                        <dl className="flex gap-4 text-center text-sm">
                          <div>
                            <dt className="text-xs text-muted">Илгээсэн</dt>
                            <dd className="font-semibold">
                              {lab.counts.submitted}/{lab.counts.students}
                            </dd>
                          </div>
                          <div>
                            <dt className="text-xs text-muted">Шалгах</dt>
                            <dd
                              className={`font-semibold ${lab.counts.ai_reviewed ? "text-primary" : ""}`}
                            >
                              {lab.counts.ai_reviewed}
                            </dd>
                          </div>
                        </dl>
                      )}
                      <div className="flex items-center">
                        {lab.material_id !== null &&
                          (lab.is_open ? (
                            <button
                              type="button"
                              onClick={() => setOpen(lab, false)}
                              disabled={busy === lab.id}
                              aria-label={`${lab.title} нуух`}
                              title="Оюутнаас нуух"
                              className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-muted hover:bg-surface-2 hover:text-foreground disabled:opacity-50"
                            >
                              <EyeOff className="h-4 w-4" />
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={() => setOpen(lab, true)}
                              disabled={busy === lab.id}
                              className="inline-flex h-9 cursor-pointer items-center gap-1 rounded-lg px-2.5 text-sm font-semibold text-primary-soft-foreground hover:bg-primary-soft disabled:opacity-50"
                            >
                              <Eye className="h-4 w-4" aria-hidden="true" />{" "}
                              Нийтлэх
                            </button>
                          ))}
                        <button
                          type="button"
                          onClick={() =>
                            setEditing(editing === lab.id ? null : lab.id)
                          }
                          aria-label={`${lab.title}: хугацаа, оноо`}
                          aria-expanded={editing === lab.id}
                          title="Хугацаа, оноо"
                          className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-muted hover:bg-surface-2 hover:text-foreground"
                        >
                          <Settings2 className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => remove(lab)}
                          disabled={busy === lab.id}
                          aria-label={`${lab.title} устгах`}
                          title="Устгах"
                          className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-muted hover:bg-red-500/10 hover:text-red-700 disabled:opacity-50"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                        <Link
                          href={`${base}/${lab.id}`}
                          className="ml-1 inline-flex h-9 items-center gap-1 rounded-lg border border-border px-3 text-sm font-medium hover:bg-surface-2"
                        >
                          Шалгах{" "}
                          <ChevronRight
                            className="h-4 w-4"
                            aria-hidden="true"
                          />
                        </Link>
                      </div>
                    </div>
                    {dueFor === lab.id && (
                      <DeadlineEditor
                        course={course}
                        lab={lab}
                        onSaved={(saved) => {
                          setLabs((ls) =>
                            ls.map((l) => (l.id === saved.id ? saved : l)),
                          );
                          setDueFor(null);
                        }}
                        onCancel={() => setDueFor(null)}
                      />
                    )}
                    {editing === lab.id && (
                      <LabForm
                        course={course}
                        lab={lab}
                        onSaved={(saved) => {
                          setLabs((ls) =>
                            ls.map((l) => (l.id === saved.id ? saved : l)),
                          );
                          setEditing(null);
                        }}
                        onCancel={() => setEditing(null)}
                      />
                    )}
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}

/** Suggested upload deadline: end of the chosen week, only when the semester dates are known. */
function weekDue(course: Course, week: number | null): string {
  return course.starts_on && week ? suggestedDue(course, week) : "";
}

/** Small inline form under a row: set, change or remove the deadline. */
function DeadlineEditor({
  course,
  lab,
  onSaved,
  onCancel,
}: {
  course: Course;
  lab: Lab;
  onSaved: (lab: Lab) => void;
  onCancel: () => void;
}) {
  const [value, setValue] = useState(() =>
    lab.due_at
      ? toLocalInput(new Date(lab.due_at))
      : suggestedDue(course, lab.week),
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(dueAt: string | null) {
    setSaving(true);
    setError(null);
    try {
      const res = await fetch(`/api/courses/${course.id}/labs/${lab.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ due_at: dueAt }),
      });
      if (!res.ok) setError(await errorMessageFrom(res));
      else onSaved((await res.json()) as Lab);
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (value) save(new Date(value).toISOString());
      }}
      className="flex flex-wrap items-center gap-2 border-t border-border bg-surface-2/40 px-4 py-3 sm:px-5"
    >
      <label className="flex items-center gap-2 text-sm">
        <span className="font-medium">Эцсийн хугацаа</span>
        <input
          type="datetime-local"
          required
          value={value}
          onChange={(e) => setValue(e.target.value)}
          className="h-9 rounded-lg border border-border bg-surface px-2 text-sm outline-none focus:border-primary"
        />
      </label>
      <button
        type="submit"
        disabled={saving || !value}
        className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg bg-primary px-3.5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
      >
        {saving && (
          <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
        )}
        Хадгалах
      </button>
      {lab.due_at && (
        <button
          type="button"
          onClick={() => save(null)}
          disabled={saving}
          className="inline-flex h-9 cursor-pointer items-center rounded-lg px-3 text-sm font-medium text-red-700 hover:bg-red-500/10 disabled:opacity-50"
        >
          Хугацааг хасах
        </button>
      )}
      <button
        type="button"
        onClick={onCancel}
        className="inline-flex h-9 cursor-pointer items-center rounded-lg px-3 text-sm font-medium text-muted hover:bg-surface-2 hover:text-foreground"
      >
        Болих
      </button>
      <p className="basis-full text-xs text-muted">
        Оюутанд хугацаа нь харагдаж, хуанлид гарна. Хоцорч илгээхийг зөвшөөрөх
        эсэхийг тохиргооноос сонгоно.
      </p>
      {error && (
        <div className="basis-full">
          <FormAlert message={error} />
        </div>
      )}
    </form>
  );
}

/** Whether students see the work yet. */
function OpenState({ lab }: { lab: Lab }) {
  if (lab.is_open)
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-primary-soft-foreground">
        <Eye className="h-3.5 w-3.5" aria-hidden="true" /> Нээлттэй
      </span>
    );
  if (lab.opens_at)
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-800">
        <CalendarClock className="h-3.5 w-3.5" aria-hidden="true" />
        {formatDateTime(lab.opens_at)}
      </span>
    );
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600">
      <EyeOff className="h-3.5 w-3.5" aria-hidden="true" /> Нууц
    </span>
  );
}
