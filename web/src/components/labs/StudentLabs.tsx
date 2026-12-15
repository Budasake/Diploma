"use client";

import { useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  FileText,
  FileUp,
  FlaskConical,
  LoaderCircle,
  MessageSquareText,
  X,
} from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, messageForCode } from "@/lib/api-errors";
import { formatDateTime, formatSize, formatTimeLeft } from "@/lib/format";
import {
  HANDIN_EXTENSIONS,
  MAX_HANDIN_FILES,
  WORK,
  submissionFileUrl,
  type Lab,
  type MySubmission,
  type WorkKind,
} from "@/lib/types";

const MAX_MB = 50;

/**
 * Student's «Лаборатори» / «Бие даалт» tab: each open piece of work with its task
 * file and deadline (if any), the hand-in form, and — once the teacher returns it —
 * the grade and feedback.
 */
export default function StudentLabs({
  courseId,
  kind = "lab",
  labs: initial,
}: {
  courseId: number;
  kind?: WorkKind;
  labs: Lab[];
}) {
  const [labs, setLabs] = useState(initial);
  const Icon = kind === "lab" ? FlaskConical : ClipboardList;

  if (labs.length === 0) {
    return (
      <div className="glass flex flex-col items-center rounded-2xl px-6 py-10 text-center">
        <Icon className="h-8 w-8 text-muted" aria-hidden="true" />
        <p className="mt-3 font-medium">
          Одоогоор {WORK[kind].one.toLowerCase()} алга
        </p>
        <p className="mt-1 text-sm text-muted">Багш нээмэгц энд гарч ирнэ.</p>
      </div>
    );
  }

  const todo = labs.filter((l) => l.my_submission?.status !== "returned");
  const done = labs.filter((l) => l.my_submission?.status === "returned");

  function updated(labId: number, sub: MySubmission) {
    setLabs((ls) =>
      ls.map((l) => (l.id === labId ? { ...l, my_submission: sub } : l)),
    );
  }

  return (
    <div className="space-y-6">
      {todo.length > 0 && (
        <section
          className="grid items-start gap-4 sm:grid-cols-2 lg:grid-cols-3"
          aria-label="Хийх ажил"
        >
          {todo.map((lab) => (
            <LabCard
              key={lab.id}
              courseId={courseId}
              lab={lab}
              onSubmitted={(s) => updated(lab.id, s)}
            />
          ))}
        </section>
      )}
      {done.length > 0 && (
        <section
          className="grid items-start gap-4 sm:grid-cols-2 lg:grid-cols-3"
          aria-label="Дүгнэгдсэн"
        >
          <h2 className="text-lg font-bold sm:col-span-2 lg:col-span-3">
            Дүгнэгдсэн
          </h2>
          {done.map((lab) => (
            <LabCard
              key={lab.id}
              courseId={courseId}
              lab={lab}
              onSubmitted={(s) => updated(lab.id, s)}
            />
          ))}
        </section>
      )}
    </div>
  );
}

