import { Suspense } from "react";
import type { Metadata } from "next";
import { TeacherWorkDetail } from "@/components/labs/WorkPages";
import { LabReviewSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = {
  title: "Бие даалт шалгах · AI Сургалтын Туслах",
};

export default function Page({
  params,
}: PageProps<"/teacher/courses/[id]/assignments/[labId]">) {
  return (
    <Suspense fallback={<LabReviewSkeleton />}>
      <TeacherWorkDetail params={params} kind="assignment" />
    </Suspense>
  );
}
