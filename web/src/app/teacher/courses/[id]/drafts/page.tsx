import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import DraftReview from "@/components/drafts/DraftReview";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Drafts, Material } from "@/lib/types";
import { CourseListSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "AI ноорог · AI Сургалтын Туслах" };

export default function TeacherDraftsPage({ params }: PageProps<"/teacher/courses/[id]/drafts">) {
  return (
    <Suspense fallback={<CourseListSkeleton teacher />}>
      <TeacherDrafts params={params} />
    </Suspense>
  );
}

async function TeacherDrafts({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, materialsRes, draftsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Material[]>(`/api/courses/${id}/materials`),
    apiGet<Drafts>(`/api/courses/${id}/drafts`),
  ]);
  if (!courseRes.ok) notFound();
  const drafts = draftsRes.ok ? draftsRes.data : { jobs: [], summaries: [], glossary: [], quiz: [] };

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="teacher" active="drafts" />
      <h1 className="text-2xl font-bold tracking-tight">AI ноорог</h1>
      <p className="mt-2 max-w-3xl text-muted">
        Gemini материал бүрийг нэг удаа уншиж хураангуй, нэр томьёо, сорилын асуулт бэлтгэнэ. Та шалгаж баталсан
        агуулгыг л оюутан харна; AI туслах ч «хураангуй», «… гэж юу вэ?» асуултад AI дахин дуудалгүйгээр түүгээр хариулна.
      </p>
      <div className="mt-8">
        <DraftReview
          courseId={courseRes.data.id}
          materials={materialsRes.ok ? materialsRes.data : []}
          drafts={drafts}
        />
      </div>
    </DashboardShell>
  );
}
