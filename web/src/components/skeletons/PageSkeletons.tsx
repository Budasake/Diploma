import { Sparkles } from "lucide-react";
import { LoadingLabel, Skeleton, SkeletonText } from "@/components/ui/Skeleton";

/*
 * Skeleton screens: grey placeholders shaped like each page's real layout.
 * They are the <Suspense> fallbacks of the protected pages, so the page "appears"
 * instantly and the real content fills in once the user and the data are loaded.
 */

/** Same top bar and width as DashboardShell, with placeholder content. */
export function ShellSkeleton({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col" role="status" aria-busy="true" aria-live="polite">
      <LoadingLabel />
      <header className="sticky top-0 z-40 border-b border-border bg-background/70 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-2 px-4 sm:gap-4">
          <span className="flex items-center gap-2 font-semibold">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-gradient">
              <Sparkles className="h-4 w-4 text-white" aria-hidden="true" />
            </span>
            <span className="hidden sm:inline">AI Туслах</span>
          </span>
          <div className="hidden gap-2 sm:flex">
            <Skeleton className="h-8 w-24 rounded-xl" />
            <Skeleton className="h-8 w-20 rounded-xl" />
          </div>
          <div className="flex items-center gap-3">
            <Skeleton className="h-9 w-9 rounded-full" />
            <div className="space-y-1.5">
              <Skeleton className="h-3 w-24" />
              <Skeleton className="h-2.5 w-14" />
            </div>
            <Skeleton className="h-9 w-9 rounded-xl" />
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-10">{children}</main>
    </div>
  );
}

/** Generic page: title, subtitle and three cards (kept for pages without their own skeleton). */
export function DashboardSkeleton() {
  return (
    <ShellSkeleton>
      <PageTitleSkeleton />
      <div className="grid gap-4 pt-6 md:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
    </ShellSkeleton>
  );
}

function PageTitleSkeleton({ wide = false }: { wide?: boolean }) {
  return (
    <div className="space-y-3">
      <Skeleton className={`h-8 ${wide ? "w-72" : "w-56"} max-w-full`} />
      <Skeleton className="h-4 w-96 max-w-full" />
    </div>
  );
}

function CardSkeleton({ className = "" }: { className?: string }) {
  return (
    <div className={`glass rounded-2xl p-5 ${className}`}>
      <div className="flex items-start justify-between">
        <Skeleton className="h-10 w-10 rounded-xl" />
        <Skeleton className="h-5 w-14 rounded-full" />
      </div>
      <Skeleton className="mt-4 h-4 w-3/4" />
      <Skeleton className="mt-2 h-3 w-1/2" />
      <div className="mt-4 flex items-center justify-between border-t border-border pt-3">
        <Skeleton className="h-3 w-24" />
        <Skeleton className="h-4 w-4 rounded" />
      </div>
    </div>
  );
}

/* ---------- Dashboards ---------- */

/** Teacher / student home: «Миний хичээлүүд» + course cards. */
export function CourseGridSkeleton({ withSidebar = false }: { withSidebar?: boolean }) {
  const cards = (
    <div className={`grid gap-4 sm:grid-cols-2 ${withSidebar ? "" : "lg:grid-cols-3"}`}>
      {Array.from({ length: withSidebar ? 4 : 6 }, (_, i) => (
        <CardSkeleton key={i} />
      ))}
    </div>
  );
  return (
    <ShellSkeleton>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <PageTitleSkeleton wide />
        <Skeleton className="h-10 w-40 rounded-xl" />
      </div>
      {withSidebar ? (
        <div className="mt-10 grid gap-6 lg:grid-cols-[1fr_22rem]">
          {cards}
          <div className="glass space-y-3 rounded-3xl p-5">
            <Skeleton className="h-5 w-32" />
            <Skeleton className="h-11 w-full rounded-xl" />
            <Skeleton className="h-10 w-28 rounded-xl" />
          </div>
        </div>
      ) : (
        <div className="mt-8">{cards}</div>
      )}
    </ShellSkeleton>
  );
}

/* ---------- Course pages ---------- */

/** Course header + tab bar, like CourseTabs. */
export function CourseTabsSkeleton({ tabs = 8 }: { tabs?: number }) {
  return (
    <div className="glass -mt-4 mb-6 rounded-2xl px-4 pt-4 sm:px-6">
      <div className="flex items-center gap-3">
        <Skeleton className="h-10 w-10 shrink-0 rounded-xl" />
        <div className="min-w-0 flex-1 space-y-2">
          <Skeleton className="h-5 w-64 max-w-full" />
          <Skeleton className="h-3 w-40 max-w-full" />
        </div>
      </div>
      <div className="-mx-1 mt-3 flex gap-3 overflow-hidden pb-3 pt-1">
        {Array.from({ length: tabs }, (_, i) => (
          <Skeleton key={i} className="h-5 w-20 shrink-0" />
        ))}
      </div>
    </div>
  );
}

