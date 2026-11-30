import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import BackLink from "@/components/courses/BackLink";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import FlashcardDeck from "@/components/learning/FlashcardDeck";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Course, Flashcards, Topic } from "@/lib/types";

export const metadata: Metadata = { title: "Флэшкарт · AI Сургалтын Туслах" };

export default function StudentFlashcardsPage({ params }: PageProps<"/student/courses/[id]/flashcards">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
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
      <BackLink href={`/student/courses/${id}`} label={courseRes.data.title} />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Флэшкарт</h1>
      <p className="mt-2 max-w-2xl text-muted">Нэр томьёог давтаж цээжлээрэй. Мэдсэн карт хэдэн өдрийн дараа, мэдээгүй карт удахгүй дахин гарч ирнэ (Leitner арга).</p>
      <div className="mt-8">
        <FlashcardDeck courseId={courseRes.data.id} topics={topicsRes.ok ? topicsRes.data : []} initial={deckRes.data} />
      </div>
    </DashboardShell>
  );
}
