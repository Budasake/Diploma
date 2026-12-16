import { Suspense } from "react";
import type { Metadata } from "next";
import CalendarView from "@/components/calendar/CalendarView";
import DashboardShell from "@/components/dashboard/DashboardShell";
import { requireRole } from "@/lib/auth";
import { CalendarSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Хуанли · AI Сургалтын Туслах" };

/** /teacher/calendar?month=2026-12&course=3 — events, material unlocks. */
export default function TeacherCalendarPage({ searchParams }: PageProps<"/teacher/calendar">) {
  return (
    <Suspense fallback={<CalendarSkeleton />}>
      <TeacherCalendar searchParams={searchParams} />
    </Suspense>
  );
}

/** This month in Mongolia, as "2026-12". */
function currentMonth(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Ulaanbaatar", year: "numeric", month: "2-digit" }).format(
    new Date(),
  );
}

async function TeacherCalendar({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const user = await requireRole("teacher");
  const query = await searchParams;
  const month =
    typeof query.month === "string" && /^\d{4}-(0[1-9]|1[0-2])$/.test(query.month) ? query.month : currentMonth();
  const course = typeof query.course === "string" && /^\d+$/.test(query.course) ? Number(query.course) : null;

  return (
    <DashboardShell user={user}>
      <p className="mb-2 text-sm font-semibold text-primary">Хуанли</p>
      <p className="mb-6 max-w-2xl text-muted">Хичээлийн хуваарь, шалгалт, хугацаа болон материал нээгдэх өдрүүд.</p>
      <CalendarView role="teacher" initialMonth={month} initialCourse={course} />
    </DashboardShell>
  );
}