/** Course page frame: shell + course tabs + the page body. */
export function CourseSkeleton({ children, tabs }: { children: React.ReactNode; tabs?: number }) {
  return (
    <ShellSkeleton>
      <CourseTabsSkeleton tabs={tabs} />
      {children}
    </ShellSkeleton>
  );
}

function SectionTitle() {
  return <Skeleton className="mb-3 h-5 w-40" />;
}

/** One file row (icon, name, meta, badge). */
function FileRow() {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3">
      <Skeleton className="h-9 w-9 shrink-0 rounded-lg" />
      <div className="min-w-0 flex-1 space-y-1.5">
        <Skeleton className="h-3.5 w-3/5" />
        <Skeleton className="h-2.5 w-2/5" />
      </div>
      <Skeleton className="hidden h-6 w-16 rounded-full sm:block" />
    </div>
  );
}

/** «Материал»: ask-AI banner (student) or title (teacher), then weeks of files. */
export function MaterialsSkeleton({ teacher = false }: { teacher?: boolean }) {
  return (
    <CourseSkeleton tabs={teacher ? 9 : 8}>
      {teacher ? (
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <PageTitleSkeleton />
          <Skeleton className="h-9 w-36 rounded-lg" />
        </div>
      ) : (
        <div className="glass mb-8 flex items-center gap-4 rounded-2xl p-5">
          <Skeleton className="h-12 w-12 shrink-0 rounded-2xl" />
          <div className="min-w-0 flex-1 space-y-2">
            <Skeleton className="h-4 w-44 max-w-full" />
            <Skeleton className="h-3 w-72 max-w-full" />
          </div>
        </div>
      )}
      {teacher && <Skeleton className="mb-6 h-36 w-full rounded-2xl" />}
      <div className="space-y-8">
        {[0, 1].map((week) => (
          <section key={week}>
            <SectionTitle />
            <div className="grid gap-3 md:grid-cols-2">
              {[0, 1, 2, 3].map((i) => (
                <FileRow key={i} />
              ))}
            </div>
          </section>
        ))}
      </div>
    </CourseSkeleton>
  );
}

/** Chat: conversation list on the left, message panel with input on the right. */
export function ChatSkeleton({ teacher = false }: { teacher?: boolean }) {
  return (
    <CourseSkeleton tabs={teacher ? 9 : 8}>
      <div className="grid gap-6 lg:grid-cols-[15rem_1fr]">
        <aside className="hidden space-y-2 lg:block">
          <Skeleton className="h-3 w-28" />
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-9 w-full rounded-xl" />
          ))}
          <div className="pt-3">
            <Skeleton className="h-3 w-24" />
          </div>
          <Skeleton className="h-9 w-full rounded-xl" />
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-8 w-full" />
          ))}
        </aside>
        <section
          style={{ height: "calc(100dvh - 17rem)", minHeight: "28rem" }}
          className="glass flex min-w-0 flex-col rounded-2xl"
        >
          <div className="flex-1 space-y-5 px-4 py-5 sm:px-6">
            <div className="ml-auto w-2/3 max-w-sm">
              <Skeleton className="h-10 w-full rounded-2xl rounded-br-sm" />
            </div>
            <div className="w-5/6 max-w-xl space-y-2 rounded-2xl rounded-bl-sm bg-surface-2 p-4">
              <SkeletonText lines={4} />
              <div className="flex gap-2 pt-2">
                <Skeleton className="h-6 w-20 rounded-full" />
                <Skeleton className="h-6 w-20 rounded-full" />
              </div>
            </div>
            <div className="ml-auto w-1/2 max-w-xs">
              <Skeleton className="h-10 w-full rounded-2xl rounded-br-sm" />
            </div>
          </div>
          <div className="border-t border-border p-3">
            <Skeleton className="h-12 w-full rounded-xl" />
          </div>
        </section>
      </div>
    </CourseSkeleton>
  );
}

/** «Лаборатори» / «Бие даалт»: cards in three columns. */
export function LabsSkeleton({ teacher = false }: { teacher?: boolean }) {
  return (
    <CourseSkeleton tabs={teacher ? 9 : 8}>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <PageTitleSkeleton />
        {teacher && <Skeleton className="h-10 w-36 rounded-xl" />}
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }, (_, i) => (
          <div key={i} className="glass space-y-3 rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <Skeleton className="h-5 w-16 rounded-full" />
              <Skeleton className="h-5 w-20 rounded-full" />
            </div>
            <Skeleton className="h-4 w-4/5" />
            <SkeletonText lines={2} />
            <div className="flex items-center justify-between border-t border-border pt-3">
              <Skeleton className="h-3 w-24" />
              <Skeleton className="h-8 w-24 rounded-lg" />
            </div>
          </div>
        ))}
      </div>
    </CourseSkeleton>
  );
}