function LabCard({
  courseId,
  lab,
  onSubmitted,
}: {
  courseId: number;
  lab: Lab;
  onSubmitted: (s: MySubmission) => void;
}) {
  const mine = lab.my_submission;
  const returned = mine?.status === "returned";
  const closed = lab.is_past_due && !lab.allow_late;
  const [open, setOpen] = useState(!mine && !closed);

  return (
    <article className="glass min-w-0 rounded-2xl p-5">
      <div className="flex flex-wrap items-start gap-3">
        <span
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
            lab.kind === "lab"
              ? "bg-teal-500/10 text-teal-800"
              : "bg-orange-500/10 text-orange-800"
          }`}
        >
          {lab.kind === "lab" ? (
            <FlaskConical className="h-5 w-5" aria-hidden="true" />
          ) : (
            <ClipboardList className="h-5 w-5" aria-hidden="true" />
          )}
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="font-semibold">{lab.title}</h3>
          <p className="mt-0.5 text-sm text-muted">
            {lab.week ? `${lab.week}-р 7 хоног · ` : ""}
            {lab.max_score} оноо ·{" "}
            {lab.due_at
              ? `Хугацаа: ${formatDateTime(lab.due_at)}`
              : "Хугацаагүй"}
          </p>
        </div>
        {returned ? (
          <span className="rounded-xl bg-emerald-500/10 px-3 py-1.5 text-sm font-bold text-emerald-800">
            {mine.score}/{lab.max_score}
          </span>
        ) : mine ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2.5 py-1 text-xs font-medium text-primary-soft-foreground">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> Илгээсэн
            · багш шалгаж байна
          </span>
        ) : lab.due_at ? (
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium ${
              lab.is_past_due
                ? "bg-red-500/10 text-red-700"
                : "bg-amber-500/10 text-amber-800"
            }`}
          >
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            {formatTimeLeft(lab.due_at)}
          </span>
        ) : null}
      </div>

      {(lab.instructions || lab.material_id) && (
        <div className="mt-3 space-y-2 text-sm">
          {lab.instructions && (
            <p className="whitespace-pre-line">{lab.instructions}</p>
          )}
          {lab.material_id && lab.material_filename && (
            <Link
              href={`/student/courses/${courseId}/materials/${lab.material_id}`}
              className="inline-flex max-w-full items-center gap-1.5 rounded-lg border border-border px-2.5 py-1.5 text-sm hover:bg-surface-2"
            >
              <FileText
                className="h-4 w-4 shrink-0 text-primary-soft-foreground"
                aria-hidden="true"
              />
              <span className="truncate">
                Даалгавар: {lab.material_filename}
              </span>
            </Link>
          )}
        </div>
      )}

      {mine && (
        <div className="mt-4 rounded-xl bg-surface-2/60 px-4 py-3 text-sm">
          <p>
            Илгээсэн:{" "}
            {mine.files.map((f, i) => (
              <span key={f.id}>
                {i > 0 && ", "}
                <a
                  href={submissionFileUrl(courseId, lab.id, mine.id, f.id)}
                  target="_blank"
                  rel="noopener"
                  className="font-medium underline"
                >
                  {f.filename}
                </a>{" "}
                <span className="text-muted">({formatSize(f.size_bytes)})</span>
              </span>
            ))}{" "}
            <span className="text-muted">
              · {formatDateTime(mine.submitted_at)}
              {mine.attempt > 1 && ` · ${mine.attempt}-р удаа`}
            </span>
            {mine.is_late && (
              <span className="font-medium text-red-700"> · хоцорсон</span>
            )}
          </p>
          {mine.note && <p className="mt-1 text-muted">Тайлбар: {mine.note}</p>}
        </div>
      )}

      {returned && (
        <div className="mt-3 rounded-xl border border-emerald-600/30 px-4 py-3 text-sm">
          <p className="flex items-center gap-1.5 font-semibold text-emerald-800">
            <MessageSquareText className="h-4 w-4" aria-hidden="true" /> Багшийн
            үнэлгээ: {mine.score}/{lab.max_score}
          </p>
          {mine.feedback && (
            <p className="mt-2 whitespace-pre-line">{mine.feedback}</p>
          )}
        </div>
      )}

      {!returned &&
        (closed && !mine ? (
          <p className="mt-4 text-sm text-red-700">Илгээх хугацаа дууссан.</p>
        ) : closed ? null : open ? (
          <SubmitForm
            courseId={courseId}
            lab={lab}
            again={!!mine}
            onDone={(s) => {
              onSubmitted(s);
              setOpen(false);
            }}
            onCancel={mine ? () => setOpen(false) : undefined}
          />
        ) : (
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="mt-4 inline-flex h-10 cursor-pointer items-center gap-2 rounded-xl border border-border px-4 text-sm font-medium hover:bg-surface-2"
          >
            <FileUp className="h-4 w-4" aria-hidden="true" /> Дахин илгээх
          </button>
        ))}
    </article>
  );
}

