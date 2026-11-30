import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, BarChart3, BookOpen, ChevronRight, Layers, ListChecks, Sparkles } from "lucide-react";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import FaqList from "@/components/faq/FaqList";
import StudentMaterialList from "@/components/materials/StudentMaterialList";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, FaqItem, Material } from "@/lib/types";

export const metadata: Metadata = { title: "Хичээл · AI Сургалтын Туслах" };

export default function StudentCoursePage({ params }: PageProps<"/student/courses/[id]">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <StudentCourse params={params} />
    </Suspense>
  );
}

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
      <Link href="/student" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-foreground">
        <ArrowLeft className="h-4 w-4" /> Миний хичээлүүд
      </Link>

      {course.code && <p className="mt-4 font-mono text-sm text-muted">{course.code}</p>}
      <h1 className="mt-1 text-3xl font-bold tracking-tight">{course.title}</h1>
      <p className="mt-2 text-muted">Багш: {course.teacher_name}</p>
      {course.description && <p className="mt-3 max-w-2xl text-muted">{course.description}</p>}

      <Link
        href={`/student/courses/${course.id}/chat`}
        className="glass mt-8 flex items-center gap-4 rounded-2xl p-5 transition-colors hover:bg-surface-2/60"
      >
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-brand-gradient text-white">
          <Sparkles className="h-6 w-6" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">AI туслахаас асуух</span>
          <span className="block text-sm text-muted">Хичээлийн материалаас эх сурвалжтай хариулт авна.</span>
        </span>
        <ChevronRight className="h-5 w-5 shrink-0 text-muted" />
      </Link>

      <Link
        href={`/student/courses/${course.id}/study`}
        className="glass mt-4 flex items-center gap-4 rounded-2xl p-5 transition-colors hover:bg-surface-2/60"
      >
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-primary/30 bg-primary-soft text-primary-soft-foreground">
          <BookOpen className="h-6 w-6" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">Хураангуй ба нэр томьёо</span>
          <span className="block text-sm text-muted">Багшийн баталсан товч агуулга, нэр томьёоны тайлбар.</span>
        </span>
        <ChevronRight className="h-5 w-5 shrink-0 text-muted" />
      </Link>

      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <StudyCard href={`/student/courses/${course.id}/quiz`} icon={<ListChecks className="h-5 w-5" />} title="Сорил" text="Өөрийгөө шалгах" />
        <StudyCard href={`/student/courses/${course.id}/flashcards`} icon={<Layers className="h-5 w-5" />} title="Флэшкарт" text="Нэр томьёо цээжлэх" />
        <StudyCard href={`/student/courses/${course.id}/progress`} icon={<BarChart3 className="h-5 w-5" />} title="Миний ахиц" text="Сэдэв бүрээр" />
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-[1fr_24rem]">
        <section className="min-w-0">
          <h2 className="mb-3 text-lg font-semibold">
            Түгээмэл асуулт <span className="text-muted">({faq.length})</span>
          </h2>
          <FaqList items={faq} />
        </section>
        <section className="min-w-0">
          <h2 className="mb-3 text-lg font-semibold">
            Материал <span className="text-muted">({materials.length})</span>
          </h2>
          <StudentMaterialList materials={materials} />
        </section>
      </div>

    </DashboardShell>
  );
}

function StudyCard({ href, icon, title, text }: { href: string; icon: React.ReactNode; title: string; text: string }) {
  return (
    <Link href={href} className="glass flex items-center gap-3 rounded-2xl p-4 transition-colors hover:bg-surface-2/60">
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-primary/30 bg-primary-soft text-primary-soft-foreground">
        {icon}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block font-semibold">{title}</span>
        <span className="block text-sm text-muted">{text}</span>
      </span>
      <ChevronRight className="h-4 w-4 shrink-0 text-muted" />
    </Link>
  );
}
