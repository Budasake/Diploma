"use client";

import { useState } from "react";
import Link from "next/link";
import { BookOpen, CheckCircle2, GraduationCap, LoaderCircle, XCircle } from "lucide-react";
import { citationHref, citeHandler } from "@/components/chat/Markdown";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import type { Citation, PracticeQuestion, PracticeResult } from "@/lib/types";

const LETTERS = ["A", "B", "C", "D"];

/**
 * «Өөрийгөө шалгах» — one teacher-approved quiz question about what the answer just
 * cited. The server checks the choice (the page never knows the right answer before).
 * It is a quick self-check: not saved as a quiz attempt.
 */
export default function PracticeCard({
  courseId,
  basePath,
  practice,
  onCite,
}: {
  courseId: number;
  basePath: string;
  practice: PracticeQuestion;
  onCite?: (c: Citation) => void;
}) {
  const [chosen, setChosen] = useState<number | null>(null);
  const [result, setResult] = useState<PracticeResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const checking = chosen !== null && result === null && error === null;

  async function choose(index: number) {
    if (chosen !== null) return;
    setChosen(index);
    setError(null);
    try {
      const res = await fetch(`/api/courses/${courseId}/practice/${practice.id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chosen_index: index }),
      });
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        setChosen(null);
        return;
      }
      setResult((await res.json()) as PracticeResult);
    } catch {
      setError(NETWORK_ERROR);
      setChosen(null);
    }
  }

  function optionClass(i: number) {
    const base =
      "flex w-full min-h-11 items-center gap-3 rounded-xl border px-3 py-2 text-left text-sm transition-colors";
    if (!result) {
      return `${base} border-border bg-surface ${
        chosen === null ? "cursor-pointer hover:border-primary hover:bg-primary-soft" : "cursor-default"
      } ${chosen === i ? "border-primary bg-primary-soft" : ""}`;
    }
    if (i === result.correct_index) return `${base} border-blue-600 bg-blue-500/10 text-blue-800`;
    if (i === chosen) return `${base} border-red-600 bg-red-500/10 text-red-800`;
    return `${base} border-border bg-surface opacity-70`;
  }

  const source: Citation | null = result
    ? { n: 0, material_id: result.material_id, filename: result.filename, page: result.page }
    : null;

  return (
    <section
      aria-labelledby={`practice-${practice.id}`}
      className="max-w-[92%] rounded-2xl border border-primary/25 bg-surface p-4 sm:max-w-[85%]"
    >
      <p className="mb-1 flex items-center gap-1.5 text-xs font-semibold tracking-wide text-primary-soft-foreground uppercase">
        <GraduationCap className="h-4 w-4" aria-hidden="true" />
        Өөрийгөө шалгах
      </p>
      <h3 id={`practice-${practice.id}`} className="font-semibold">
        {practice.question}
      </h3>

      <ul className="mt-3 space-y-2">
        {practice.options.map((option, i) => (
          <li key={i}>
            <button
              type="button"
              onClick={() => choose(i)}
              disabled={chosen !== null}
              aria-pressed={chosen === i}
              className={optionClass(i)}
            >
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-surface-2 text-xs font-bold">
                {LETTERS[i]}
              </span>
              <span className="min-w-0 flex-1">{option}</span>
              {checking && chosen === i && (
                <LoaderCircle className="h-4 w-4 shrink-0 animate-spin motion-reduce:animate-none" aria-hidden="true" />
              )}
              {result && i === result.correct_index && (
                <CheckCircle2 className="h-5 w-5 shrink-0 text-blue-700" aria-label="Зөв хариулт" />
              )}
              {result && i === chosen && !result.correct && (
                <XCircle className="h-5 w-5 shrink-0 text-red-700" aria-label="Таны сонголт" />
              )}
            </button>
          </li>
        ))}
      </ul>

      {error && (
        <p role="alert" className="mt-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {result && source && (
        <div role="status" className="mt-3 space-y-2 text-sm">
          <p className={`font-semibold ${result.correct ? "text-blue-800" : "text-red-800"}`}>
            {result.correct ? "Зөв! Сайн байна." : `Буруу. Зөв хариулт: ${LETTERS[result.correct_index]}.`}
          </p>
          {result.explanation && <p className="text-muted">{result.explanation}</p>}
          <Link
            href={citationHref(basePath, source)}
            onClick={citeHandler(source, onCite)}
            className="inline-flex max-w-full items-center gap-1.5 rounded-lg border border-border px-2 py-1 text-xs text-muted transition-colors hover:border-primary/40 hover:text-foreground"
          >
            <BookOpen className="h-3 w-3 shrink-0" aria-hidden="true" />
            <span className="truncate">{source.filename}</span>
            {source.page && <span className="shrink-0">· {source.page}-р хуудас</span>}
          </Link>
        </div>
      )}
    </section>
  );
}
