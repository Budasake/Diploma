import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { Activity, Building2, ChevronRight, Settings, Users } from "lucide-react";
import { formatNumber } from "@/components/analytics/charts";
import DashboardShell from "@/components/dashboard/DashboardShell";
import { apiGet } from "@/lib/api-server";
import { requireRole } from "@/lib/auth";
import type { Usage } from "@/lib/types";
import { AdminSkeleton } from "@/components/skeletons/PageSkeletons";

export const metadata: Metadata = { title: "Админ самбар · AI Сургалтын Туслах" };

export default function AdminPage() {
  return (
    <Suspense fallback={<AdminSkeleton />}>
      <AdminDashboard />
    </Suspense>
  );
}

async function AdminDashboard() {
  const user = await requireRole("admin");
  const usageRes = await apiGet<Usage>("/api/admin/usage?days=7");
  const u = usageRes.ok ? usageRes.data : null;

  const cards = [
    {
      href: "/admin/users",
      icon: Users,
      title: "Хэрэглэгчид",
      text: u ? `${u.users.student} оюутан · ${u.users.teacher} багш · ${u.users.admin} админ` : "Багш, оюутны бүртгэл, эрх олгох",
    },
    {
      href: "/admin/usage",
      icon: Activity,
      title: "AI ашиглалт",
      text: u
        ? `Өнөөдөр ${u.today.llm_calls}${u.today.limit ? ` / ${u.today.limit}` : ""} AI дуудлага · 7 хоногт ${formatNumber(u.summary.total)} асуулт`
        : "LLM дуудлага, токен, хэмнэлт",
    },
    { href: "/admin/organizations", icon: Building2, title: "Байгууллагууд", text: "Бүртгүүлэхэд сонгох сургууль, компаниуд" },
    { href: "/admin/settings", icon: Settings, title: "Тохиргоо", text: "Өдрийн AI хязгаар, бүртгэл нээлттэй эсэх" },
  ];

  return (
    <DashboardShell user={user}>
      <h1 className="text-3xl font-bold tracking-tight">Админ самбар</h1>
      <p className="mt-2 text-muted">Системийн хэрэглэгч, AI ашиглалт, тохиргоог удирдана.</p>
      {u && u.summary.total > 0 && (
        <p className="mt-6 max-w-2xl rounded-2xl border border-blue-400/30 bg-blue-500/5 px-5 py-4 text-sm">
          Сүүлийн 7 хоногт асуултын{" "}
          <span className="font-semibold text-blue-700">{Math.round((100 * u.summary.without_llm) / u.summary.total)}%</span>-д
          AI дуудалгүйгээр (FAQ, кэш, багшийн баталсан агуулга…) хариулсан.
        </p>
      )}
      <div className="mt-8 grid gap-4 md:grid-cols-2">
        {cards.map(({ href, icon: Icon, title, text }) => (
          <Link key={href} href={href} className="glass flex items-center gap-4 rounded-2xl p-5 transition-colors hover:bg-surface-2/60">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-primary/30 bg-primary-soft text-primary-soft-foreground">
              <Icon className="h-5 w-5" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block font-semibold">{title}</span>
              <span className="block text-sm text-muted">{text}</span>
            </span>
            <ChevronRight className="h-4 w-4 shrink-0 text-muted" />
          </Link>
        ))}
      </div>
    </DashboardShell>
  );
}
