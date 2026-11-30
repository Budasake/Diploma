import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import BackLink from "@/components/courses/BackLink";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import AnalyticsView from "@/components/analytics/AnalyticsView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, CourseAnalytics } from "@/lib/types";

export const metadata: Metadata = { title: "Асуултын анализ · AI Сургалтын Туслах" };

export default function TeacherAnalyticsPage({ params }: PageProps<"/teacher/courses/[id]/analytics">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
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
      <BackLink href={`/teacher/courses/${id}`} label={courseRes.data.title} />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Асуултын анализ</h1>
      <p className="mt-2 max-w-3xl text-muted">Оюутнууд юу асууж байгаа, асуулт бүрийг чиглүүлэгчийн аль алхам хариулсан, материалд юу дутуу байгааг харуулна.</p>
      <div className="mt-8">
        <AnalyticsView courseId={courseRes.data.id} initial={analyticsRes.data} />
      </div>
    </DashboardShell>
  );
}
