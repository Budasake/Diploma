import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import AnalyticsView from "@/components/analytics/AnalyticsView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, CourseAnalytics } from "@/lib/types";
import { AnalyticsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Асуултын анализ · AI Сургалтын Туслах" };

export default function TeacherAnalyticsPage({ params }: PageProps<"/teacher/courses/[id]/analytics">) {
  return (
    <Suspense fallback={<AnalyticsSkeleton />}>
      <TeacherAnalytics params={params} />
    </Suspense>
  );
}

async function TeacherAnalytics({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  const [courseRes, analyticsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<CourseAnalytics>(`/api/courses/${id}/analytics`),
  ]);
  if (!courseRes.ok || !analyticsRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="teacher" active="analytics" />
      <h1 className="text-2xl font-bold tracking-tight">Асуултын анализ</h1>
      <p className="mt-2 max-w-3xl text-muted">Оюутнууд юу асууж байгаа, асуулт бүрийг чиглүүлэгчийн аль алхам хариулсан, материалд юу дутуу байгааг харуулна.</p>
      <div className="mt-8">
        <AnalyticsView courseId={courseRes.data.id} initial={analyticsRes.data} />
      </div>
    </DashboardShell>
  );
}
