"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Check, Layers, LoaderCircle, RotateCcw, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import type { Flashcard, Flashcards, Topic } from "@/lib/types";

/**
 * Student flashcards (Leitner): the term first, flip for the definition, then
 * «Мэднэ» (next box, comes back later) or «Мэдэхгүй» (box 1, repeated in this session).
 */
export default function FlashcardDeck({
  courseId,
  topics,
  initial,
}: {
  courseId: number;
  topics: Topic[];
  initial: Flashcards; // whole-course deck, loaded by the page on the server
}) {
  const router = useRouter();
  const [topic, setTopic] = useState<number | null>(null);
  const [deck, setDeck] = useState<Flashcards | null>(initial);
  const [queue, setQueue] = useState<Flashcard[]>(initial.cards);
  const [flipped, setFlipped] = useState(false);
  const [done, setDone] = useState({ known: 0, again: 0 });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load(topicId: number | null) {
    setBusy(true);
    setError(null);
    try {
      const params = topicId === null ? "" : `?topic_id=${topicId}`;
      const res = await fetch(`/api/courses/${courseId}/flashcards${params}`, { cache: "no-store" });
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return;
      }
      const data = (await res.json()) as Flashcards;
      setDeck(data);
      setQueue(data.cards);
      setFlipped(false);
      setDone({ known: 0, again: 0 });
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(false);
    }
  }

  async function answer(known: boolean) {
    const card = queue[0];
    if (!card) return;
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(`/api/courses/${courseId}/flashcards/${card.term_id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ known }),
      });
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return;
      }
      const { box } = (await res.json()) as { box: number };
      // Unknown cards go to the back of the queue and come round again this session.
      setQueue((q) => (known ? q.slice(1) : [...q.slice(1), { ...card, box }]));
      setDone((d) => (known ? { ...d, known: d.known + 1 } : { ...d, again: d.again + 1 }));
      setFlipped(false);
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(false);
    }
  }

  const card = queue[0];

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      {topics.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {[{ id: null, title: "Бүх хичээл" } as { id: number | null; title: string }, ...topics].map((t) => (
            <button
              key={t.id ?? "all"}
              type="button"
              onClick={() => {
                setTopic(t.id);
                load(t.id);
              }}
              className={`rounded-xl border px-3 py-1.5 text-sm ${topic === t.id ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-2"}`}
            >
              {t.title}
            </button>
          ))}
        </div>
      )}

      {error && <FormAlert message={error} />}

      {deck === null ? (
        <p className="flex justify-center py-10 text-muted">
          <LoaderCircle className="h-5 w-5 animate-spin" />
        </p>
      ) : deck.total === 0 ? (
        <p className="glass rounded-2xl p-6 text-center text-sm text-muted">Багш нэр томьёо баталгаажуулаагүй байна.</p>
      ) : !card ? (
        <div className="glass rounded-2xl p-8 text-center">
          <p className="text-4xl">🎉</p>
          <p className="mt-3 text-lg font-semibold">Одоохондоо давтах карт алга</p>
          <p className="mt-1 text-sm text-muted">
            {done.known + done.again > 0
              ? `Энэ удаа ${done.known} картыг мэдсэн. Мэдсэн картууд хэдэн өдрийн дараа дахин гарч ирнэ.`
              : "Бүх картаа давтсан байна. Дараа дахин ороорой."}
          </p>
          <button
            type="button"
            onClick={() => {
              load(topic);
              router.refresh();
            }}
            className="mt-5 inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm hover:bg-surface-2"
          >
            <RotateCcw className="h-4 w-4" /> Шалгах
          </button>
        </div>
      ) : (
        <>
          <div className="flex items-center justify-between text-sm text-muted">
            <span className="inline-flex items-center gap-1.5">
              <Layers className="h-4 w-4" /> Үлдсэн {queue.length}
            </span>
            <span>
              {card.box ? `${card.box}-р хайрцаг` : "Шинэ карт"} · Мэдсэн {done.known}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setFlipped((f) => !f)}
            aria-label={flipped ? "Нэр томьёо харах" : "Тайлбар харах"}
            className="glass flex min-h-64 w-full flex-col items-center justify-center rounded-3xl p-8 text-center transition-colors hover:bg-surface-2/40"
          >
            {flipped ? (
              <>
                <span className="text-sm text-muted">{card.term}</span>
                <span className="mt-3 text-lg leading-relaxed break-words">{card.definition}</span>
              </>
            ) : (
              <>
                <span className="text-2xl font-semibold break-words">{card.term}</span>
                <span className="mt-4 text-sm text-muted">Дарж тайлбарыг харна уу</span>
              </>
            )}
          </button>
          {flipped && (
            <Link
              href={`/student/courses/${courseId}/materials/${card.material_id}${card.page ? `?page=${card.page}` : ""}`}
              className="block text-center text-xs text-primary-soft-foreground hover:underline"
            >
              {card.filename}
              {card.page ? `, ${card.page}-р хуудас` : ""} →
            </Link>
          )}
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => answer(false)}
              disabled={busy || !flipped}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-red-400/30 py-3 text-sm text-red-300 hover:bg-red-500/10 disabled:opacity-40"
            >
              <X className="h-4 w-4" /> Мэдэхгүй
            </button>
            <button
              type="button"
              onClick={() => answer(true)}
              disabled={busy || !flipped}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-emerald-400/30 py-3 text-sm text-emerald-300 hover:bg-emerald-500/10 disabled:opacity-40"
            >
              <Check className="h-4 w-4" /> Мэднэ
            </button>
          </div>
          {!flipped && <p className="text-center text-xs text-muted">Эхлээд картыг эргүүлж тайлбартай нь тулгана уу.</p>}
        </>
      )}
    </div>
  );
}
