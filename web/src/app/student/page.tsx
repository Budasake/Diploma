import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, BookOpen, Layers, ListChecks, MessageSquare } from "lucide-react";
import { EmptyCourses } from "@/components/courses/CourseCard";
import JoinCourseForm from "@/components/courses/JoinCourseForm";
import DashboardShell from "@/components/dashboard/DashboardShell";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import type { Conversation, Course, Progress, QuizAttempt } from "@/lib/types";
import { CourseGridSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Оюутны самбар · AI Сургалтын Туслах" };

export default function StudentPage() {
  // Reading the login cookie happens at request time, so it streams in behind Suspense.
  return (
    <Suspense fallback={<CourseGridSkeleton withSidebar />}>
      <StudentDashboard />
    </Suspense>
  );
}

type CourseInfo = {
  course: Course;
  progress: Progress | null;
  lastQuiz: QuizAttempt | null;
  lastChat: Conversation | null;
};

/** Student home: what to do today (cards due, last chat, last quiz), then the courses. */
async function StudentDashboard() {
  const user = await requireRole("student");
  const result = await apiGet<Course[]>("/api/courses");
  const courses = result.ok ? result.data : [];
  const firstName = user.full_name.split(/\s+/).at(-1);

  // One small set of requests per course, all in parallel.
  const infos: CourseInfo[] = await Promise.all(
    courses.map(async (course) => {
      const [p, q, c] = await Promise.all([
        apiGet<Progress>(`/api/courses/${course.id}/progress`),
        apiGet<QuizAttempt[]>(`/api/courses/${course.id}/quiz/attempts`),
        apiGet<Conversation[]>(`/api/courses/${course.id}/conversations`),
      ]);
      return {
        course,
        progress: p.ok ? p.data : null,
        lastQuiz: q.ok ? (q.data[0] ?? null) : null,
        lastChat: c.ok ? (c.data[0] ?? null) : null,
      };
    }),
  );

  const due = infos.reduce((sum, i) => sum + (i.progress?.total.due_now ?? 0), 0);
  const mostDue = [...infos].sort((a, b) => (b.progress?.total.due_now ?? 0) - (a.progress?.total.due_now ?? 0))[0];
  const lastChat = infos
    .filter((i) => i.lastChat)
    .sort((a, b) => b.lastChat!.updated_at.localeCompare(a.lastChat!.updated_at))[0];
  const lastQuiz = infos
    .filter((i) => i.lastQuiz)
    .sort((a, b) => b.lastQuiz!.finished_at.localeCompare(a.lastQuiz!.finished_at))[0];

  return (
    <DashboardShell user={user}>
      <h1 className="text-3xl font-extrabold tracking-tight">Сайн байна уу, {firstName}</h1>
      <p className="mt-1 text-muted">Өнөөдөр юу хийх вэ?</p>

      {courses.length > 0 && (
        <section aria-label="Өнөөдөр" className="mt-6 grid gap-4 md:grid-cols-3">
          <Link
            href={mostDue ? `/student/courses/${mostDue.course.id}/flashcards` : "#"}
            className="flex min-h-40 flex-col gap-3 rounded-3xl bg-primary p-6 text-white transition-colors hover:bg-primary-hover"
          >
            <span className="flex items-center gap-2 text-sm font-semibold text-white/90">
              <Layers className="h-4 w-4" /> Өнөөдөр давтах
            </span>
            <span className="font-display text-4xl font-extrabold">{due} карт</span>
            <span className="mt-auto inline-flex items-center gap-1.5 text-sm font-semibold">
              {due > 0 ? "Флэшкарт эхлүүлэх" : "Флэшкарт үзэх"} <ArrowRight className="h-4 w-4" />
            </span>
          </Link>

          {lastChat ? (
            <Link
              href={`/student/courses/${lastChat.course.id}/chat?c=${lastChat.lastChat!.id}`}
              className="glass flex min-h-40 flex-col gap-2 rounded-3xl p-6 hover:border-primary/40"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-muted">
                <MessageSquare className="h-4 w-4" /> Сүүлийн яриа
              </span>
              <span className="line-clamp-2 font-semibold">{lastChat.lastChat!.title}</span>
              <span className="text-sm text-muted">
                {lastChat.course.title} · {formatDate(lastChat.lastChat!.updated_at)}
              </span>
              <span className="mt-auto text-sm font-semibold text-primary">Үргэлжлүүлэх →</span>
            </Link>
          ) : (
            <Link
              href={`/student/courses/${courses[0].id}/chat`}
              className="glass flex min-h-40 flex-col gap-2 rounded-3xl p-6 hover:border-primary/40"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-muted">
                <MessageSquare className="h-4 w-4" /> AI туслах
              </span>
              <span className="font-semibold">Хичээлийн материалаас асуулт асуугаарай</span>
              <span className="mt-auto text-sm font-semibold text-primary">Асуух →</span>
            </Link>
          )}

          {lastQuiz ? (
            <Link
              href={`/student/courses/${lastQuiz.course.id}/quiz`}
              className="glass flex min-h-40 flex-col gap-2 rounded-3xl p-6 hover:border-primary/40"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-muted">
                <ListChecks className="h-4 w-4" /> Сүүлийн сорил
              </span>
              <span className="font-display text-4xl font-extrabold">
                {lastQuiz.lastQuiz!.score}/{lastQuiz.lastQuiz!.total}
              </span>
              <span className="text-sm text-muted">{lastQuiz.lastQuiz!.topic_title ?? lastQuiz.course.title}</span>
              <span className="mt-auto text-sm font-semibold text-primary">Дахин сорил өгөх →</span>
            </Link>
          ) : (
            <Link
              href={`/student/courses/${courses[0].id}/quiz`}
              className="glass flex min-h-40 flex-col gap-2 rounded-3xl p-6 hover:border-primary/40"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-muted">
                <ListChecks className="h-4 w-4" /> Сорил
              </span>
              <span className="font-semibold">Өөрийгөө шалгаж үзээрэй</span>
              <span className="mt-auto text-sm font-semibold text-primary">Сорил эхлүүлэх →</span>
            </Link>
          )}
        </section>
      )}

      <div className="mt-10 grid gap-6 lg:grid-cols-[1fr_22rem]">
        <section>
          <h2 className="mb-3 text-xl font-extrabold">Миний хичээлүүд</h2>
          {!result.ok && <p className="mb-3 text-sm text-red-700">Хичээлүүдийг ачаалж чадсангүй.</p>}
          {courses.length === 0 ? (
            <EmptyCourses
              title="Та одоогоор хичээлд нэгдээгүй байна"
              text="Багшаасаа хичээлийн код аваад «Хичээлд нэгдэх» хэсэгт оруулна уу."
            />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {infos.map(({ course, progress }) => {
                const t = progress?.total;
                const pct = t && t.term_count ? Math.round((100 * t.mastered) / t.term_count) : 0;
                return (
                  <Link
                    key={course.id}
                    href={`/student/courses/${course.id}/chat`}
                    className="glass flex flex-col gap-4 rounded-3xl p-5 transition-colors hover:border-primary/40"
                  >
                    <span className="flex items-center gap-3">
                      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary-soft text-primary-soft-foreground">
                        <BookOpen className="h-5 w-5" />
                      </span>
                      <span className="min-w-0">
                        <span className="block truncate font-bold">{course.title}</span>
                        <span className="block truncate text-sm text-muted">
                          {course.code ? `${course.code} · ` : ""}
                          {course.teacher_name}
                        </span>
                      </span>
                    </span>
                    {t && t.term_count > 0 && (
                      <span className="block">
                        <span className="flex justify-between text-sm text-muted">
                          <span>Нэр томьёо цээжилсэн</span>
                          <span className="font-semibold text-foreground">
                            {t.mastered} / {t.term_count}
                          </span>
                        </span>
                        <span className="mt-1.5 block h-2 overflow-hidden rounded-full bg-surface-2">
                          <span className="block h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                        </span>
                      </span>
                    )}
                    <span className="flex flex-wrap gap-2 text-sm">
                      {t && t.due_now > 0 && (
                        <span className="rounded-full bg-primary-soft px-2.5 py-1 text-primary-soft-foreground">
                          {t.due_now} карт давтах
                        </span>
                      )}
                      {t && t.quiz_count > 0 && t.attempts === 0 && (
                        <span className="rounded-full bg-amber-50 px-2.5 py-1 text-amber-800">Сорил хүлээж байна</span>
                      )}
                      <span className="rounded-full bg-surface-2 px-2.5 py-1 text-muted">Чат руу орох →</span>
                    </span>
                  </Link>
                );
              })}
            </div>
          )}
        </section>
        <aside className="lg:pt-11">
          <JoinCourseForm />
        </aside>
      </div>
    </DashboardShell>
  );
}
