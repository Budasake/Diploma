import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import StudyView from "@/components/study/StudyView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Study } from "@/lib/types";
import { CourseListSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Хураангуй · AI Сургалтын Туслах" };

export default function StudentStudyPage({ params }: PageProps<"/student/courses/[id]/study">) {
  return (
    <Suspense fallback={<CourseListSkeleton />}>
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
      <CourseTabs course={courseRes.data} role="student" active="study" />
      <h1 className="text-2xl font-bold tracking-tight">Хураангуй ба нэр томьёо</h1>
      <p className="mt-2 max-w-2xl text-muted">Багшийн шалгаж баталсан агуулга. Хуудасны холбоосоор эх материалыг нээнэ.</p>
      <div className="mt-8">
        <StudyView courseId={courseRes.data.id} study={studyRes.data} />
      </div>
    </DashboardShell>
  );
}
