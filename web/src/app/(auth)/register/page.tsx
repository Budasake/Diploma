import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import RegisterForm from "@/components/auth/RegisterForm";
import { apiGet } from "@/lib/api-server";
import type { Organization } from "@/lib/types";

export const metadata: Metadata = { title: "Бүртгүүлэх · AI Сургалтын Туслах" };

export default function RegisterPage() {
  return (
    <>
      <h1 className="text-2xl font-bold tracking-tight">Бүртгэл үүсгэх</h1>
      <p className="mt-1 mb-6 text-sm text-muted">Оюутан эсвэл багшаар бүртгүүлж, байгууллагаа сонгоно уу.</p>
      <Suspense fallback={<FormSkeleton />}>
        <RegisterWithOrganizations />
      </Suspense>
      <p className="mt-6 text-center text-sm text-muted">
        Бүртгэлтэй юу?{" "}
        <Link href="/login" className="font-medium text-primary-soft-foreground hover:underline">
          Нэвтрэх
        </Link>
      </p>
    </>
  );
}

/** Loads the organization list (public endpoint) and renders the form. */
async function RegisterWithOrganizations() {
  const res = await apiGet<Organization[]>("/api/organizations");
  return <RegisterForm organizations={res.ok ? res.data : null} />;
}

function FormSkeleton() {
  return (
    <div className="space-y-4" aria-busy="true">
      <div className="grid grid-cols-2 gap-3">
        <div className="h-20 animate-pulse rounded-2xl bg-surface-2" />
        <div className="h-20 animate-pulse rounded-2xl bg-surface-2" />
      </div>
      {[0, 1, 2, 3, 4].map((i) => (
        <div key={i} className="h-11 animate-pulse rounded-xl bg-surface-2" />
      ))}
    </div>
  );
}
