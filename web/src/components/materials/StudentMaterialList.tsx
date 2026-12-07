import Link from "next/link";
import { ChevronRight, FileText, Lock } from "lucide-react";
import { formatDateTime, formatSize } from "@/lib/format";
import type { Material } from "@/lib/types";

/**
 * Read-only list of a course's materials, for students. Files the teacher has
 * scheduled for later are shown locked, with the time they open.
 */
export default function StudentMaterialList({ materials }: { materials: Material[] }) {
  if (materials.length === 0) {
    return (
      <div className="glass flex flex-col items-center rounded-2xl px-6 py-10 text-center">
        <FileText className="h-8 w-8 text-muted" aria-hidden="true" />
        <p className="mt-3 font-medium">Багш одоогоор материал нийтлээгүй байна</p>
        <p className="mt-1 text-sm text-muted">Нийтэлмэгц энд гарч ирнэ.</p>
      </div>
    );
  }

  const open = materials.filter((m) => m.visible_now);
  const locked = materials
    .filter((m) => !m.visible_now)
    .sort((a, b) => (a.published_at ?? "").localeCompare(b.published_at ?? ""));

  return (
    <ul className="glass divide-y divide-border overflow-hidden rounded-2xl">
      {open.map((m) => (
        <li key={m.id}>
          <Link
            href={`/student/courses/${m.course_id}/materials/${m.id}`}
            className="flex cursor-pointer items-center gap-3 px-4 py-3 transition-colors hover:bg-surface-2/60 sm:px-5"
          >
            <FileText className="h-5 w-5 shrink-0 text-primary-soft-foreground" aria-hidden="true" />
            <span className="min-w-0 flex-1">
              <span className="block truncate font-medium">{m.filename}</span>
              <span className="block text-xs text-muted">
                {m.file_type.toUpperCase()} · {formatSize(m.size_bytes)}
                {m.page_count != null && ` · ${m.page_count} хуудас`}
              </span>
            </span>
            <ChevronRight className="h-4 w-4 shrink-0 text-muted" aria-hidden="true" />
          </Link>
        </li>
      ))}
      {locked.map((m) => (
        <li key={m.id} className="flex items-center gap-3 bg-surface-2/40 px-4 py-3 sm:px-5">
          <Lock className="h-5 w-5 shrink-0 text-muted" aria-hidden="true" />
          <span className="min-w-0 flex-1">
            <span className="block truncate font-medium text-muted">{m.filename}</span>
            <span className="block text-xs text-amber-800">
              {m.published_at ? `${formatDateTime(m.published_at)}-д нээгдэнэ` : "Удахгүй нээгдэнэ"}
            </span>
          </span>
          <span className="sr-only">Түгжээтэй</span>
        </li>
      ))}
    </ul>
  );
}
