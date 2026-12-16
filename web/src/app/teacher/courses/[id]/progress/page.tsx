import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import StudentsTable from "@/components/courses/StudentsTable";
import StudentsProgressTable from "@/components/learning/StudentsProgressTable";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Student, StudentsProgress } from "@/lib/types";
import { CourseTableSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Оюутнууд · AI Сургалтын Туслах" };

export default function TeacherProgressPage({ params }: PageProps<"/teacher/courses/[id]/progress">) {
  return (
    <Suspense fallback={<CourseTableSkeleton />}>
      <TeacherProgress params={params} />
    </Suspense>
  );
}

async function TeacherProgress({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, progressRes, studentsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<StudentsProgress>(`/api/courses/${id}/progress/students`),
    apiGet<Student[]>(`/api/courses/${id}/students`),
  ]);
  if (!courseRes.ok || !progressRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="teacher" active="students" />
      <h1 className="text-2xl font-bold tracking-tight">Оюутнуудын ахиц</h1>
      <p className="mt-1 max-w-2xl text-sm text-muted">
        Оюутан бүрийн сорилын дундаж оноо, нэр томьёоны давтлага. Сорил, карт нь таны баталсан агуулгаас бүрдэнэ.
      </p>
      <div className="mt-6">
        <StudentsProgressTable data={progressRes.data} />
      </div>
      <h2 className="mt-10 text-lg font-bold">
        Бүртгэлтэй оюутнууд <span className="font-normal text-muted">({studentsRes.ok ? studentsRes.data.length : 0})</span>
      </h2>
      <p className="mt-1 mb-4 text-sm text-muted">Нэгдэх кодыг толгой хэсгээс хуулж оюутнуудад өгнө.</p>
      <div className="max-w-xl">
        <StudentsTable courseId={courseRes.data.id} students={studentsRes.ok ? studentsRes.data : []} />
      </div>
    </DashboardShell>
  );
}
