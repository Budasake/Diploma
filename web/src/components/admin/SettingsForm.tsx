"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { LoaderCircle } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import type { SystemSettings } from "@/lib/types";

/** Admin: daily LLM limit and whether students may register themselves. */
export default function SettingsForm({ settings }: { settings: SystemSettings }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const res = await fetch("/api/admin/settings", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          daily_llm_limit: Number(data.get("daily_llm_limit")),
          registration_open: data.get("registration_open") === "on",
        }),
      });
      if (!res.ok) setError(await errorMessageFrom(res));
      else {
        setSaved(true);
        router.refresh();
      }
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="glass max-w-2xl space-y-6 rounded-2xl p-6">
      <label className="block">
        <span className="font-medium">Өдрийн AI дуудлагын хязгаар</span>
        <span className="mt-1 block text-sm text-muted">
          Бүх хичээлийн нийлбэрээр өдөрт хэдэн удаа Gemini-г дуудаж болох вэ (чатын AI хариулт + ноорог үүсгэлт + лабораторийн AI шалгалт). Хязгаарт
          хүрэхэд чат «өнөөдрийн хязгаар дууссан» гэж хэлнэ, FAQ болон багшийн баталсан агуулга үргэлжлэн ажиллана.
          0 = хязгааргүй.
        </span>
        <input
          name="daily_llm_limit"
          type="number"
          min={0}
          max={100000}
          required
          defaultValue={settings.daily_llm_limit}
          className="mt-3 w-40 rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/30"
        />
      </label>
      <label className="flex cursor-pointer items-start gap-3">
        <input name="registration_open" type="checkbox" defaultChecked={settings.registration_open} className="mt-1 accent-blue-600" />
        <span>
          <span className="block font-medium">Оюутан өөрөө бүртгүүлэх боломжтой</span>
          <span className="block text-sm text-muted">Унтраавал шинэ хэрэглэгчийг зөвхөн админ нэмнэ.</span>
        </span>
      </label>
      {error && <FormAlert message={error} />}
      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={busy}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-gradient px-5 py-2 text-sm font-medium text-white disabled:opacity-60"
        >
          {busy && <LoaderCircle className="h-4 w-4 animate-spin" />} Хадгалах
        </button>
        {saved && <span className="text-sm text-blue-700">Хадгалагдлаа.</span>}
      </div>
    </form>
  );
}
