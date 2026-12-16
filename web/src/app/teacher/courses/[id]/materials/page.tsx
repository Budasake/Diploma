import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Search } from "lucide-react";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import MaterialsManager from "@/components/materials/MaterialsManager";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Material, Topic } from "@/lib/types";
import { MaterialsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Материал · AI Сургалтын Туслах" };

export default function TeacherMaterialsPage({
  params,
}: PageProps<"/teacher/courses/[id]/materials">) {
  return (
    <Suspense fallback={<MaterialsSkeleton teacher />}>
      <TeacherMaterials params={params} />
    </Suspense>
  );
}

/** The «Материал» tab: upload files by type and week, publish them, test the search. */
async function TeacherMaterials({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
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
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Материал</h1>
          <p className="mt-1 max-w-3xl text-sm text-muted">
            Ном оюутанд шууд нээгдэнэ. Лекц, лабораторийг 7 хоногоор нь
            байршуулж, хэзээ нээхийг та шийднэ. AI туслах зөвхөн нээлттэй
            файлаас хариулна.
          </p>
        </div>
        <Link
          href={`/teacher/courses/${course.id}/search`}
          className="inline-flex h-9 items-center gap-2 rounded-lg border border-border bg-surface px-3 text-sm font-medium hover:bg-surface-2"
        >
          <Search className="h-4 w-4" aria-hidden="true" /> Хайлт турших
        </Link>
      </div>

      <MaterialsManager
        course={course}
        initialMaterials={materialsRes.ok ? materialsRes.data : []}
        topics={topics}
      />
    </DashboardShell>
  );
}
