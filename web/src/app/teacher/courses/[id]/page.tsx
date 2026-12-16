import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Check, EyeOff, FileCheck, FileSearch, Sparkles } from "lucide-react";
import { RouteBreakdown, Stat, formatNumber } from "@/components/analytics/charts";
import CourseTabs from "@/components/courses/CourseTabs";
import DeleteCourseButton from "@/components/courses/DeleteCourseButton";
import DashboardShell from "@/components/dashboard/DashboardShell";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import {
  visibilityOf,
  type Course,
  type CourseAnalytics,
  type Drafts,
  type FaqItem,
  type Material,
  type StudentsProgress,
} from "@/lib/types";
import { CourseOverviewSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Хичээл · AI Сургалтын Туслах" };

export default function TeacherCoursePage({ params }: PageProps<"/teacher/courses/[id]">) {
  return (
    <Suspense fallback={<CourseOverviewSkeleton />}>
      <TeacherCourse params={params} />
    </Suspense>
  );
}

/** The «Тойм» tab: this week's numbers, what needs attention, and the setup checklist. */
async function TeacherCourse({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, materialsRes, faqRes, draftsRes, analyticsRes, progressRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Material[]>(`/api/courses/${id}/materials`),
    apiGet<FaqItem[]>(`/api/courses/${id}/faq`),
    apiGet<Drafts>(`/api/courses/${id}/drafts`),
    apiGet<CourseAnalytics>(`/api/courses/${id}/analytics?days=7`),
    apiGet<StudentsProgress>(`/api/courses/${id}/progress/students`),
  ]);
  if (!courseRes.ok) notFound();
  const course = courseRes.data;
  const base = `/teacher/courses/${course.id}`;

  const ready = materialsRes.ok ? materialsRes.data.filter((m) => m.status === "ready").length : 0;
  const hidden = materialsRes.ok
    ? materialsRes.data.filter((m) => m.status === "ready" && visibilityOf(m) === "hidden").length
    : 0;
  const faqCount = faqRes.ok ? faqRes.data.length : 0;
  const d = draftsRes.ok ? draftsRes.data : null;
  const all = d ? [...d.summaries, ...d.glossary, ...d.quiz] : [];
  const waiting = all.filter((i) => i.review_status === "draft").length;
  const approved = all.filter((i) => i.review_status === "approved").length;
  const a = analyticsRes.ok ? analyticsRes.data : null;
  const s = a?.summary;
  const averages = progressRes.ok
    ? progressRes.data.students.map((st) => st.average_percent).filter((p): p is number => p !== null)
    : [];
  const average = averages.length ? Math.round(averages.reduce((x, y) => x + y, 0) / averages.length) : null;
  const gap = a?.not_found[0];
  const aiRepeat = a?.top_questions.find((q) => (q.routes.llm ?? 0) >= 2);

  const steps = [
    { done: ready > 0, title: "Материал оруулах", text: ready ? `${ready} файл бэлэн` : "PDF эсвэл Word файл", href: `${base}/materials` },
    { done: faqCount > 0, title: "FAQ оруулах", text: faqCount ? `${faqCount} асуулт` : "Word файлаас оруулах", href: `${base}/faq` },
    {
      done: approved > 0,
      title: "AI ноорог шалгаж батлах",
      text: "Баталсан хураангуй, сорил, флэшкарт оюутанд харагдана",
      href: `${base}/drafts`,
    },
    {
      done: course.student_count > 0,
      title: "Оюутнуудад код хуваалцах",
      text: course.join_code ? `${course.join_code} кодоор нэгдэнэ` : "Нэгдэх код",
      href: `${base}/progress`,
    },
  ];
  const current = steps.findIndex((st) => !st.done);
  const doneCount = steps.filter((st) => st.done).length;

  return (
    <DashboardShell user={user}>
      <CourseTabs course={course} role="teacher" active="overview" />
      <h1 className="sr-only">{course.title} — тойм</h1>

      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <div className="min-w-0 space-y-6">
          <section aria-labelledby="week" className="glass rounded-2xl p-5 sm:p-6">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 id="week" className="text-xl font-extrabold">Энэ 7 хоногт</h2>
              <Link href={`${base}/analytics`} className="text-sm font-semibold text-primary hover:underline">
                Дэлгэрэнгүй анализ →
              </Link>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <div className="rounded-2xl bg-primary-soft p-4">
                <p className="text-sm font-semibold text-primary-soft-foreground">AI-гүйгээр хариулсан</p>
                <p className="mt-1 font-display text-3xl font-extrabold text-primary-soft-foreground">
                  {s && s.total ? `${Math.round((100 * s.without_llm) / s.total)}%` : "—"}
                </p>
              </div>
              <Stat label="Асуулт" value={formatNumber(s?.total ?? 0)} />
              <Stat label="Оюутан" value={String(course.student_count)} />
              <Stat label="Сорилын дундаж" value={average !== null ? `${average}%` : "—"} />
            </div>
            {s && s.total > 0 && (
              <div className="mt-4">
                <RouteBreakdown summary={s} />
              </div>
            )}
          </section>

          <section aria-labelledby="attention" className="glass rounded-2xl p-5 sm:p-6">
            <h2 id="attention" className="text-xl font-extrabold">Анхаарах зүйлс</h2>
            <ul className="mt-4 space-y-3">
              {hidden > 0 && (
                <Attention
                  tone="amber"
                  icon={<EyeOff className="h-4 w-4" />}
                  title={`${hidden} файл оюутанд нууц байна`}
                  text="Нийтлэх эсвэл нээгдэх өдрийг товлох хүртэл оюутан болон AI туслах ашиглахгүй."
                  href={`${base}/materials`}
                  action="Нийтлэх"
                  primary
                />
              )}
              {waiting > 0 && (
                <Attention
                  tone="amber"
                  icon={<FileCheck className="h-4 w-4" />}
                  title={`${waiting} AI ноорог таны шалгалтыг хүлээж байна`}
                  text="Батлах хүртэл оюутанд харагдахгүй."
                  href={`${base}/drafts`}
                  action="Шалгах"
                  primary
                />
              )}
              {gap && (
                <Attention
                  tone="amber"
                  icon={<FileSearch className="h-4 w-4" />}
                  title={`«${gap.question}»`}
                  text={`${gap.count} удаа асуусан, материалд олдсонгүй.`}
                  href={`${base}/faq`}
                  action="FAQ-д нэмэх"
                />
              )}
              {aiRepeat && (
                <Attention
                  tone="blue"
                  icon={<Sparkles className="h-4 w-4" />}
                  title={`«${aiRepeat.question}»`}
                  text={`${aiRepeat.routes.llm} удаа AI хариулсан. FAQ болговол AI дуудлага хэмнэнэ.`}
                  href={`${base}/faq`}
                  action="FAQ болгох"
                />
              )}
              {waiting === 0 && !gap && !aiRepeat && (
                <li className="rounded-xl bg-surface-2 px-4 py-3 text-sm text-muted">Одоогоор анхаарах зүйл алга.</li>
              )}
            </ul>
          </section>

          <div className="flex justify-end">
            <DeleteCourseButton courseId={course.id} title={course.title} />
          </div>
        </div>

        <aside aria-labelledby="setup" className="glass h-fit rounded-2xl p-5 sm:p-6">
          <h2 id="setup" className="text-lg font-extrabold">Хичээлээ бэлдэх</h2>
          <p className="mt-1 text-sm text-muted">
            4 алхмаас {doneCount} нь дууссан
          </p>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-surface-2">
            <div className="h-full rounded-full bg-primary" style={{ width: `${(100 * doneCount) / steps.length}%` }} />
          </div>
          <ol className="mt-4 space-y-2">
            {steps.map((st, i) => (
              <li key={st.title} className={`flex gap-3 rounded-xl p-3 ${i === current ? "bg-primary-soft" : ""}`}>
                {st.done ? (
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary text-white">
                    <Check className="h-4 w-4" />
                  </span>
                ) : (
                  <span
                    className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 text-sm font-bold ${
                      i === current ? "border-primary text-primary" : "border-border text-muted"
                    }`}
                  >
                    {i + 1}
                  </span>
                )}
                <span className="min-w-0 flex-1">
                  <span className={`block font-semibold ${st.done ? "text-muted line-through" : ""}`}>{st.title}</span>
                  <span className="block text-sm text-muted">{st.text}</span>
                  {i === current && (
                    <Link
                      href={st.href}
                      className="mt-2 inline-block rounded-lg bg-primary px-3 py-1.5 text-sm font-semibold text-white hover:bg-primary-hover"
                    >
                      Эхлэх
                    </Link>
                  )}
                </span>
              </li>
            ))}
          </ol>
        </aside>
      </div>
    </DashboardShell>
  );
}

function Attention({
  tone,
  icon,
  title,
  text,
  href,
  action,
  primary,
}: {
  tone: "amber" | "blue";
  icon: React.ReactNode;
  title: string;
  text: string;
  href: string;
  action: string;
  primary?: boolean;
}) {
  return (
    <li
      className={`flex flex-wrap items-center gap-3 rounded-xl border p-4 ${
        tone === "amber" ? "border-amber-200 bg-amber-50" : "border-border bg-surface-2"
      }`}
    >
      <span
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
          tone === "amber" ? "bg-amber-100 text-amber-800" : "bg-primary-soft text-primary-soft-foreground"
        }`}
      >
        {icon}
      </span>
      <span className="min-w-[12rem] flex-1">
        <span className="block font-semibold break-words">{title}</span>
        <span className="block text-sm text-muted">{text}</span>
      </span>
      <Link
        href={href}
        className={`rounded-lg px-3.5 py-2 text-sm font-semibold ${
          primary ? "bg-primary text-white hover:bg-primary-hover" : "border border-border bg-surface hover:bg-surface-2"
        }`}
      >
        {action}
      </Link>
    </li>
  );
}
