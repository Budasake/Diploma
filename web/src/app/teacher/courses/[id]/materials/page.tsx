import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Search } from "lucide-react";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import TopicsManager from "@/components/learning/TopicsManager";
import MaterialsManager from "@/components/materials/MaterialsManager";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Material, Topic } from "@/lib/types";

export const metadata: Metadata = { title: "Материал · AI Сургалтын Туслах" };

export default function TeacherMaterialsPage({ params }: PageProps<"/teacher/courses/[id]/materials">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <TeacherMaterials params={params} />
    </Suspense>
  );
}

/** The «Материал» tab: upload files, group them into topics, test the search. */
async function TeacherMaterials({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, materialsRes, topicsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Material[]>(`/api/courses/${id}/materials`),
    apiGet<Topic[]>(`/api/courses/${id}/topics`),
  ]);
  if (!courseRes.ok) notFound();
  const course = courseRes.data;
  const topics = topicsRes.ok ? topicsRes.data : [];

  return (
    <DashboardShell user={user}>
      <CourseTabs course={course} role="teacher" active="materials" />
      <div className="grid gap-8 lg:grid-cols-[1fr_22rem]">
        <section className="min-w-0">
          <h1 className="text-2xl font-bold tracking-tight">Материал</h1>
          <p className="mt-1 mb-4 text-sm text-muted">AI туслах зөвхөн энд оруулсан файлуудаас хариулт хайна.</p>
          <MaterialsManager courseId={course.id} initialMaterials={materialsRes.ok ? materialsRes.data : []} topics={topics} />
        </section>
        <aside className="min-w-0 space-y-6">
          <section>
            <h2 className="text-lg font-bold">Сэдэв</h2>
            <p className="mt-1 mb-4 text-sm text-muted">
              Материалаа сэдвээр бүлэглэвэл оюутан сэдэв бүрээр сорил өгч, флэшкарт давтаж, ахицаа харна.
            </p>
            <TopicsManager courseId={course.id} topics={topics} />
          </section>
          <Link
            href={`/teacher/courses/${course.id}/search`}
            className="glass flex items-center gap-3 rounded-2xl px-5 py-4 hover:border-primary/40"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary-soft text-primary-soft-foreground">
              <Search className="h-4 w-4" />
            </span>
            <span className="min-w-0">
              <span className="block font-medium">Хайлт турших</span>
              <span className="block text-sm text-muted">Систем материалаас юу олохыг шалгах</span>
            </span>
          </Link>
        </aside>
      </div>
    </DashboardShell>
  );
}
