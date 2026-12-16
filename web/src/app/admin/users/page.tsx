import { Suspense } from "react";
import type { Metadata } from "next";
import BackLink from "@/components/courses/BackLink";
import DashboardShell from "@/components/dashboard/DashboardShell";
import UsersManager from "@/components/admin/UsersManager";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { AdminOrganization, AdminUser } from "@/lib/types";
import { AdminSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Хэрэглэгчид · AI Сургалтын Туслах" };

export default function AdminUsersPage() {
  return (
    <Suspense fallback={<AdminSkeleton />}>
      <AdminUsers />
    </Suspense>
  );
}

async function AdminUsers() {
  const user = await requireRole("admin");
  const [usersRes, orgsRes] = await Promise.all([
    apiGet<AdminUser[]>("/api/admin/users"),
    apiGet<AdminOrganization[]>("/api/admin/organizations"),
  ]);

  return (
    <DashboardShell user={user}>
      <BackLink href="/admin" label="Админ самбар" />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Хэрэглэгчид</h1>
      <p className="mt-2 max-w-3xl text-muted">Хэрэглэгч хайх, админы бүртгэл үүсгэх, эрх болон байгууллага өөрчлөх, идэвхгүй болгох. Идэвхгүй хэрэглэгч нэвтэрч чадахгүй.</p>
      <div className="mt-8">
        <UsersManager
          users={usersRes.ok ? usersRes.data : []}
          organizations={orgsRes.ok ? orgsRes.data : []}
          meId={user.id}
        />
      </div>
    </DashboardShell>
  );
}
