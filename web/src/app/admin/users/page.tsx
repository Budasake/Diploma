import { Suspense } from "react";
import type { Metadata } from "next";
import BackLink from "@/components/courses/BackLink";
import DashboardShell, { DashboardSkeleton } from "@/components/dashboard/DashboardShell";
import UsersManager from "@/components/admin/UsersManager";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { AdminUser } from "@/lib/types";

export const metadata: Metadata = { title: "Хэрэглэгчид · AI Сургалтын Туслах" };

export default function AdminUsersPage() {
  return (
    <Suspense fallback={<DashboardSkeleton />}>
      <AdminUsers />
    </Suspense>
  );
}

async function AdminUsers() {
  const user = await requireRole("admin");
  const usersRes = await apiGet<AdminUser[]>("/api/admin/users");

  return (
    <DashboardShell user={user}>
      <BackLink href="/admin" label="Админ самбар" />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Хэрэглэгчид</h1>
      <p className="mt-2 max-w-3xl text-muted">Багш, админы бүртгэл үүсгэх, эрх өөрчлөх, идэвхгүй болгох. Идэвхгүй хэрэглэгч нэвтэрч чадахгүй.</p>
      <div className="mt-8">
        <UsersManager users={usersRes.ok ? usersRes.data : []} meId={user.id} />
      </div>
    </DashboardShell>
  );
}
