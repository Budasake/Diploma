import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, Home, LayoutDashboard, SearchX, Sparkles } from "lucide-react";
import { getCurrentUser } from "@/lib/auth";
import { roleHome } from "@/lib/types";

export const metadata: Metadata = { title: "Хуудас олдсонгүй · AI Сургалтын Туслах" };

/**
 * The 404 page: unknown URLs and every `notFound()` call (e.g. a course the user
 * is not enrolled in) land here. Server Component only — Next.js ships this file
 * with every route, so it stays light.
 */
export default function NotFound() {
  return (
    <div className="relative isolate flex min-h-screen flex-col items-center justify-center overflow-hidden px-4 py-12">
      <div aria-hidden="true" className="bg-grid absolute inset-0 -z-10" />
      <div
        aria-hidden="true"
        className="animate-float absolute -top-32 left-1/2 -z-10 h-[420px] w-[620px] -translate-x-1/2 rounded-full bg-sky-300/40 blur-[120px]"
      />

      <Link href="/" className="mb-10 flex items-center gap-2 font-semibold">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-gradient shadow-lg shadow-blue-600/20">
          <Sparkles className="h-4 w-4 text-white" aria-hidden="true" />
        </span>
        AI Туслах
      </Link>

      <div className="glass animate-fade-in w-full max-w-lg rounded-3xl p-8 text-center shadow-2xl sm:p-10">
        <div className="relative mx-auto flex h-24 w-24 items-center justify-center">
          <span
            aria-hidden="true"
            className="absolute inset-0 animate-ping rounded-3xl bg-primary-soft opacity-60 [animation-duration:2.5s]"
          />
          <span className="relative flex h-20 w-20 animate-bounce items-center justify-center rounded-3xl bg-brand-gradient text-white shadow-lg shadow-blue-600/25 [animation-duration:2.4s]">
            <SearchX className="h-9 w-9" aria-hidden="true" />
          </span>
        </div>

        <p className="text-gradient mt-6 font-display text-6xl font-extrabold tracking-tight">404</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight">Хуудас олдсонгүй</h1>
        <p className="mx-auto mt-3 max-w-sm text-muted">
          Таны хайсан хуудас байхгүй, устгагдсан эсвэл танд нээлттэй биш байна. Холбоосоо шалгаад дахин оролдоно уу.
        </p>

        <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Suspense fallback={<HomeLink primary />}>
            <DashboardLink />
          </Suspense>
        </div>
      </div>

      <p className="mt-6 flex items-center gap-1.5 text-sm text-muted">
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        Эсвэл хөтчийн «Буцах» товчийг дарна уу.
      </p>
    </div>
  );
}

/** Logged in → «Миний самбар» (role dashboard) + home; otherwise just home. */
async function DashboardLink() {
  const user = await getCurrentUser();
  if (!user) return <HomeLink primary />;
  return (
    <>
      <Link
        href={roleHome[user.role]}
        className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-foreground hover:bg-primary-hover"
      >
        <LayoutDashboard className="h-4 w-4" aria-hidden="true" /> Миний самбар руу
      </Link>
      <HomeLink />
    </>
  );
}

function HomeLink({ primary = false }: { primary?: boolean }) {
  return (
    <Link
      href="/"
      className={
        primary
          ? "inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-foreground hover:bg-primary-hover"
          : "inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-border bg-surface px-5 text-sm font-semibold hover:bg-surface-2"
      }
    >
      <Home className="h-4 w-4" aria-hidden="true" /> Нүүр хуудас
    </Link>
  );
}
