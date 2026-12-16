import { Skeleton } from "@/components/ui/Skeleton";

/** Login / register card while the page loads (sits inside the auth layout's card). */
export default function Loading() {
  return (
    <div className="space-y-4" role="status" aria-busy="true">
      <span className="sr-only">Ачаалж байна…</span>
      <Skeleton className="h-7 w-48" />
      <Skeleton className="h-4 w-64 max-w-full" />
      {[0, 1, 2].map((i) => (
        <Skeleton key={i} className="h-11 w-full rounded-xl" />
      ))}
      <Skeleton className="h-11 w-full rounded-xl" />
    </div>
  );
}
