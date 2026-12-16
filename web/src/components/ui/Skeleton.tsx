import { Sparkles } from "lucide-react";

/**
 * Loading building blocks shared by every page.
 * - `Skeleton`: one grey-blue block that gently pulses (stand-in for text, a card, a button).
 * - `LoadingMark`: the logo with a spinning ring, for loads where the layout is unknown.
 * Both stop moving for users who ask for less motion (`prefers-reduced-motion`).
 */
export function Skeleton({ className = "", style }: { className?: string; style?: React.CSSProperties }) {
  return (
    <div
      aria-hidden="true"
      style={style}
      className={`animate-pulse rounded-lg bg-border motion-reduce:animate-none ${className}`}
    />
  );
}

/** A few lines of "text". The last line is shorter, like a real paragraph. */
export function SkeletonText({ lines = 3, className = "" }: { lines?: number; className?: string }) {
  return (
    <div aria-hidden="true" className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }, (_, i) => (
        <Skeleton key={i} className={`h-3 ${i === lines - 1 ? "w-2/3" : "w-full"}`} />
      ))}
    </div>
  );
}

/** Screen-reader text for a loading region (sighted users see the skeleton). */
export function LoadingLabel({ text = "Ачаалж байна…" }: { text?: string }) {
  return <span className="sr-only">{text}</span>;
}

/** Logo inside a spinning ring + label. Used by `loading.tsx` files. */
export function LoadingMark({ label = "Ачаалж байна…" }: { label?: string }) {
  return (
    <div role="status" aria-live="polite" className="flex flex-col items-center gap-4">
      <span className="relative flex h-16 w-16 items-center justify-center">
        <span
          aria-hidden="true"
          className="absolute inset-0 animate-spin rounded-full border-[3px] border-primary-soft border-t-primary motion-reduce:animate-none"
        />
        <span className="flex h-10 w-10 animate-pulse items-center justify-center rounded-xl bg-brand-gradient shadow-lg shadow-blue-600/20 motion-reduce:animate-none">
          <Sparkles className="h-5 w-5 text-white" aria-hidden="true" />
        </span>
      </span>
      <span className="text-sm font-medium text-muted">{label}</span>
    </div>
  );
}
