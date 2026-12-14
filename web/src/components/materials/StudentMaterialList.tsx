import Link from "next/link";
import type { ReactNode } from "react";
import {
  BookOpen,
  ChevronRight,
  ClipboardList,
  FileText,
  FlaskConical,
  Lock,
  Presentation,
} from "lucide-react";
import { formatDateTime, formatSize } from "@/lib/format";
import {
  KIND_LABEL,
  SEMESTER_WEEKS,
  type Material,
  type MaterialKind,
} from "@/lib/types";

const KIND_ICON: Record<MaterialKind, typeof BookOpen> = {
  book: BookOpen,
  lecture: Presentation,
  lab: FlaskConical,
  assignment: ClipboardList,
};

/**
 * Read-only list of a course's materials, for students: books first (always open),
 * then each week with its lectures | labs side by side, then assignments (бие даалт). Files the teacher has scheduled for later are
 * shown locked, with the time they open.
 */
export default function StudentMaterialList({
  materials,
  currentWeek = null,
}: {
  materials: Material[];
  currentWeek?: number | null;
}) {
  if (materials.length === 0) {
    return (
      <div className="glass flex flex-col items-center rounded-2xl px-6 py-10 text-center">
        <FileText className="h-8 w-8 text-muted" aria-hidden="true" />
        <p className="mt-3 font-medium">
          Багш одоогоор материал нийтлээгүй байна
        </p>
        <p className="mt-1 text-sm text-muted">Нийтэлмэгц энд гарч ирнэ.</p>
      </div>
    );
  }

  const books = materials.filter((m) => m.kind === "book");
  const isWeekly = (m: Material) => m.kind === "lecture" || m.kind === "lab";
  const weeks = Array.from({ length: SEMESTER_WEEKS }, (_, i) => i + 1)
    .map((week) => ({
      week,
      items: materials.filter((m) => isWeekly(m) && m.week === week),
    }))
    .filter((g) => g.items.length);
  const assignments = materials
    .filter((m) => m.kind === "assignment")
    .sort((a, b) => (a.week ?? 99) - (b.week ?? 99) || byName(a, b));
  const other = materials.filter((m) => isWeekly(m) && m.week == null);

  return (
    <div className="space-y-3">
      {books.length > 0 && (
        <Card title="Ном" count={books.length}>
          <FileList items={books} />
        </Card>
      )}
      {weeks.map(({ week, items }) => (
        <Card
          key={week}
          title={`${week}-р 7 хоног`}
          count={items.length}
          current={week === currentWeek}
        >
          {/* Lectures on the left, labs on the right (stacked on phones). */}
          <div className="grid gap-3 p-3 sm:p-4 md:grid-cols-2">
            {(["lecture", "lab"] as const).map((k) => {
              const Icon = KIND_ICON[k];
              const column = items.filter((m) => m.kind === k);
              return (
                <div
                  key={k}
                  className={`min-w-0 overflow-hidden rounded-xl border border-border border-l-4 bg-surface ${COLUMN_ACCENT[k]}`}
                >
                  <p
                    className={`flex items-center gap-1.5 px-3 py-2 text-xs font-semibold ${KIND_TINT[k]}`}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                    {KIND_LABEL[k]}
                    <span className="ml-auto font-medium opacity-80">
                      {column.length}
                    </span>
                  </p>
                  {column.length ? (
                    <FileList items={column} />
                  ) : (
                    <p className="px-4 py-4 text-center text-xs text-muted italic">
                      {k === "lecture" ? "Лекц алга" : "Лаборатори алга"}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </Card>
      ))}
      {assignments.length > 0 && (
        <Card title="Бие даалт" count={assignments.length}>
          <FileList items={assignments} showWeek sorted />
        </Card>
      )}
      {other.length > 0 && (
        <Card
          title={weeks.length || books.length ? "Бусад" : "Материал"}
          count={other.length}
        >
          <FileList items={other} />
        </Card>
      )}
    </div>
  );
}

/** Coloured left edge so the lecture and lab boxes of a week read as two things. */
const COLUMN_ACCENT = {
  lecture: "border-l-primary",
  lab: "border-l-teal-600",
} as const;

const KIND_TINT: Record<MaterialKind, string> = {
  book: "bg-violet-500/10 text-violet-700",
  lecture: "bg-primary-soft text-primary-soft-foreground",
  lab: "bg-teal-500/10 text-teal-800",
  assignment: "bg-orange-500/10 text-orange-800",
};

/** Lectures before labs; "Лекц 2" before "Лекц 10". */
function byName(a: Material, b: Material) {
  const order: Record<MaterialKind, number> = {
    lecture: 0,
    lab: 1,
    assignment: 2,
    book: 3,
  };
  return (
    order[a.kind] - order[b.kind] ||
    sortKey(a.filename).localeCompare(sortKey(b.filename), "mn", {
      numeric: true,
      sensitivity: "base",
    })
  );
}

/** File name without the extension and with "_" shown as spaces. */
function displayName(filename: string) {
  return filename
    .replace(/\.(pdf|docx)$/i, "")
    .replace(/_+/g, " ")
    .trim();
}

function Card({
  title,
  count,
  current = false,
  children,
}: {
  title: string;
  count: number;
  current?: boolean;
  children: ReactNode;
}) {
  return (
    <section
      aria-label={title}
      className={`glass overflow-hidden rounded-2xl ${current ? "ring-1 ring-primary/40" : ""}`}
    >
      <h3
        className={`flex items-center gap-2 border-b border-border px-4 py-2.5 text-sm font-semibold sm:px-5 ${
          current ? "bg-primary-soft/60" : "bg-surface-2/50"
        }`}
      >
        {title}
        <span className="rounded-full bg-surface px-2 py-0.5 text-xs font-normal text-muted">
          {count}
        </span>
        {current && (
          <span className="rounded-full bg-primary px-2 py-0.5 text-[11px] font-semibold text-white">
            Одоо
          </span>
        )}
      </h3>
      {children}
    </section>
  );
}

/** Open files (links) first, then locked ones with the time they open. */
function FileList({
  items,
  showWeek = false,
  sorted = false,
}: {
  items: Material[];
  showWeek?: boolean;
  sorted?: boolean; // keep the given order
}) {
  const open = items.filter((m) => m.visible_now);
  if (!sorted) open.sort(byName);
  const locked = items
    .filter((m) => !m.visible_now)
    .sort((a, b) => (a.published_at ?? "").localeCompare(b.published_at ?? ""));
  const label = (m: Material) =>
    showWeek && m.week ? `${m.week}-р 7 хоног` : KIND_LABEL[m.kind];
  return (
    <ul className="divide-y divide-border">
      {open.map((m) => {
        const Icon = KIND_ICON[m.kind];
        return (
          <li key={m.id}>
            <Link
              href={`/student/courses/${m.course_id}/materials/${m.id}`}
              title={m.filename}
              className="flex cursor-pointer items-center gap-3 px-4 py-3 transition-colors hover:bg-surface-2/60 sm:px-5"
            >
              <span
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${KIND_TINT[m.kind]}`}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium">
                  {displayName(m.filename)}
                </span>
                <span className="block text-xs text-muted">
                  {label(m)} · {m.file_type.toUpperCase()} ·{" "}
                  {formatSize(m.size_bytes)}
                  {m.page_count != null && ` · ${m.page_count} хуудас`}
                </span>
              </span>
              <ChevronRight
                className="h-4 w-4 shrink-0 text-muted"
                aria-hidden="true"
              />
            </Link>
          </li>
        );
      })}
      {locked.map((m) => (
        <li
          key={m.id}
          className="flex items-center gap-3 bg-surface-2/40 px-4 py-3 sm:px-5"
        >
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-500/10 text-slate-600">
            <Lock className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-medium text-muted">
              {displayName(m.filename)}
            </span>
            <span className="block text-xs text-muted">{label(m)}</span>
          </span>
          <span className="shrink-0 rounded-full bg-amber-500/10 px-2.5 py-0.5 text-xs font-medium text-amber-800">
            {m.published_at
              ? `${formatDateTime(m.published_at)}-д нээгдэнэ`
              : "Удахгүй"}
          </span>
          <span className="sr-only">Түгжээтэй</span>
        </li>
      ))}
    </ul>
  );
}

/** Name for sorting: only letters and digits, so "Лекц №4" sorts like "Лекц4". */
function sortKey(filename: string) {
  return filename.replace(/\.(pdf|docx)$/i, "").replace(/[^\p{L}\p{N}]+/gu, "");
}
