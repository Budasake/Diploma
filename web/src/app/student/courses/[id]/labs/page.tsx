import { Suspense } from "react";
import type { Metadata } from "next";
import { StudentWorkList } from "@/components/labs/WorkPages";
import { LabsSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Лаборатори · AI Сургалтын Туслах" };

export default function Page({
  params,
}: PageProps<"/student/courses/[id]/labs">) {
  return (
    <Suspense fallback={<LabsSkeleton />}>
      <StudentWorkList params={params} kind="lab" />
    </Suspense>
  );
}
