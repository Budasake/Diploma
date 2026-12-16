import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import CourseTabs from "@/components/courses/CourseTabs";
import DashboardShell from "@/components/dashboard/DashboardShell";
import FlashcardDeck from "@/components/learning/FlashcardDeck";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Flashcards, Topic } from "@/lib/types";
import { FlashcardsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Флэшкарт · AI Сургалтын Туслах" };

export default function StudentFlashcardsPage({ params }: PageProps<"/student/courses/[id]/flashcards">) {
  return (
    <Suspense fallback={<FlashcardsSkeleton />}>
      <StudentFlashcards params={params} />
    </Suspense>
  );
}

async function StudentFlashcards({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireRole("student");
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();

  const [courseRes, topicsRes, deckRes] = await Promise.all([
    apiGet<Course>(`/api/courses/${id}`),
    apiGet<Topic[]>(`/api/courses/${id}/topics`),
    apiGet<Flashcards>(`/api/courses/${id}/flashcards`),
  ]);
  if (!courseRes.ok || !deckRes.ok) notFound();

  return (
    <DashboardShell user={user}>
      <CourseTabs course={courseRes.data} role="student" active="flashcards" />
      <h1 className="text-2xl font-bold tracking-tight">Флэшкарт</h1>
      <p className="mt-2 max-w-2xl text-muted">Нэр томьёог давтаж цээжлээрэй. Мэдсэн карт хэдэн өдрийн дараа, мэдээгүй карт удахгүй дахин гарч ирнэ (Leitner арга).</p>
      <div className="mt-8">
        <FlashcardDeck courseId={courseRes.data.id} topics={topicsRes.ok ? topicsRes.data : []} initial={deckRes.data} />
      </div>
    </DashboardShell>
  );
}
