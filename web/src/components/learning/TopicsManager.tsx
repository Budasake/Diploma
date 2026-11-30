"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ArrowDown, ArrowUp, Check, LoaderCircle, Pencil, Plus, Trash2, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import type { Topic } from "@/lib/types";

const inputClass =
  "w-full min-w-0 rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/30";

/** Teacher: create / rename / reorder / delete the course's topics. */
export default function TopicsManager({ courseId, topics }: { courseId: number; topics: Topic[] }) {
  const router = useRouter();
  const url = `/api/courses/${courseId}/topics`;
  const [busy, setBusy] = useState<string | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function run(key: string, input: string, init: RequestInit): Promise<boolean> {
    setBusy(key);
    setError(null);
    try {
      const res = await fetch(input, init);
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return false;
      }
      router.refresh();
      return true;
    } catch {
      setError(NETWORK_ERROR);
      return false;
    } finally {
      setBusy(null);
    }
  }

  const json = (method: string, body: object): RequestInit => ({
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const title = String(new FormData(form).get("title") ?? "").trim();
    if (title && (await run("add", url, json("POST", { title })))) form.reset();
  }

  async function rename(e: FormEvent<HTMLFormElement>, topic: Topic) {
    e.preventDefault();
    const title = String(new FormData(e.currentTarget).get("title") ?? "").trim();
    if (title && (await run(`edit-${topic.id}`, `${url}/${topic.id}`, json("PATCH", { title })))) setEditing(null);
  }

  /** Swap positions with the neighbour (positions are renumbered 0, 1, 2 … on the way). */
  async function move(index: number, delta: -1 | 1) {
    const order = [...topics];
    const [item] = order.splice(index, 1);
    order.splice(index + delta, 0, item);
    setBusy(`move-${item.id}`);
    setError(null);
    try {
      await Promise.all(order.map((t, i) => fetch(`${url}/${t.id}`, json("PATCH", { position: i }))));
      router.refresh();
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(null);
    }
  }

  async function remove(topic: Topic) {
    if (!confirm(`«${topic.title}» сэдвийг устгах уу? Материалууд устахгүй, зөвхөн сэдэвгүй болно.`)) return;
    await run(`delete-${topic.id}`, `${url}/${topic.id}`, { method: "DELETE" });
  }

  return (
    <div className="space-y-3">
      {topics.length > 0 && (
        <ul className="glass divide-y divide-border overflow-hidden rounded-2xl">
          {topics.map((t, i) =>
            editing === t.id ? (
              <li key={t.id} className="p-2">
                <form onSubmit={(e) => rename(e, t)} className="flex gap-1">
                  <input name="title" defaultValue={t.title} required maxLength={200} className={inputClass} autoFocus />
                  <button type="submit" aria-label="Хадгалах" className="rounded-lg p-2 text-emerald-300 hover:bg-emerald-500/10">
                    {busy === `edit-${t.id}` ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                  </button>
                  <button type="button" onClick={() => setEditing(null)} aria-label="Болих" className="rounded-lg p-2 text-muted hover:bg-surface-2">
                    <X className="h-4 w-4" />
                  </button>
                </form>
              </li>
            ) : (
              <li key={t.id} className="flex items-center gap-1 py-1.5 pr-1.5 pl-4 text-sm">
                <span className="min-w-0 flex-1 truncate">{t.title}</span>
                <SmallButton label="Дээш" disabled={i === 0 || busy !== null} onClick={() => move(i, -1)}>
                  <ArrowUp className="h-3.5 w-3.5" />
                </SmallButton>
                <SmallButton label="Доош" disabled={i === topics.length - 1 || busy !== null} onClick={() => move(i, 1)}>
                  <ArrowDown className="h-3.5 w-3.5" />
                </SmallButton>
                <SmallButton label="Нэр өөрчлөх" onClick={() => setEditing(t.id)}>
                  <Pencil className="h-3.5 w-3.5" />
                </SmallButton>
                <SmallButton label="Устгах" disabled={busy !== null} onClick={() => remove(t)} danger>
                  <Trash2 className="h-3.5 w-3.5" />
                </SmallButton>
              </li>
            ),
          )}
        </ul>
      )}
      <form onSubmit={add} className="flex gap-2">
        <input name="title" placeholder="Шинэ сэдэв, ж.нь «1-р долоо хоног»" maxLength={200} required className={inputClass} />
        <button
          type="submit"
          disabled={busy !== null}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-border px-3 py-2 text-sm hover:bg-surface-2 disabled:opacity-60"
        >
          {busy === "add" ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />} Нэмэх
        </button>
      </form>
      {error && <FormAlert message={error} />}
    </div>
  );
}

function SmallButton({
  label,
  danger,
  children,
  ...props
}: { label: string; danger?: boolean; children: React.ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={`rounded-lg p-1.5 text-muted disabled:opacity-30 ${
        danger ? "hover:bg-red-500/10 hover:text-red-300" : "hover:bg-surface-2 hover:text-foreground"
      }`}
      {...props}
    >
      {children}
    </button>
  );
}
