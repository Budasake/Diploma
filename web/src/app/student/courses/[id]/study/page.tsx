import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import BackLink from "@/components/courses/BackLink";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import StudyView from "@/components/study/StudyView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Study } from "@/lib/types";

export const metadata: Metadata = { title: "Хураангуй · AI Сургалтын Туслах" };

export default function StudentStudyPage({ params }: PageProps<"/student/courses/[id]/study">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <StudentStudy params={params} />
    </Suspense>
  );
}

async function StudentStudy({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("student");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, studyRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Study>(`/api/courses/${id}/study`),
  ]);
  if (!courseRes.ok || !studyRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <BackLink href={`/student/courses/${id}`} label={courseRes.data.title} />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Хураангуй ба нэр томьёо</h1>
      <p className="mt-2 max-w-2xl text-muted">Багшийн шалгаж баталсан агуулга. Хуудасны холбоосоор эх материалыг нээнэ.</p>
      <div className="mt-8">
        <StudyView courseId={courseRes.data.id} study={studyRes.data} />
      </div>
    </DashboardShell>
  );
}
