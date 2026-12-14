import { Suspense } from "react";
import type { Metadata } from "next";
import { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import { TeacherWorkList } from "@/components/labs/WorkPages";

export const metadata: Metadata = { title: "Лаборатори · AI Сургалтын Туслах" };

export default function Page({
  params,
}: PageProps<"/teacher/courses/[id]/labs">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <TeacherWorkList params={params} kind="lab" />
    </Suspense>
  );
}
