import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import type { Course } from "@/lib/types";

/** Tab keys per role. The order here is the order on screen. */
const TABS = {
  student: [
    { key: "chat", label: "Чат", path: "/chat" },
    { key: "materials", label: "Материал", path: "" },
    { key: "labs", label: "Лаборатори", path: "/labs" },
    { key: "assignments", label: "Бие даалт", path: "/assignments" },
    { key: "study", label: "Хураангуй", path: "/study" },
    { key: "quiz", label: "Сорил", path: "/quiz" },
    { key: "flashcards", label: "Флэшкарт", path: "/flashcards" },
    { key: "progress", label: "Ахиц", path: "/progress" },
  ],
  teacher: [
    { key: "overview", label: "Тойм", path: "" },
    { key: "materials", label: "Материал", path: "/materials" },
    { key: "labs", label: "Лаборатори", path: "/labs" },
    { key: "assignments", label: "Бие даалт", path: "/assignments" },
    { key: "drafts", label: "AI ноорог", path: "/drafts" },
    { key: "faq", label: "FAQ", path: "/faq" },
    { key: "analytics", label: "Анализ", path: "/analytics" },
    { key: "students", label: "Оюутнууд", path: "/progress" },
    { key: "chat", label: "Турших", path: "/chat" },
  ],
} as const;

export type StudentTab = (typeof TABS.student)[number]["key"];
export type TeacherTab = (typeof TABS.teacher)[number]["key"];

/**
 * The top of every course page: back link, course name and the tab bar.
 * Replaces the old separate pages joined by "← back" links (new UI, Dec 2026).
 */
export default function CourseTabs(
  props:
    | { course: Course; role: "student"; active: StudentTab | null }
    | { course: Course; role: "teacher"; active: TeacherTab | null },
) {
  const { course, role, active } = props;
  const base = `/${role}/courses/${course.id}`;
  const tabs = TABS[role];

  return (
    <div className="glass -mt-4 mb-6 rounded-2xl px-4 pt-4 sm:px-6">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          href={`/${role}`}
          aria-label="Миний хичээлүүд рүү буцах"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-border hover:bg-surface-2"
        >
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div className="min-w-0 flex-1">
          <p className="truncate font-display text-xl font-extrabold tracking-tight">{course.title}</p>
          <p className="truncate text-sm text-muted">
            {course.code ? `${course.code} · ` : ""}
            {role === "student" ? course.teacher_name : `${course.student_count} оюутан`}
            {course.current_week ? ` · ${course.current_week}-р 7 хоног` : ""}
          </p>
        </div>
        {role === "teacher" && course.join_code && (
          <span className="flex items-center gap-2 rounded-xl border border-dashed border-border px-3 py-1.5 text-sm text-muted">
            Нэгдэх код
            <span className="font-mono font-semibold tracking-[0.15em] text-foreground">{course.join_code}</span>
          </span>
        )}
      </div>
      <nav aria-label="Хичээлийн хэсгүүд" className="-mx-1 mt-3 flex gap-1 overflow-x-auto">
        {tabs.map((tab) => {
          const current = tab.key === active;
          return (
            <Link
              key={tab.key}
              href={`${base}${tab.path}`}
              aria-current={current ? "page" : undefined}
              className={`border-b-2 px-3 py-2.5 text-sm whitespace-nowrap transition-colors ${
                current
                  ? "border-primary font-semibold text-primary"
                  : "border-transparent font-medium text-muted hover:text-foreground"
              }`}
            >
              {tab.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
