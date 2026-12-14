import { Suspense } from "react";
import type { Metadata } from "next";
import { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import { TeacherWorkList } from "@/components/labs/WorkPages";

export const metadata: Metadata = { title: "Бие даалт · AI Сургалтын Туслах" };

export default function Page({
  params,
}: PageProps<"/teacher/courses/[id]/assignments">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <TeacherWorkList params={params} kind="assignment" />
    </Suspense>
  );
}
