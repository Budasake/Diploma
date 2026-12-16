import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import QuizRunner from "@/components/learning/QuizRunner";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Progress, QuizAttempt } from "@/lib/types";
import { QuizSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Сорил · AI Сургалтын Туслах" };

export default function StudentQuizPage({ params }: PageProps<"/student/courses/[id]/quiz">) {
  return (
    <Suspense fallback={<QuizSkeleton />}>
      <StudentQuiz params={params} />
    </Suspense>
  );
}

async function StudentQuiz({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("student");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, progressRes, attemptsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Progress>(`/api/courses/${id}/progress`),
    apiGet<QuizAttempt[]>(`/api/courses/${id}/quiz/attempts`),
  ]);
  if (!courseRes.ok || !progressRes.ok) notFound();
  const scopes = [progressRes.data.total, ...progressRes.data.topics.filter((t) => t.topic_id !== null)];

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="student" active="quiz" />
      <h1 className="text-2xl font-bold tracking-tight">Сорил</h1>
      <p className="mt-2 max-w-2xl text-muted">Багшийн баталсан асуултуудаас санамсаргүй сонгоно. Дуусгахад оноо, зөв хариулт, тайлбар, эх хуудсыг харуулна.</p>
      <div className="mt-8">
        <QuizRunner courseId={courseRes.data.id} scopes={scopes} attempts={attemptsRes.ok ? attemptsRes.data : []} />
      </div>
    </DashboardShell>
  );
}
