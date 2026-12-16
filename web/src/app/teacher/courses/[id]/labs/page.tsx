import { Suspense } from "react";
import type { Metadata } from "next";
import { TeacherWorkList } from "@/components/labs/WorkPages";
import { LabsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Лаборатори · AI Сургалтын Туслах" };

export default function Page({
  params,
}: PageProps<"/teacher/courses/[id]/labs">) {
  return (
    <Suspense fallback={<LabsSkeleton teacher />}>
      <TeacherWorkList params={params} kind="lab" />
    </Suspense>
  );
}
