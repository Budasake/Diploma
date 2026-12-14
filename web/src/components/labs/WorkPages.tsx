import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import LabReview from "@/components/labs/LabReview";
import StudentLabs from "@/components/labs/StudentLabs";
import TeacherLabList from "@/components/labs/TeacherLabList";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import {
  WORK,
  type Course,
  type Lab,
  type LabSubmissions,
  type WorkKind,
} from "@/lib/types";

/*
 * Page bodies shared by the «Лаборатори» and «Бие даалт» tabs — they work the same
 * way, only the kind differs. Each route's page.tsx wraps one of these in <Suspense>.
 */

type IdParams = Promise<{ id: string }>;

/** Teacher: the list of lab work / assignments made from uploaded files. */
export async function TeacherWorkList({
  params,
  kind,
}: {
  params: IdParams;
  kind: WorkKind;
}) {
  const user = await requireRole("teacher");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, labsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Lab[]>(`/api/courses/${id}/labs?kind=${kind}`),
  ]);
  if (!courseRes.ok) notFound();
  const course = courseRes.data;

  return (
    <DashboardShell user={user}>
      <CourseTabs course={course} role="teacher" active={WORK[kind].path} />
      <h1 className="text-2xl font-bold tracking-tight">{WORK[kind].label}</h1>
      <p className="mt-1 mb-5 max-w-3xl text-sm text-muted">
        Оюутан файлаа илгээмэгц AI даалгавартай нь харьцуулж шалгаад дүгнэлтээ
        зөвхөн танд үзүүлнэ. Та оноо, саналаа засаад оюутанд буцаана.
      </p>
      <TeacherLabList
        course={course}
        kind={kind}
        labs={labsRes.ok ? labsRes.data : []}
      />
    </DashboardShell>
  );
}

/** Teacher: one piece of work — every student's hand-in, the AI review, the grade. */
export async function TeacherWorkDetail({
  params,
  kind,
}: {
  params: Promise<{ id: string; labId: string }>;
  kind: WorkKind;
}) {
  const user = await requireRole("teacher");
  const { id, labId } = await params;
  if (!/^\d+$/.test(id) || !/^\d+$/.test(labId)) notFound();

  const [courseRes, subsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<LabSubmissions>(`/api/courses/${id}/labs/${labId}/submissions`),
  ]);
  if (!courseRes.ok || !subsRes.ok || subsRes.data.lab.kind !== kind)
    notFound();
  const course = courseRes.data;

  return (
    <DashboardShell user={user}>
      <CourseTabs course={course} role="teacher" active={WORK[kind].path} />
      <Link
        href={`/teacher/courses/${course.id}/${WORK[kind].path}`}
        className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Бүх{" "}
        {WORK[kind].label.toLowerCase()}
      </Link>
      <LabReview courseId={course.id} initial={subsRes.data} />
    </DashboardShell>
  );
}

/** Student: open work, hand-in and returned grades. */
export async function StudentWorkList({
  params,
  kind,
}: {
  params: IdParams;
  kind: WorkKind;
}) {
  const user = await requireRole("student");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, labsRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Lab[]>(`/api/courses/${id}/labs?kind=${kind}`),
  ]);
  if (!courseRes.ok) notFound();
  const course = courseRes.data;

  return (
    <DashboardShell user={user}>
      <CourseTabs course={course} role="student" active={WORK[kind].path} />
      <h1 className="text-2xl font-bold tracking-tight">{WORK[kind].label}</h1>
      <p className="mt-1 mb-5 text-sm text-muted">
        Даалгаврын файлыг уншаад ажлаа энд илгээнэ үү. Багш шалгаад оноо,
        саналаа энд буцаана.
      </p>
      <StudentLabs
        courseId={course.id}
        kind={kind}
        labs={labsRes.ok ? labsRes.data : []}
      />
    </DashboardShell>
  );
}
