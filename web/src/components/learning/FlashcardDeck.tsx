"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CheckCircle2, Layers, LoaderCircle, RotateCcw } from "lucide-react";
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
  const [boxes, setBoxes] = useState<number[]>(initial.boxes); // cards per Leitner box 1…5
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
      setBoxes(data.boxes);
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
      setBoxes((b) => {
        const next = [...b];
        if (card.box) next[card.box - 1] -= 1;
        next[box - 1] += 1;
        return next;
      });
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
  const nextBox = Math.min(5, (card?.box ?? 1) + 1);

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
      <section aria-label="Карт давтах" className="min-w-0 space-y-5">
        {topics.length > 0 && (
          <div className="flex flex-wrap gap-2" role="group" aria-label="Сэдэв">
            {[{ id: null, title: "Бүх хичээл" } as { id: number | null; title: string }, ...topics].map((t) => (
              <button
                key={t.id ?? "all"}
                type="button"
                aria-pressed={topic === t.id}
                onClick={() => {
                  setTopic(t.id);
                  load(t.id);
                }}
                className={`rounded-full border px-3.5 py-1.5 text-sm ${
                  topic === t.id ? "border-primary bg-primary-soft font-semibold text-primary-soft-foreground" : "border-border bg-surface hover:bg-surface-2"
                }`}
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
          <div className="glass rounded-3xl p-10 text-center">
            <CheckCircle2 className="mx-auto h-12 w-12 text-primary" />
            <p className="mt-3 text-lg font-bold">Одоохондоо давтах карт алга</p>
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
              className="mt-5 inline-flex items-center gap-2 rounded-xl border border-border bg-surface px-4 py-2 text-sm hover:bg-surface-2"
            >
              <RotateCcw className="h-4 w-4" /> Шалгах
            </button>
          </div>
        ) : (
          <>
            <div className="flex items-center gap-3">
              <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-2">
                <div
                  className="h-full rounded-full bg-primary transition-[width]"
                  style={{ width: `${(100 * (done.known + done.again)) / (done.known + done.again + queue.length)}%` }}
                />
              </div>
              <span className="inline-flex items-center gap-1.5 text-sm whitespace-nowrap text-muted">
                <Layers className="h-4 w-4" /> Үлдсэн <strong className="text-foreground">{queue.length}</strong>
              </span>
            </div>
            <button
              type="button"
              onClick={() => setFlipped((f) => !f)}
              aria-label={flipped ? "Нэр томьёо харах" : "Тайлбар харах"}
              className="glass relative flex min-h-80 w-full flex-col items-center justify-center gap-3 rounded-3xl p-10 text-center transition-colors hover:border-primary/40"
            >
              <span className="absolute top-5 left-6 rounded-full bg-primary-soft px-2.5 py-1 text-xs font-semibold text-primary-soft-foreground">
                {card.box ? `${card.box}-р хайрцаг` : "Шинэ карт"}
              </span>
              {flipped ? (
                <>
                  <span className="text-sm font-semibold text-muted">{card.term}</span>
                  <span className="max-w-xl text-xl leading-relaxed font-medium break-words">{card.definition}</span>
                </>
              ) : (
                <>
                  <span className="font-display text-3xl font-extrabold break-words">{card.term}</span>
                  <span className="text-sm text-muted">Дарж тайлбарыг харна уу</span>
                </>
              )}
            </button>
            {flipped && (
              <Link
                href={`/student/courses/${courseId}/materials/${card.material_id}${card.page ? `?page=${card.page}` : ""}`}
                className="block text-center text-sm font-semibold text-primary hover:underline"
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
                className="flex flex-col items-center gap-0.5 rounded-2xl border-2 border-amber-200 bg-amber-50 py-3.5 hover:bg-amber-100 disabled:opacity-40"
              >
                <span className="font-bold text-amber-800">Мэдэхгүй</span>
                <span className="text-xs text-muted">Энэ удаад дахин гарна</span>
              </button>
              <button
                type="button"
                onClick={() => answer(true)}
                disabled={busy || !flipped}
                className="flex flex-col items-center gap-0.5 rounded-2xl bg-primary py-3.5 text-white hover:bg-primary-hover disabled:opacity-40"
              >
                <span className="font-bold">Мэднэ</span>
                <span className="text-xs text-white/90">{INTERVAL_DAYS[nextBox]} хоногийн дараа дахин</span>
              </button>
            </div>
            {!flipped && <p className="text-center text-xs text-muted">Эхлээд картыг эргүүлж тайлбартай нь тулгана уу.</p>}
          </>
        )}
      </section>

      <aside aria-labelledby="boxes" className="glass h-fit rounded-2xl p-5">
        <h2 id="boxes" className="text-lg font-extrabold">Миний хайрцагнууд</h2>
        <p className="mt-1 text-sm text-muted">Мэдсэн карт дараагийн хайрцаг руу шилжиж, улам ховор давтагдана.</p>
        <div
          className="mt-4 grid h-36 grid-cols-5 items-end gap-2"
          role="img"
          aria-label={boxes.map((n, i) => `${i + 1}-р хайрцаг: ${n}`).join(", ")}
        >
          {boxes.map((n, i) => (
            <div key={i} className="flex h-full flex-col items-center justify-end gap-1.5">
              <span className="text-xs font-bold">{n}</span>
              <span
                className={`w-full rounded-t-lg rounded-b ${BOX_COLORS[i]}`}
                style={{ height: `${Math.max(6, (100 * n) / Math.max(1, ...boxes))}%` }}
              />
            </div>
          ))}
        </div>
        <div className="mt-1.5 grid grid-cols-5 gap-2 text-center text-[11px] text-muted">
          <span>Өнөөдөр</span>
          <span>1 хоног</span>
          <span>3 хоног</span>
          <span>7 хоног</span>
          <span>16 хоног</span>
        </div>
        <p className="mt-4 rounded-xl bg-primary-soft px-4 py-3 text-sm text-primary-soft-foreground">
          <strong>{boxes[3] + boxes[4]}</strong> / {deck?.total ?? 0} нэр томьёо цээжилсэн (4–5-р хайрцаг)
        </p>
      </aside>
    </div>
  );
}

// Same waits as the server (backend/app/learning/flashcards.py INTERVAL_DAYS).
const INTERVAL_DAYS: Record<number, number> = { 1: 0, 2: 1, 3: 3, 4: 7, 5: 16 };
const BOX_COLORS = ["bg-sky-200", "bg-sky-300", "bg-blue-400", "bg-primary", "bg-blue-900"];
