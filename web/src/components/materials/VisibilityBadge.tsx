import { CalendarClock, Eye, EyeOff } from "lucide-react";
import { formatDateTime } from "@/lib/format";
import { visibilityOf, type Material } from "@/lib/types";

/** Whether students can see a file: hidden, scheduled (with its unlock time) or visible. */
export default function VisibilityBadge({
  material,
}: {
  material: Pick<Material, "published_at" | "visible_now">;
}) {
  const visibility = visibilityOf(material);
  if (visibility === "hidden") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-slate-500/10 px-2.5 py-0.5 text-xs font-medium text-slate-700">
        <EyeOff className="h-3.5 w-3.5" aria-hidden="true" />
        Нууц
      </span>
    );
  }
  if (visibility === "scheduled") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 px-2.5 py-0.5 text-xs font-medium text-amber-800">
        <CalendarClock className="h-3.5 w-3.5" aria-hidden="true" />
        {formatDateTime(material.published_at!)}-д нээгдэнэ
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2.5 py-0.5 text-xs font-medium text-primary-soft-foreground">
      <Eye className="h-3.5 w-3.5" aria-hidden="true" />
      Оюутанд харагдана
    </span>
  );
}
