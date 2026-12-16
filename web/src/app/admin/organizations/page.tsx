import { Suspense } from "react";
import type { Metadata } from "next";
import BackLink from "@/components/courses/BackLink";
import DashboardShell from "@/components/dashboard/DashboardShell";
import OrganizationsManager from "@/components/admin/OrganizationsManager";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { AdminOrganization } from "@/lib/types";
import { AdminSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Байгууллагууд · AI Сургалтын Туслах" };

export default function AdminOrganizationsPage() {
  return (
    <Suspense fallback={<AdminSkeleton />}>
      <AdminOrganizations />
    </Suspense>
  );
}

async function AdminOrganizations() {
  const user = await requireRole("admin");
  const res = await apiGet<AdminOrganization[]>("/api/admin/organizations");

  return (
    <DashboardShell user={user}>
      <BackLink href="/admin" label="Админ самбар" />
      <h1 className="mt-4 text-3xl font-bold tracking-tight">Байгууллагууд</h1>
      <p className="mt-2 max-w-3xl text-muted">
        Оюутан, багш бүртгүүлэхдээ эндээс сургууль эсвэл байгууллагаа сонгоно. Хэрэглэгчтэй байгууллагыг устгахын оронд
        нууж болно — одоогийн хэрэглэгчид нь хэвээр үлдэнэ.
      </p>
      <div className="mt-8">
        <OrganizationsManager organizations={res.ok ? res.data : []} />
      </div>
    </DashboardShell>
  );
}
