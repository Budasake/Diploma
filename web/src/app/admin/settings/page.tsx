import { Suspense } from "react";
import type { Metadata } from "next";
import BackLink from "@/components/courses/BackLink";
import DashboardShell from "@/components/dashboard/DashboardShell";
import SettingsForm from "@/components/admin/SettingsForm";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { SystemSettings } from "@/lib/types";
import { AdminSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Тохиргоо · AI Сургалтын Туслах" };

export default function AdminSettingsPage() {
  return (
    <Suspense fallback={<AdminSkeleton />}>
      <AdminSettings />
    </Suspense>
  );
}

async function AdminSettings() {
  const user = await requireRole("admin");
  const settingsRes = await apiGet<SystemSettings>("/api/admin/settings");

  return (
    <DashboardShell user={user}>
      <BackLink href="/admin" label="Админ самбар" />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Тохиргоо</h1>
      <p className="mt-2 max-w-3xl text-muted">Системийн ерөнхий тохиргоо. Өөрчлөлт шууд хүчинтэй болно, сервер дахин эхлүүлэх шаардлагагүй.</p>
      <div className="mt-8">
        {settingsRes.ok ? <SettingsForm settings={settingsRes.data} /> : <p className="text-muted">Тохиргоог ачаалж чадсангүй.</p>}
      </div>
    </DashboardShell>
  );
}