function SubmitForm({
  courseId,
  lab,
  again,
  onDone,
  onCancel,
}: {
  courseId: number;
  lab: Lab;
  again: boolean;
  onDone: (s: MySubmission) => void;
  onCancel?: () => void;
}) {
  const [files, setFiles] = useState<File[]>([]);
  const [note, setNote] = useState("");
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (files.length === 0) return;
    if (files.length > MAX_HANDIN_FILES)
      return setError(messageForCode("too_many_files"));
    for (const file of files) {
      const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
      if (!HANDIN_EXTENSIONS.includes(ext))
        return setError(messageForCode("unsupported_hand_in_type"));
      if (file.size > MAX_MB * 1024 * 1024)
        return setError(messageForCode("file_too_large"));
    }
    setError(null);
    setProgress(0);
    // XMLHttpRequest (not fetch) to show upload progress.
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/courses/${courseId}/labs/${lab.id}/submission`);
    xhr.responseType = "json";
    xhr.upload.onprogress = (ev) =>
      ev.lengthComputable &&
      setProgress(Math.round((ev.loaded / ev.total) * 100));
    xhr.onload = () => {
      setProgress(null);
      if (xhr.status === 202) onDone(xhr.response as MySubmission);
      else
        setError(
          messageForCode(
            xhr.response?.detail === "unsupported_file_type"
              ? "unsupported_hand_in_type"
              : xhr.response?.detail,
          ),
        );
    };
    xhr.onerror = () => {
      setProgress(null);
      setError(NETWORK_ERROR);
    };
    const form = new FormData();
    for (const file of files) form.append("files", file);
    if (note.trim()) form.append("note", note.trim());
    xhr.send(form);
  }

  return (
    <form
      onSubmit={submit}
      className="mt-4 space-y-3 border-t border-border pt-4"
    >
      {error && <FormAlert message={error} />}
      {lab.is_past_due && (
        <p className="text-sm text-amber-800">
          Хугацаа хэтэрсэн — илгээвэл «хоцорсон» гэж тэмдэглэгдэнэ.
        </p>
      )}
      <div className="space-y-2">
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={files.length >= MAX_HANDIN_FILES}
          className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl border border-dashed border-border px-4 text-sm font-medium hover:border-primary hover:bg-primary-soft/50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <FileUp className="h-4 w-4" aria-hidden="true" />{" "}
          {files.length === 0 ? "Файл сонгох" : "Файл нэмэх"}
        </button>
        <p className="text-xs text-muted">
          {MAX_HANDIN_FILES} хүртэл файл: тайлан (PDF, DOCX) болон кодын файл
          (.py, .cpp, .java, .js …).
        </p>
        {files.length > 0 && (
          <ul className="space-y-1">
            {files.map((f, i) => (
              <li
                key={`${f.name}-${i}`}
                className="flex items-center gap-2 rounded-lg bg-surface-2/60 px-3 py-1.5 text-sm"
              >
                <span className="min-w-0 flex-1 truncate">
                  {f.name}{" "}
                  <span className="text-muted">· {formatSize(f.size)}</span>
                </span>
                <button
                  type="button"
                  onClick={() =>
                    setFiles((all) => all.filter((_, j) => j !== i))
                  }
                  aria-label={`${f.name} хасах`}
                  className="cursor-pointer rounded-md p-1 text-muted hover:bg-surface hover:text-foreground"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
        <input
          ref={inputRef}
          type="file"
          multiple
          className="hidden"
          accept={HANDIN_EXTENSIONS.map((e) => `.${e}`).join(",")}
          onChange={(e) => {
            const picked = Array.from(e.target.files ?? []);
            e.target.value = ""; // the same file can be picked again after removing it
            setError(null);
            setFiles((all) => {
              const next = [...all, ...picked];
              if (next.length > MAX_HANDIN_FILES)
                setError(messageForCode("too_many_files"));
              return next.slice(0, MAX_HANDIN_FILES);
            });
          }}
        />
      </div>
      <label className="block text-sm">
        <span className="mb-1 block font-medium">Тайлбар (заавал биш)</span>
        <textarea
          rows={2}
          maxLength={2000}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Багшид хэлэх зүйл: юуг хийж амжсан, юу дутуу гэх мэт"
          className="w-full rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary"
        />
      </label>
      {progress !== null && (
        <div
          className="h-1.5 overflow-hidden rounded-full bg-surface-2"
          role="progressbar"
          aria-valuenow={progress}
        >
          <div
            className="h-full bg-brand-gradient transition-[width]"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={files.length === 0 || progress !== null}
          className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
        >
          {progress !== null && (
            <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
          )}
          {again ? "Дахин илгээх" : "Илгээх"}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="h-11 cursor-pointer rounded-xl px-4 text-sm text-muted hover:bg-surface-2 hover:text-foreground"
          >
            Болих
          </button>
        )}
      </div>
      {again && (
        <p className="text-xs text-muted">
          Шинэ илгээлт өмнөх бүх файлыг орлоно.
        </p>
      )}
    </form>
  );
}