/** One submission's review page: task header + roster table. */
export function LabReviewSkeleton() {
  return (
    <CourseSkeleton tabs={9}>
      <PageTitleSkeleton wide />
      <div className="mt-6">
        <TableSkeleton rows={6} />
      </div>
    </CourseSkeleton>
  );
}

/** «Сорил»: progress bar, question card with four options, side panel. */
export function QuizSkeleton() {
  return (
    <CourseSkeleton>
      <PageTitleSkeleton />
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_18rem]">
        <section className="min-w-0 space-y-4">
          <div className="flex justify-between">
            <Skeleton className="h-3.5 w-24" />
            <Skeleton className="h-3.5 w-20" />
          </div>
          <Skeleton className="h-2 w-full rounded-full" />
          <div className="glass space-y-5 rounded-3xl p-6 sm:p-8">
            <Skeleton className="h-5 w-4/5" />
            <div className="space-y-3">
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="flex items-center gap-3 rounded-xl border border-border p-3">
                  <Skeleton className="h-7 w-7 shrink-0 rounded-lg" />
                  <Skeleton className="h-3.5 flex-1" />
                </div>
              ))}
            </div>
          </div>
        </section>
        <aside className="glass hidden space-y-3 rounded-2xl p-5 lg:block">
          <Skeleton className="h-4 w-28" />
          <div className="grid grid-cols-5 gap-2">
            {Array.from({ length: 10 }, (_, i) => (
              <Skeleton key={i} className="h-9 rounded-lg" />
            ))}
          </div>
          <Skeleton className="h-10 w-full rounded-xl" />
        </aside>
      </div>
    </CourseSkeleton>
  );
}

/** «Флэшкарт»: Leitner box counters + one big card + answer buttons. */
export function FlashcardsSkeleton() {
  return (
    <CourseSkeleton>
      <PageTitleSkeleton />
      <div className="mt-6 grid grid-cols-5 gap-2 sm:gap-3">
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} className="glass space-y-2 rounded-xl p-3 text-center">
            <Skeleton className="mx-auto h-5 w-8" />
            <Skeleton className="mx-auto h-2.5 w-12 max-w-full" />
          </div>
        ))}
      </div>
      <div className="glass mx-auto mt-6 flex min-h-64 max-w-2xl flex-col items-center justify-center gap-4 rounded-3xl p-8">
        <Skeleton className="h-3 w-24" />
        <Skeleton className="h-7 w-2/3" />
        <Skeleton className="h-3 w-40" />
      </div>
      <div className="mx-auto mt-4 flex max-w-2xl justify-center gap-3">
        <Skeleton className="h-11 w-36 rounded-xl" />
        <Skeleton className="h-11 w-36 rounded-xl" />
      </div>
    </CourseSkeleton>
  );
}

/** «Анализ»: stat tiles, route bars, per-day chart, top questions. */
export function AnalyticsSkeleton() {
  return (
    <CourseSkeleton tabs={9}>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <PageTitleSkeleton />
        <Skeleton className="h-10 w-48 rounded-xl" />
      </div>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="glass space-y-3 rounded-2xl p-5">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="h-7 w-16" />
          </div>
        ))}
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="glass space-y-4 rounded-2xl p-5">
          <Skeleton className="h-4 w-36" />
          {[90, 70, 50, 35, 20].map((w) => (
            <div key={w} className="flex items-center gap-3">
              <Skeleton className="h-3 w-20 shrink-0" />
              <Skeleton className="h-3" style={{ width: `${w}%` }} />
            </div>
          ))}
        </div>
        <div className="glass rounded-2xl p-5">
          <Skeleton className="h-4 w-32" />
          <div className="mt-4 flex h-40 items-end gap-2">
            {[40, 65, 30, 80, 55, 90, 45, 70, 35, 60, 75, 50, 85, 40].map((h, i) => (
              <Skeleton key={i} className="flex-1 rounded-t-md rounded-b-none" style={{ height: `${h}%` }} />
            ))}
          </div>
        </div>
      </div>
      <div className="mt-6">
        <TableSkeleton rows={5} />
      </div>
    </CourseSkeleton>
  );
}

