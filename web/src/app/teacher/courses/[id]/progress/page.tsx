import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import BackLink from "@/components/courses/BackLink";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import StudentsProgressTable from "@/components/learning/StudentsProgressTable";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, StudentsProgress } from "@/lib/types";

export const metadata: Metadata = { title: "Оюутны ахиц · AI Сургалтын Туслах" };

export default function TeacherProgressPage({ params }: PageProps<"/teacher/courses/[id]/progress">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <TeacherProgress params={params} />
    </Suspense>
  );
}

async function TeacherProgress({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, progressRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<StudentsProgress>(`/api/courses/${id}/progress/students`),
  ]);
  if (!courseRes.ok || !progressRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <BackLink href={`/teacher/courses/${id}`} label={courseRes.data.title} />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Оюутны ахиц</h1>
      <p className="mt-2 max-w-2xl text-muted">Оюутан бүрийн сорилын дундаж оноо, нэр томьёоны давтлага. Сорил, карт нь таны баталсан агуулгаас бүрдэнэ.</p>
      <div className="mt-8">
        <StudentsProgressTable data={progressRes.data} />
      </div>
    </DashboardShell>
  );
}
