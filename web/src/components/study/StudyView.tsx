"use client";

import { useState } from "react";
import Link from "next/link";
import { BookOpen, FileText, Search } from "lucide-react";
import type { Study } from "@/lib/types";

/** Student view of approved summaries (per material) and the course glossary (with a filter). */
export default function StudyView({ courseId, study }: { courseId: number; study: Study }) {
  const [filter, setFilter] = useState("");
  const base = `/student/courses/${courseId}/materials`;

  if (study.summaries.length === 0 && study.glossary.length === 0) {
    return (
      <p className="glass rounded-2xl p-6 text-center text-sm text-muted">
        Багш одоогоор хураангуй, нэр томьёо баталгаажуулаагүй байна.
      </p>
    );
  }

  const q = filter.trim().toLowerCase();
  const terms = q
    ? study.glossary.filter((t) => t.term.toLowerCase().includes(q) || t.definition.toLowerCase().includes(q))
    : study.glossary;

  return (
    <div className="grid gap-8 lg:grid-cols-[1fr_24rem]">
      <section className="min-w-0 space-y-4">
        <h2 className="text-lg font-semibold">
          Хураангуй <span className="text-muted">({study.summaries.length})</span>
        </h2>
        {study.summaries.length === 0 && <p className="text-sm text-muted">Хураангуй алга.</p>}
        {study.summaries.map((s) => (
          <article key={s.material_id} className="glass rounded-2xl p-5">
            <Link href={`${base}/${s.material_id}`} className="flex min-w-0 items-center gap-2 font-medium hover:underline">
              <FileText className="h-4 w-4 shrink-0 text-primary-soft-foreground" />
              <span className="truncate">{s.filename}</span>
            </Link>
            <p className="mt-3 text-sm leading-relaxed break-words whitespace-pre-line text-muted">{s.content}</p>
          </article>
        ))}
      </section>

      <section className="min-w-0">
        <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold">
          <BookOpen className="h-5 w-5 text-primary-soft-foreground" /> Нэр томьёо{" "}
          <span className="text-muted">({study.glossary.length})</span>
        </h2>
        {study.glossary.length > 0 && (
          <label className="relative mb-3 block">
            <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-muted" />
            <input
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Хайх…"
              className="w-full rounded-xl border border-border bg-surface py-2 pr-3 pl-9 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/30"
            />
          </label>
        )}
        <dl className="glass divide-y divide-border overflow-hidden rounded-2xl">
          {terms.map((t) => (
            <div key={t.id} className="px-4 py-3">
              <dt className="font-medium break-words">{t.term}</dt>
              <dd className="mt-1 text-sm break-words text-muted">{t.definition}</dd>
              <Link
                href={`${base}/${t.material_id}${t.page ? `?page=${t.page}` : ""}`}
                className="mt-1 inline-block text-xs text-primary-soft-foreground hover:underline"
              >
                {t.filename}
                {t.page ? `, ${t.page}-р хуудас` : ""}
              </Link>
            </div>
          ))}
          {terms.length === 0 && <p className="px-4 py-3 text-sm text-muted">Олдсонгүй.</p>}
        </dl>
      </section>
    </div>
  );
}
