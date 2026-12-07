"use client";

import { useState } from "react";
import { LoaderCircle, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { eventKindLabel, type CalendarCourse, type EventKind } from "@/lib/types";

/** What the form edits. Date and times are in the browser's time zone. */
export type EventDraft = {
  eventId?: number; // set = editing an existing event
  courseId: number;
  title: string;
  kind: EventKind;
  date: string; // YYYY-MM-DD
  start: string; // HH:MM
  end: string; // HH:MM or ""
  description: string;
};

const KINDS: EventKind[] = ["lesson", "lab", "exam", "deadline", "other"];

const inputClass =
  "h-11 w-full rounded-xl border border-border bg-surface px-3 outline-none transition-colors focus:border-primary";

/** Teacher's form to add or change a calendar event (class, lab, exam, deadline). */
export default function EventForm({
  draft,
  courses,
  onCancel,
  onSaved,
}: {
  draft: EventDraft;
  courses: CalendarCourse[];
  onCancel: () => void;
  onSaved: () => void;
}) {
  const [form, setForm] = useState(draft);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [endError, setEndError] = useState<string | null>(null);
  const editing = draft.eventId !== undefined;

  function set<K extends keyof EventDraft>(key: K, value: EventDraft[K]) {
    setForm((f) => ({ ...f, [key]: value }));
    if (key === "start" || key === "end") setEndError(null);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const startsAt = new Date(`${form.date}T${form.start}`);
    const endsAt = form.end ? new Date(`${form.date}T${form.end}`) : null;
    if (endsAt && endsAt < startsAt) {
      setEndError("Дуусах цаг эхлэх цагаас хойш байх ёстой.");
      return;
    }
    setSaving(true);
    setError(null);
    const body = {
      title: form.title,
      kind: form.kind,
      starts_at: startsAt.toISOString(),
      ends_at: endsAt ? endsAt.toISOString() : null,
      description: form.description.trim() || null,
    };
    try {
      const res = await fetch(
        editing ? `/api/courses/${form.courseId}/events/${draft.eventId}` : `/api/courses/${form.courseId}/events`,
        {
          method: editing ? "PATCH" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
      );
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return;
      }
      onSaved();
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={submit} aria-labelledby="event-form-title" className="glass space-y-4 rounded-2xl p-5 sm:p-6">
      <div className="flex items-center justify-between gap-2">
        <h2 id="event-form-title" className="text-lg font-extrabold">
          {editing ? "Үйл явдал засах" : "Шинэ үйл явдал"}
        </h2>
        <button
          type="button"
          onClick={onCancel}
          aria-label="Хаах"
          className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      {error && <FormAlert message={error} />}

      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm sm:col-span-2">
          <span className="mb-1.5 block font-medium">Гарчиг</span>
          <input
            required
            maxLength={200}
            value={form.title}
            onChange={(e) => set("title", e.target.value)}
            placeholder="Лаб 2 тайлан хүлээлгэх"
            className={inputClass}
          />
        </label>

        {courses.length > 1 && !editing && (
          <label className="block text-sm">
            <span className="mb-1.5 block font-medium">Хичээл</span>
            <select
              value={form.courseId}
              onChange={(e) => set("courseId", Number(e.target.value))}
              className={`${inputClass} cursor-pointer`}
            >
              {courses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>
          </label>
        )}

        <label className="block text-sm">
          <span className="mb-1.5 block font-medium">Төрөл</span>
          <select
            value={form.kind}
            onChange={(e) => set("kind", e.target.value as EventKind)}
            className={`${inputClass} cursor-pointer`}
          >
            {KINDS.map((k) => (
              <option key={k} value={k}>
                {eventKindLabel[k]}
              </option>
            ))}
          </select>
        </label>

        <label className="block text-sm">
          <span className="mb-1.5 block font-medium">Өдөр</span>
          <input
            type="date"
            required
            value={form.date}
            onChange={(e) => set("date", e.target.value)}
            className={inputClass}
          />
        </label>

        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm">
            <span className="mb-1.5 block font-medium">Эхлэх</span>
            <input
              type="time"
              required
              value={form.start}
              onChange={(e) => set("start", e.target.value)}
              className={inputClass}
            />
          </label>
          <label className="block text-sm">
            <span className="mb-1.5 block font-medium">
              Дуусах <span className="font-normal text-muted">(заавал биш)</span>
            </span>
            <input
              type="time"
              value={form.end}
              onChange={(e) => set("end", e.target.value)}
              aria-invalid={endError ? true : undefined}
              aria-describedby={endError ? "event-end-error" : undefined}
              className={`${inputClass} ${endError ? "border-red-600" : ""}`}
            />
          </label>
          {endError && (
            <p id="event-end-error" className="col-span-2 text-sm text-red-700">
              {endError}
            </p>
          )}
        </div>

        <label className="block text-sm sm:col-span-2">
          <span className="mb-1.5 block font-medium">
            Тайлбар <span className="font-normal text-muted">(заавал биш)</span>
          </span>
          <textarea
            rows={3}
            maxLength={2000}
            value={form.description}
            onChange={(e) => set("description", e.target.value)}
            placeholder="Байр 3-207. 1–4-р лекцээс асуулт гарна."
            className="w-full rounded-xl border border-border bg-surface px-3 py-2 outline-none transition-colors focus:border-primary"
          />
        </label>
      </div>

      <div className="flex flex-wrap justify-end gap-2">
        <button
          type="button"
          onClick={onCancel}
          className="h-11 cursor-pointer rounded-xl px-4 text-sm font-semibold text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
        >
          Болих
        </button>
        <button
          type="submit"
          disabled={saving}
          className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
        >
          {saving && <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />}
          {editing ? "Хадгалах" : "Нэмэх"}
        </button>
      </div>
    </form>
  );
}
