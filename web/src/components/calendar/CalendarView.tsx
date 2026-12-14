"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlarmClock,
  BookOpen,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  FlaskConical,
  GraduationCap,
  Layers,
  LoaderCircle,
  Lock,
  LockOpen,
  Pencil,
  Plus,
  Trash2,
  type LucideIcon,
} from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import EventForm, { type EventDraft } from "@/components/calendar/EventForm";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { formatDay, formatTime } from "@/lib/format";
import {
  eventKindLabel,
  type CalendarData,
  type CalendarItem,
  type EventKind,
} from "@/lib/types";

const WEEKDAYS = ["Да", "Мя", "Лх", "Пү", "Ба", "Бя", "Ня"];
const WEEKDAY_NAMES = [
  "Даваа",
  "Мягмар",
  "Лхагва",
  "Пүрэв",
  "Баасан",
  "Бямба",
  "Ням",
];

// ---------- dates (all in the browser's time zone) ----------

const pad = (n: number) => String(n).padStart(2, "0");
const dayKey = (d: Date) =>
  `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const monthKey = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
const addDays = (d: Date, n: number) =>
  new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const weekdayIndex = (d: Date) => (d.getDay() + 6) % 7; // Monday = 0

function firstOfMonth(month: string): Date {
  const [y, m] = month.split("-").map(Number);
  return new Date(y, m - 1, 1);
}

/** Six weeks, Monday first, covering the whole month. */
function gridDays(first: Date): Date[] {
  const start = addDays(first, -weekdayIndex(first));
  return Array.from({ length: 42 }, (_, i) => addDays(start, i));
}

// ---------- how each kind of item looks ----------

type Look = { icon: LucideIcon; label: string; chip: string; dot: string };

function lookOf(item: Pick<CalendarItem, "type" | "kind" | "unlocked">): Look {
  if (item.type === "lab") {
    return {
      icon: FlaskConical,
      label: "Лаборатори, бие даалтын хугацаа",
      chip: "bg-orange-50 text-orange-900 border-orange-200",
      dot: "bg-orange-500",
    };
  }
  if (item.type === "unlock") {
    return {
      icon: item.unlocked ? LockOpen : Lock,
      label: "Материал нээгдэнэ",
      chip: "bg-sky-50 text-sky-900 border-sky-200",
      dot: "bg-sky-500",
    };
  }
  if (item.type === "review") {
    return {
      icon: Layers,
      label: "Карт давтах",
      chip: "bg-violet-50 text-violet-900 border-violet-200",
      dot: "bg-violet-500",
    };
  }
  return EVENT_LOOKS[item.kind ?? "other"];
}

const EVENT_LOOKS: Record<EventKind, Look> = {
  exam: {
    icon: GraduationCap,
    label: eventKindLabel.exam,
    chip: "bg-red-50 text-red-800 border-red-200",
    dot: "bg-red-500",
  },
  deadline: {
    icon: AlarmClock,
    label: eventKindLabel.deadline,
    chip: "bg-amber-50 text-amber-900 border-amber-200",
    dot: "bg-amber-500",
  },
  lesson: {
    icon: BookOpen,
    label: eventKindLabel.lesson,
    chip: "bg-primary-soft text-primary-soft-foreground border-blue-200",
    dot: "bg-primary",
  },
  lab: {
    icon: FlaskConical,
    label: eventKindLabel.lab,
    chip: "bg-teal-50 text-teal-900 border-teal-200",
    dot: "bg-teal-600",
  },
  other: {
    icon: CalendarDays,
    label: eventKindLabel.other,
    chip: "bg-slate-100 text-slate-800 border-slate-200",
    dot: "bg-slate-500",
  },
};

const LEGEND: { key: string; look: Look }[] = [
  { key: "exam", look: EVENT_LOOKS.exam },
  { key: "deadline", look: EVENT_LOOKS.deadline },
  { key: "lesson", look: EVENT_LOOKS.lesson },
  { key: "lab", look: EVENT_LOOKS.lab },
  { key: "lab-due", look: lookOf({ type: "lab", kind: null, unlocked: null }) },
  {
    key: "unlock",
    look: lookOf({ type: "unlock", kind: null, unlocked: false }),
  },
];

function chipTitle(item: CalendarItem): string {
  if (item.type === "review") return `${item.count} карт давтах`;
  return item.title;
}

/**
 * Month calendar for teachers and students: teacher events (classes, labs, exams,
 * deadlines), material unlock dates and — for students — flashcard reviews due.
 * The month and course filter live in the URL (?month=2026-12&course=3) so a view
 * can be bookmarked or shared.
 */
export default function CalendarView({
  role,
  initialMonth,
  initialCourse,
}: {
  role: "teacher" | "student";
  initialMonth: string;
  initialCourse: number | null;
}) {
  const router = useRouter();
  const today = useMemo(() => new Date(), []);
  const [month, setMonth] = useState(initialMonth);
  const [courseId, setCourseId] = useState<number | null>(initialCourse);
  const [data, setData] = useState<CalendarData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState(() =>
    monthKey(today) === initialMonth ? dayKey(today) : `${initialMonth}-01`,
  );
  const [draft, setDraft] = useState<EventDraft | null>(null); // event form open
  const [busyEvent, setBusyEvent] = useState<number | null>(null);

  const first = firstOfMonth(month);
  const days = gridDays(first);
  const [reloads, setReloads] = useState(0); // bump to fetch again (after a change)

  // Fetch the six visible weeks whenever the month, course filter or `reloads` change.
  useEffect(() => {
    let cancelled = false;
    const grid = gridDays(firstOfMonth(month));
    const params = new URLSearchParams({
      start: grid[0].toISOString(),
      end: addDays(grid[41], 1).toISOString(),
    });
    if (courseId !== null) params.set("course_id", String(courseId));
    (async () => {
      try {
        const res = await fetch(`/api/calendar?${params}`, {
          cache: "no-store",
        });
        if (cancelled) return;
        if (res.ok) {
          setData((await res.json()) as CalendarData);
          setError(null);
        } else {
          setError(await errorMessageFrom(res));
        }
      } catch {
        if (!cancelled) setError(NETWORK_ERROR);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [month, courseId, reloads]);

  function reload() {
    setLoading(true);
    setReloads((n) => n + 1);
  }

  function updateUrl(nextMonth: string, nextCourse: number | null) {
    const params = new URLSearchParams({ month: nextMonth });
    if (nextCourse !== null) params.set("course", String(nextCourse));
    router.replace(`?${params}`, { scroll: false });
  }

  function goMonth(delta: number) {
    const next = monthKey(
      new Date(first.getFullYear(), first.getMonth() + delta, 1),
    );
    setLoading(true);
    setMonth(next);
    setSelected(next === monthKey(today) ? dayKey(today) : `${next}-01`);
    updateUrl(next, courseId);
  }

  function goToday() {
    if (monthKey(today) !== month) setLoading(true);
    setMonth(monthKey(today));
    setSelected(dayKey(today));
    updateUrl(monthKey(today), courseId);
  }

  // Items per day; an event lasting several days appears on each of them.
  const byDay = useMemo(() => {
    const map = new Map<string, CalendarItem[]>();
    for (const item of data?.items ?? []) {
      const start = new Date(item.starts_at);
      const end = item.ends_at ? new Date(item.ends_at) : start;
      let d = new Date(start.getFullYear(), start.getMonth(), start.getDate());
      for (let i = 0; i < 14 && d <= end; i++, d = addDays(d, 1)) {
        const key = dayKey(d);
        map.set(key, [...(map.get(key) ?? []), item]);
      }
    }
    return map;
  }, [data]);

  const managed = (data?.courses ?? []).filter((c) => c.can_manage);
  const canAdd = role === "teacher" && managed.length > 0;
  const selectedDate = new Date(`${selected}T00:00:00`);
  const selectedItems = byDay.get(selected) ?? [];
  // Coming up: from today on, not already shown for the selected day.
  const todayStart = new Date(
    today.getFullYear(),
    today.getMonth(),
    today.getDate(),
  );
  const upcoming = (data?.items ?? [])
    .filter(
      (i) =>
        new Date(i.starts_at) >= todayStart &&
        dayKey(new Date(i.starts_at)) !== selected,
    )
    .slice(0, 5);

  function openNew(date: string) {
    setDraft({
      courseId: courseId ?? managed[0]?.id ?? 0,
      title: "",
      kind: "lesson",
      date,
      start: "09:00",
      end: "",
      description: "",
    });
  }

  function openEdit(item: CalendarItem) {
    const start = new Date(item.starts_at);
    setDraft({
      eventId: item.event_id!,
      courseId: item.course_id,
      title: item.title,
      kind: item.kind ?? "other",
      date: dayKey(start),
      start: formatTime(start),
      end: item.ends_at ? formatTime(item.ends_at) : "",
      description: item.description ?? "",
    });
  }

  async function remove(item: CalendarItem) {
    if (
      !confirm(
        `«${item.title}» үйл явдлыг устгах уу? Буцааж сэргээх боломжгүй.`,
      )
    )
      return;
    setBusyEvent(item.event_id);
    setError(null);
    try {
      const res = await fetch(
        `/api/courses/${item.course_id}/events/${item.event_id}`,
        { method: "DELETE" },
      );
      if (!res.ok) setError(await errorMessageFrom(res));
      reload();
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusyEvent(null);
    }
  }

  function itemLink(item: CalendarItem): string | null {
    const base = `/${role}/courses/${item.course_id}`;
    if (item.type === "review") return `${base}/flashcards`;
    if (item.type === "lab") {
      const path = item.lab_kind === "assignment" ? "assignments" : "labs";
      return role === "teacher"
        ? `${base}/${path}/${item.lab_id}`
        : `${base}/${path}`;
    }
    if (item.type === "unlock") {
      if (role === "teacher") return `${base}/materials`;
      return item.unlocked ? `${base}/materials/${item.material_id}` : null;
    }
    return null;
  }

  return (
    <div className="space-y-5">
      {/* Header: month navigation, course filter, add */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="font-display text-2xl font-extrabold tracking-tight sm:text-3xl">
          {first.getFullYear()} оны {first.getMonth() + 1}-р сар
        </h1>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => goMonth(-1)}
            aria-label="Өмнөх сар"
            className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl border border-border bg-surface transition-colors hover:bg-surface-2"
          >
            <ChevronLeft className="h-5 w-5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => goMonth(1)}
            aria-label="Дараагийн сар"
            className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl border border-border bg-surface transition-colors hover:bg-surface-2"
          >
            <ChevronRight className="h-5 w-5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={goToday}
            className="h-10 cursor-pointer rounded-xl border border-border bg-surface px-3 text-sm font-semibold transition-colors hover:bg-surface-2"
          >
            Өнөөдөр
          </button>
        </div>
        {loading && (
          <LoaderCircle
            className="h-5 w-5 animate-spin text-muted"
            aria-label="Ачаалж байна"
          />
        )}

        <div className="ml-auto flex flex-wrap items-center gap-2">
          {(data?.courses.length ?? 0) > 1 && (
            <label className="flex items-center gap-2 text-sm">
              <span className="text-muted">Хичээл</span>
              <select
                value={courseId ?? ""}
                onChange={(e) => {
                  const next = e.target.value ? Number(e.target.value) : null;
                  setLoading(true);
                  setCourseId(next);
                  updateUrl(month, next);
                }}
                className="h-10 max-w-52 cursor-pointer rounded-xl border border-border bg-surface px-3 outline-none focus:border-primary"
              >
                <option value="">Бүх хичээл</option>
                {data?.courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </label>
          )}
          {canAdd && (
            <button
              type="button"
              onClick={() => openNew(selected)}
              className="inline-flex h-10 cursor-pointer items-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-white transition-colors hover:bg-primary-hover"
            >
              <Plus className="h-4 w-4" aria-hidden="true" /> Үйл явдал нэмэх
            </button>
          )}
        </div>
      </div>

      {/* Legend: icon + colour, so colour is never the only signal */}
      <ul
        className="flex flex-wrap gap-x-4 gap-y-2 text-xs text-muted"
        aria-label="Тэмдэглэгээ"
      >
        {[
          ...LEGEND,
          ...(role === "student"
            ? [
                {
                  key: "review",
                  look: lookOf({ type: "review", kind: null, unlocked: null }),
                },
              ]
            : []),
        ].map(({ key, look: { icon: Icon, label, dot } }) => (
          <li key={key} className="inline-flex items-center gap-1.5">
            <span
              className={`h-2.5 w-2.5 rounded-full ${dot}`}
              aria-hidden="true"
            />
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
            {label}
          </li>
        ))}
      </ul>

      {error && <FormAlert message={error} />}

      {draft && (
        <EventForm
          draft={draft}
          courses={managed}
          onCancel={() => setDraft(null)}
          onSaved={() => {
            setDraft(null);
            reload();
          }}
        />
      )}

      {data && data.courses.length === 0 ? (
        <div className="glass rounded-2xl p-10 text-center">
          <CalendarDays
            className="mx-auto h-10 w-10 text-primary"
            aria-hidden="true"
          />
          <p className="mt-3 font-semibold">Хичээл алга</p>
          <p className="mt-1 text-sm text-muted">
            {role === "teacher"
              ? "Хичээл үүсгэсний дараа энд хуваарь, шалгалт, материал нээгдэх өдрүүд харагдана."
              : "Хичээлд нэгдсэний дараа энд шалгалт, даалгаврын хугацаа, шинэ материал харагдана."}
          </p>
        </div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-[1fr_20rem]">
          {/* Month grid */}
          <section
            aria-label="Сарын хуанли"
            className="glass min-w-0 overflow-hidden rounded-2xl"
          >
            <div className="grid grid-cols-7 border-b border-border bg-surface-2/50 text-center text-xs font-semibold text-muted">
              {WEEKDAYS.map((w, i) => (
                <div
                  key={w}
                  className={`py-2 ${i >= 5 ? "text-slate-500" : ""}`}
                >
                  <abbr title={WEEKDAY_NAMES[i]} className="no-underline">
                    {w}
                  </abbr>
                </div>
              ))}
            </div>
            <div className="grid grid-cols-7">
              {days.map((d) => {
                const key = dayKey(d);
                const items = byDay.get(key) ?? [];
                const inMonth = d.getMonth() === first.getMonth();
                const isToday = key === dayKey(today);
                const isSelected = key === selected;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setSelected(key)}
                    aria-pressed={isSelected}
                    aria-label={`${formatDay(d)}${items.length ? `, ${items.length} зүйл` : ""}`}
                    className={`relative flex min-h-16 min-w-0 cursor-pointer flex-col items-stretch gap-1 border-r border-b border-border p-1.5 text-left transition-colors last:border-r-0 sm:min-h-28 sm:p-2 [&:nth-child(7n)]:border-r-0 ${
                      isSelected
                        ? "bg-primary-soft/70"
                        : inMonth
                          ? "bg-surface hover:bg-surface-2/70"
                          : "bg-surface-2/40 hover:bg-surface-2"
                    }`}
                  >
                    <span
                      className={`flex h-7 w-7 items-center justify-center rounded-full text-sm ${
                        isToday
                          ? "bg-primary font-bold text-white"
                          : inMonth
                            ? "font-semibold"
                            : "text-muted"
                      }`}
                    >
                      {d.getDate()}
                    </span>
                    {/* Phones: coloured dots. Larger screens: chips with titles. */}
                    {items.length > 0 && (
                      <span
                        className="flex flex-wrap gap-1 sm:hidden"
                        aria-hidden="true"
                      >
                        {items.slice(0, 4).map((it) => (
                          <span
                            key={it.key}
                            className={`h-1.5 w-1.5 rounded-full ${lookOf(it).dot}`}
                          />
                        ))}
                      </span>
                    )}
                    <span className="hidden min-w-0 flex-col gap-1 sm:flex">
                      {items.slice(0, 3).map((it) => {
                        const look = lookOf(it);
                        const Icon = look.icon;
                        return (
                          <span
                            key={it.key}
                            className={`flex min-w-0 items-center gap-1 rounded-md border px-1.5 py-0.5 text-[11px] leading-tight font-medium ${look.chip}`}
                          >
                            <Icon
                              className="h-3 w-3 shrink-0"
                              aria-hidden="true"
                            />
                            <span className="truncate">{chipTitle(it)}</span>
                          </span>
                        );
                      })}
                      {items.length > 3 && (
                        <span className="px-1 text-[11px] font-semibold text-muted">
                          +{items.length - 3} бусад
                        </span>
                      )}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>

          {/* Selected day + coming up */}
          <aside className="space-y-5">
            <section
              aria-labelledby="day-title"
              className="glass rounded-2xl p-5"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 id="day-title" className="text-lg font-extrabold">
                    {formatDay(selectedDate)}
                  </h2>
                  <p className="text-sm text-muted">
                    {WEEKDAY_NAMES[weekdayIndex(selectedDate)]}
                  </p>
                </div>
                {canAdd && (
                  <button
                    type="button"
                    onClick={() => openNew(selected)}
                    aria-label={`${formatDay(selectedDate)}-нд үйл явдал нэмэх`}
                    className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl bg-primary-soft text-primary-soft-foreground transition-colors hover:bg-primary hover:text-white"
                  >
                    <Plus className="h-5 w-5" aria-hidden="true" />
                  </button>
                )}
              </div>
              {selectedItems.length === 0 ? (
                <p className="mt-4 text-sm text-muted">
                  Энэ өдөр төлөвлөсөн зүйл алга.
                </p>
              ) : (
                <ul className="mt-4 space-y-3">
                  {selectedItems.map((item) => (
                    <ItemRow
                      key={item.key}
                      item={item}
                      href={itemLink(item)}
                      showCourse={(data?.courses.length ?? 0) > 1}
                      canEdit={
                        item.type === "event" &&
                        managed.some((c) => c.id === item.course_id)
                      }
                      busy={busyEvent === item.event_id}
                      onEdit={() => openEdit(item)}
                      onDelete={() => remove(item)}
                    />
                  ))}
                </ul>
              )}
            </section>

            {upcoming.length > 0 && (
              <section
                aria-labelledby="soon-title"
                className="glass rounded-2xl p-5"
              >
                <h2 id="soon-title" className="text-lg font-extrabold">
                  Удахгүй
                </h2>
                <ul className="mt-3 space-y-2">
                  {upcoming.map((item) => {
                    const look = lookOf(item);
                    const Icon = look.icon;
                    const start = new Date(item.starts_at);
                    return (
                      <li key={item.key}>
                        <button
                          type="button"
                          onClick={() => setSelected(dayKey(start))}
                          className="flex w-full cursor-pointer items-center gap-3 rounded-xl p-2 text-left transition-colors hover:bg-surface-2"
                        >
                          <span
                            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${look.chip}`}
                          >
                            <Icon className="h-4 w-4" aria-hidden="true" />
                          </span>
                          <span className="min-w-0 flex-1">
                            <span className="block truncate text-sm font-semibold">
                              {chipTitle(item)}
                            </span>
                            <span className="block text-xs text-muted">
                              {formatDay(start)}
                              {item.type !== "review" &&
                                `, ${formatTime(start)}`}
                            </span>
                          </span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </section>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}

