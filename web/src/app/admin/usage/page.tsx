import { Suspense } from "react";
import type { Metadata } from "next";
import BackLink from "@/components/courses/BackLink";
import DashboardShell from "@/components/dashboard/DashboardShell";
import UsageView from "@/components/admin/UsageView";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Usage } from "@/lib/types";
import { AdminSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "AI ашиглалт · AI Сургалтын Туслах" };

export default function AdminUsagePage() {
  return (
    <Suspense fallback={<AdminSkeleton />}>
      <AdminUsage />
    </Suspense>
  );
}

async function AdminUsage() {
  const user = await requireRole("admin");
  const usageRes = await apiGet<Usage>("/api/admin/usage");

  return (
    <DashboardShell user={user}>
      <BackLink href="/admin" label="Админ самбар" />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">AI ашиглалт</h1>
      <p className="mt-2 max-w-3xl text-muted">Сүүлийн 30 хоногийн бүх асуулт: аль алхам хариулсан, хэдэн удаа AI дуудсан, хэдэн токен зарцуулсан. Багшийн туршилтын асуулт ч орно.</p>
      <div className="mt-8">
        {usageRes.ok ? <UsageView usage={usageRes.data} /> : <p className="text-muted">Мэдээлэл ачаалж чадсангүй.</p>}
      </div>
    </DashboardShell>
  );
}
