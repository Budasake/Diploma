"use client";

import { useState, type FormEvent } from "react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { toLocalInput, weekStartDate } from "@/lib/format";
import { WORK, type Course, type Lab } from "@/lib/types";

const input =
  "h-10 w-full rounded-lg border border-border bg-surface px-3 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/20";

/** Suggested deadline: the end of the work's week (or a week from now), 23:59. */
export function suggestedDue(course: Course, week: number | null): string {
  const inWeek = Boolean(course.starts_on && week);
  const d = inWeek ? weekStartDate(course.starts_on!, week!) : new Date();
  d.setDate(d.getDate() + (inWeek ? 6 : 7)); // the week's last day (Sunday)
  d.setHours(23, 59, 0, 0);
  return toLocalInput(d);
}

/**
 * Optional settings of lab work / an assignment. The work itself comes from the
 * uploaded task file (name, week, when it opens); here the teacher may rename it and
 * add a deadline, points and grading notes for the AI check.
 */
export default function LabForm({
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
  const [title, setTitle] = useState(lab.title);
  const [instructions, setInstructions] = useState(lab.instructions ?? "");
  const [maxScore, setMaxScore] = useState(lab.max_score);
  const [hasDue, setHasDue] = useState(lab.due_at !== null);
  const [dueAt, setDueAt] = useState(
    lab.due_at
      ? toLocalInput(new Date(lab.due_at))
      : suggestedDue(course, lab.week),
  );
  const [allowLate, setAllowLate] = useState(lab.allow_late);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const res = await fetch(`/api/courses/${course.id}/labs/${lab.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          instructions: instructions.trim() || null,
          max_score: maxScore,
          due_at: hasDue && dueAt ? new Date(dueAt).toISOString() : null,
          allow_late: allowLate,
        }),
      });
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return;
      }
      onSaved((await res.json()) as Lab);
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={submit}
      className="space-y-4 border-t border-border bg-surface-2/40 px-4 py-4 sm:px-5"
    >
      <p className="text-sm font-semibold">
        {WORK[lab.kind].one} — нэмэлт тохиргоо
      </p>
      {error && <FormAlert message={error} />}

      <div className="grid gap-4 sm:grid-cols-[1fr_8rem]">
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Нэр</span>
          <input
            required
            maxLength={200}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className={input}
          />
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Дээд оноо</span>
          <input
            type="number"
            min={1}
            max={100}
            required
            value={maxScore}
            onChange={(e) => setMaxScore(Number(e.target.value))}
            className={input}
          />
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <label className="flex cursor-pointer items-center gap-2 text-sm font-medium">
          <input
            type="checkbox"
            checked={hasDue}
            onChange={(e) => setHasDue(e.target.checked)}
            className="h-4 w-4 cursor-pointer accent-[var(--primary)]"
          />
          Эцсийн хугацаатай
        </label>
        {hasDue && (
          <>
            <input
              type="datetime-local"
              required
              aria-label="Илгээх эцсийн хугацаа"
              value={dueAt}
              onChange={(e) => setDueAt(e.target.value)}
              className={`${input} w-auto`}
            />
            <label className="flex cursor-pointer items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={allowLate}
                onChange={(e) => setAllowLate(e.target.checked)}
                className="h-4 w-4 cursor-pointer accent-[var(--primary)]"
              />
              Хоцорч илгээхийг зөвшөөрөх
            </label>
          </>
        )}
      </div>

      <label className="block text-sm">
        <span className="mb-1 block font-medium">
          Үнэлэх шалгуур{" "}
          <span className="font-normal text-muted">
            (заавал биш — AI файлаас гадна үүнийг уншина)
          </span>
        </span>
        <textarea
          rows={3}
          maxLength={10000}
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
          placeholder="Жишээ: зөв ажиллагаа 6, тайлбар 2, тест 2."
          className="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
        />
      </label>

      <div className="flex gap-2">
        <button
          type="submit"
          disabled={saving}
          className="h-10 cursor-pointer rounded-lg bg-primary px-4 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
        >
          {saving ? "Хадгалж байна…" : "Хадгалах"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="h-10 cursor-pointer rounded-lg px-3 text-sm text-muted hover:bg-surface-2 hover:text-foreground"
        >
          Болих
        </button>
      </div>
    </form>
  );
}
