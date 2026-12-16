import { Suspense } from "react";
import type { Metadata } from "next";
import { TeacherWorkList } from "@/components/labs/WorkPages";
import { LabsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Бие даалт · AI Сургалтын Туслах" };

export default function Page({
  params,
}: PageProps<"/teacher/courses/[id]/assignments">) {
  return (
    <Suspense fallback={<LabsSkeleton teacher />}>
      <TeacherWorkList params={params} kind="assignment" />
    </Suspense>
  );
}
