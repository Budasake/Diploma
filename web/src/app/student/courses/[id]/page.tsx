import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ChevronRight, Sparkles } from "lucide-react";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import FaqList from "@/components/faq/FaqList";
import StudentMaterialList from "@/components/materials/StudentMaterialList";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, FaqItem, Material } from "@/lib/types";
import { MaterialsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Хичээл · AI Сургалтын Туслах" };

export default function StudentCoursePage({ params }: PageProps<"/student/courses/[id]">) {
  return (
    <Suspense fallback={<MaterialsSkeleton />}>
      <StudentCourse params={params} />
    </Suspense>
  );
}

/** The course's «Материал» tab: files and the teacher's FAQ. */
async function StudentCourse({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("student");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [result, materialsRes, faqRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Material[]>(`/api/courses/${id}/materials`),
    apiGet<FaqItem[]>(`/api/courses/${id}/faq`),
  ]);
  if (!result.ok) notFound(); // not enrolled or doesn't exist
  const course = result.data;
  const materials = materialsRes.ok ? materialsRes.data : [];
  const faq = faqRes.ok ? faqRes.data : [];

  return (
    <DashboardShell user={user}>
      <CourseTabs course={course} role="student" active="materials" />
      {course.description && <p className="mb-6 max-w-3xl text-muted">{course.description}</p>}

      <Link
        href={`/student/courses/${course.id}/chat`}
        className="glass mb-8 flex items-center gap-4 rounded-2xl p-5 transition-colors hover:border-primary/40"
      >
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-primary text-white">
          <Sparkles className="h-6 w-6" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">AI туслахаас асуух</span>
          <span className="block text-sm text-muted">Эдгээр материалаас эх сурвалжтай хариулт авна.</span>
        </span>
        <ChevronRight className="h-5 w-5 shrink-0 text-muted" />
      </Link>

      <div className="space-y-10">
        <section className="min-w-0">
          <h2 className="mb-3 text-lg font-bold">
            Материал <span className="font-normal text-muted">({materials.length})</span>
          </h2>
          <StudentMaterialList materials={materials} currentWeek={course.current_week} />
        </section>
        <section className="min-w-0">
          <h2 className="mb-3 text-lg font-bold">
            Түгээмэл асуулт <span className="font-normal text-muted">({faq.length})</span>
          </h2>
          <FaqList items={faq} />
        </section>
      </div>
    </DashboardShell>
  );
}
