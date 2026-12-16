import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import FaqManager from "@/components/faq/FaqManager";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, FaqItem } from "@/lib/types";
import { CourseListSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Түгээмэл асуулт · AI Сургалтын Туслах" };

export default function TeacherFaqPage({ params }: PageProps<"/teacher/courses/[id]/faq">) {
  return (
    <Suspense fallback={<CourseListSkeleton teacher />}>
      <TeacherFaq params={params} />
    </Suspense>
  );
}

async function TeacherFaq({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, faqRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<FaqItem[]>(`/api/courses/${id}/faq`),
  ]);
  if (!courseRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="teacher" active="faq" />
      <h1 className="text-2xl font-bold tracking-tight">Түгээмэл асуулт</h1>
      <p className="mt-2 max-w-2xl text-muted">
        Оюутны асуулт эдгээрийн аль нэгтэй утгаараа таарвал AI ашиглахгүйгээр таны хариултыг шууд өгнө.
      </p>
      <div className="mt-8">
        <FaqManager courseId={courseRes.data.id} items={faqRes.ok ? faqRes.data : []} />
      </div>
    </DashboardShell>
  );
}
