import { Suspense } from "react";
import type { Metadata } from "next";
import { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import { StudentWorkList } from "@/components/labs/WorkPages";

export const metadata: Metadata = { title: "Бие даалт · AI Сургалтын Туслах" };

export default function Page({
  params,
}: PageProps<"/student/courses/[id]/assignments">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <StudentWorkList params={params} kind="assignment" />
    </Suspense>
  );
}
