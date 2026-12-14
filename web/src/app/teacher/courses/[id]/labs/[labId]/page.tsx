import { Suspense } from "react";
import type { Metadata } from "next";
import { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import { TeacherWorkDetail } from "@/components/labs/WorkPages";

export const metadata: Metadata = {
  title: "Лаборатори шалгах · AI Сургалтын Туслах",
};

export default function Page({
  params,
}: PageProps<"/teacher/courses/[id]/labs/[labId]">) {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <TeacherWorkDetail params={params} kind="lab" />
    </Suspense>
  );
}
