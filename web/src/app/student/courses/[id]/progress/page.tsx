import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import ProgressView from "@/components/learning/ProgressView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Progress } from "@/lib/types";
import { CourseListSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Миний ахиц · AI Сургалтын Туслах" };

export default function StudentProgressPage({ params }: PageProps<"/student/courses/[id]/progress">) {
  return (
    <Suspense fallback={<CourseListSkeleton />}>
      <StudentProgressContent params={params} />
    </Suspense>
  );
}

async function StudentProgressContent({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("student");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, progressRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Progress>(`/api/courses/${id}/progress`),
  ]);
  if (!courseRes.ok || !progressRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="student" active="progress" />
      <h1 className="text-2xl font-bold tracking-tight">Миний ахиц</h1>
      <p className="mt-2 max-w-2xl text-muted">Сэдэв бүрээр сорилын оноо болон нэр томьёоны цээжлэлт.</p>
      <div className="mt-8">
        <ProgressView progress={progressRes.data} />
      </div>
    </DashboardShell>
  );
}
