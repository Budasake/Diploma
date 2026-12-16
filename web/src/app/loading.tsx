import { LoadingMark } from "@/components/ui/Skeleton";

/**
 * Instant loading state for any route segment that has no skeleton of its own
 * (e.g. the landing page or a route not prefetched yet). Protected pages show their
 * own page-shaped skeleton from <Suspense> right after this.
 */
export default function Loading() {
  return (
    <div className="flex min-h-screen flex-1 items-center justify-center px-4">
      <LoadingMark />
    </div>
  );
}
