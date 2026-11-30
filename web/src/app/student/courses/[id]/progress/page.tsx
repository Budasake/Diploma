import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import BackLink from "@/components/courses/BackLink";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import ProgressView from "@/components/learning/ProgressView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Progress } from "@/lib/types";

export const metadata: Metadata = { title: "Миний ахиц · AI Сургалтын Туслах" };

export default function StudentProgressPage({ params }: PageProps<"/student/courses/[id]/progress">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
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
      <BackLink href={`/student/courses/${id}`} label={courseRes.data.title} />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Миний ахиц</h1>
      <p className="mt-2 max-w-2xl text-muted">Сэдэв бүрээр сорилын оноо болон нэр томьёоны цээжлэлт.</p>
      <div className="mt-8">
        <ProgressView progress={progressRes.data} />
      </div>
    </DashboardShell>
  );
}