function ItemRow({
  item,
  href,
  showCourse,
  canEdit,
  busy,
  onEdit,
  onDelete,
}: {
  item: CalendarItem;
  href: string | null;
  showCourse: boolean;
  canEdit: boolean;
  busy: boolean;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const look = lookOf(item);
  const Icon = look.icon;
  const start = new Date(item.starts_at);
  const when =
    item.type === "review"
      ? dayKey(start) === dayKey(new Date())
        ? "Өнөөдөр давтахад бэлэн"
        : "Энэ өдөр давтах ээлж нь болно"
      : item.type === "unlock"
        ? `${formatTime(start)}-д ${item.unlocked ? "нээгдсэн" : "нээгдэнэ"}`
        : item.type === "lab"
          ? `${formatTime(start)} хүртэл илгээнэ${item.submitted === true ? " · илгээсэн" : item.submitted === false ? " · илгээгээгүй" : ""}`
          : `${formatTime(start)}${item.ends_at ? `–${formatTime(item.ends_at)}` : ""} · ${look.label}`;
  const title = item.type === "unlock" ? `«${item.title}»` : chipTitle(item);

  return (
    <li className={`rounded-xl border p-3 ${look.chip}`}>
      <div className="flex items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          {href ? (
            <Link
              href={href}
              className="block font-semibold break-words underline-offset-2 hover:underline"
            >
              {title}
            </Link>
          ) : (
            <p className="font-semibold break-words">{title}</p>
          )}
          <p className="text-xs opacity-90">{when}</p>
          {showCourse && (
            <p className="text-xs opacity-90">{item.course_title}</p>
          )}
          {item.description && (
            <p className="mt-1.5 text-sm break-words whitespace-pre-line">
              {item.description}
            </p>
          )}
        </div>
        {canEdit && (
          <div className="-mt-1 -mr-1 flex shrink-0">
            <button
              type="button"
              onClick={onEdit}
              aria-label={`«${item.title}»-г засах`}
              className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg transition-colors hover:bg-white/70"
            >
              <Pencil className="h-4 w-4" aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={onDelete}
              disabled={busy}
              aria-label={`«${item.title}»-г устгах`}
              className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg transition-colors hover:bg-white/70 disabled:opacity-50"
            >
              {busy ? (
                <LoaderCircle className="h-4 w-4 animate-spin" />
              ) : (
                <Trash2 className="h-4 w-4" aria-hidden="true" />
              )}
            </button>
          </div>
        )}
      </div>
    </li>
  );
}