/** Lists of text items: FAQ, drafts, summaries, search, progress. */
export function CourseListSkeleton({ teacher = false }: { teacher?: boolean }) {
  return (
    <CourseSkeleton tabs={teacher ? 9 : 8}>
      <PageTitleSkeleton />
      <div className="mt-6 space-y-3">
        {Array.from({ length: 5 }, (_, i) => (
          <div key={i} className="glass space-y-3 rounded-2xl p-5">
            <div className="flex items-center justify-between gap-3">
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-6 w-20 rounded-full" />
            </div>
            <SkeletonText lines={2} />
          </div>
        ))}
      </div>
    </CourseSkeleton>
  );
}

/** Teacher course overview: stats + quick links. */
export function CourseOverviewSkeleton() {
  return (
    <CourseSkeleton tabs={9}>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="glass space-y-3 rounded-2xl p-5">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="h-7 w-14" />
          </div>
        ))}
      </div>
      <div className="mt-6 grid gap-4 md:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
    </CourseSkeleton>
  );
}

/** Students' progress table and similar rosters. */
export function CourseTableSkeleton() {
  return (
    <CourseSkeleton tabs={9}>
      <PageTitleSkeleton />
      <div className="mt-6">
        <TableSkeleton rows={8} />
      </div>
    </CourseSkeleton>
  );
}

/** PDF viewer: toolbar + tall page area (+ text panel for teachers). */
export function ViewerSkeleton() {
  return (
    <ShellSkeleton>
      <Skeleton className="mb-4 h-4 w-32" />
      <Skeleton className="mb-4 h-7 w-80 max-w-full" />
      <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
        <Skeleton className="w-full rounded-2xl" style={{ height: "75vh" }} />
        <div className="glass hidden space-y-3 rounded-2xl p-5 lg:block">
          <Skeleton className="h-4 w-24" />
          <SkeletonText lines={8} />
        </div>
      </div>
    </ShellSkeleton>
  );
}

/* ---------- Calendar ---------- */

/** Month controls + 7 × 5 grid, like CalendarView (the body is reused while months load). */
export function CalendarGridSkeleton() {
  return (
    <div aria-hidden="true">
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <Skeleton className="h-7 w-40" />
        <Skeleton className="h-10 w-10 rounded-xl" />
        <Skeleton className="h-10 w-10 rounded-xl" />
        <Skeleton className="h-10 w-20 rounded-xl" />
        <Skeleton className="ml-auto h-10 w-40 rounded-xl" />
      </div>
      <div className="glass overflow-hidden rounded-2xl">
        <div className="grid grid-cols-7 border-b border-border">
          {Array.from({ length: 7 }, (_, i) => (
            <div key={i} className="p-2">
              <Skeleton className="mx-auto h-3 w-6" />
            </div>
          ))}
        </div>
        <div className="grid grid-cols-7">
          {Array.from({ length: 35 }, (_, i) => (
            <div key={i} className="h-20 space-y-1.5 border-b border-r border-border p-1.5 sm:h-24">
              <Skeleton className="h-3 w-4" />
              {i % 4 === 1 && <Skeleton className="h-3.5 w-full rounded" />}
              {i % 9 === 3 && <Skeleton className="h-3.5 w-3/4 rounded" />}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function CalendarSkeleton() {
  return (
    <ShellSkeleton>
      <Skeleton className="mb-3 h-4 w-20" />
      <Skeleton className="mb-6 h-4 w-96 max-w-full" />
      <CalendarGridSkeleton />
    </ShellSkeleton>
  );
}

/* ---------- Admin ---------- */

export function AdminSkeleton() {
  return (
    <ShellSkeleton>
      <PageTitleSkeleton />
      <div className="mt-6">
        <TableSkeleton rows={8} />
      </div>
    </ShellSkeleton>
  );
}

/* ---------- Shared pieces ---------- */

export function TableSkeleton({ rows = 6 }: { rows?: number }) {
  return (
    <div className="glass overflow-hidden rounded-2xl">
      <div className="flex gap-4 border-b border-border bg-surface-2 px-4 py-3">
        <Skeleton className="h-3 w-1/4" />
        <Skeleton className="h-3 w-1/6" />
        <Skeleton className="hidden h-3 w-1/6 sm:block" />
        <Skeleton className="ml-auto h-3 w-16" />
      </div>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-4 border-b border-border px-4 py-3 last:border-b-0">
          <Skeleton className="h-8 w-8 shrink-0 rounded-full" />
          <Skeleton className="h-3.5 w-1/4" />
          <Skeleton className="h-3 w-1/6" />
          <Skeleton className="hidden h-3 w-1/6 sm:block" />
          <Skeleton className="ml-auto h-6 w-16 rounded-full" />
        </div>
      ))}
    </div>
  );
}
