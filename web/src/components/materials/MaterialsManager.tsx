"use client";

import { useEffect, useRef, useState, type DragEvent } from "react";
import Link from "next/link";
import { CalendarClock, Eye, EyeOff, FileText, FileUp, Info, LoaderCircle, RotateCw, Trash2 } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import MaterialStatusBadge from "@/components/materials/MaterialStatusBadge";
import VisibilityBadge from "@/components/materials/VisibilityBadge";
import { NETWORK_ERROR, errorMessageFrom, messageForCode } from "@/lib/api-errors";
import { formatDate, formatDateTime, formatSize, toLocalInput } from "@/lib/format";
import { visibilityOf, type Material, type Topic } from "@/lib/types";

const MAX_MB = 50;
const ALLOWED = ["pdf", "docx"];
const POLL_MS = 2000;

type Upload = { key: string; name: string; progress: number };

/** Tomorrow 09:00 — the default time offered when scheduling. */
function tomorrowMorning(): string {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  d.setHours(9, 0, 0, 0);
  return toLocalInput(d);
}

/**
 * Teacher's materials panel: drop/choose files → upload with a progress bar →
 * the list shows each file's processing status and refreshes itself until all are done.
 *
 * New files are hidden from students. The teacher publishes them (now), schedules
 * them (they unlock by themselves at that time) or hides them again — one file at
 * a time or several selected files at once.
 */
export default function MaterialsManager({
  courseId,
  initialMaterials,
  topics = [],
}: {
  courseId: number;
  initialMaterials: Material[];
  topics?: Topic[];
}) {
  const [materials, setMaterials] = useState(initialMaterials);
  const [uploads, setUploads] = useState<Upload[]>([]);
  const [errors, setErrors] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [scheduling, setScheduling] = useState<number[] | null>(null); // ids being scheduled
  const [when, setWhen] = useState(tomorrowMorning);
  const [notice, setNotice] = useState<string | null>(null);
  const [publishing, setPublishing] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const listUrl = `/api/courses/${courseId}/materials`;

  async function reload() {
    try {
      const res = await fetch(listUrl, { cache: "no-store" });
      if (res.ok) setMaterials((await res.json()) as Material[]);
    } catch {
      // try again on the next tick
    }
  }

  // While any file is still processing, ask the server again every 2 seconds.
  const anyProcessing = materials.some((m) => m.status === "processing");
  useEffect(() => {
    if (!anyProcessing) return;
    const timer = setInterval(reload, POLL_MS);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [anyProcessing]);

  /** XMLHttpRequest (not fetch) because only it reports upload progress. */
  function uploadOne(file: File): Promise<void> {
    const key = `${file.name}-${file.size}-${Date.now()}`;
    setUploads((u) => [...u, { key, name: file.name, progress: 0 }]);
    const done = () => setUploads((u) => u.filter((x) => x.key !== key));

    return new Promise((resolve) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", listUrl);
      xhr.responseType = "json";
      xhr.upload.onprogress = (e) => {
        if (!e.lengthComputable) return;
        const progress = Math.round((e.loaded / e.total) * 100);
        setUploads((u) => u.map((x) => (x.key === key ? { ...x, progress } : x)));
      };
      xhr.onload = () => {
        done();
        if (xhr.status === 202) {
          setMaterials((m) => [...m, xhr.response as Material]);
        } else {
          setErrors((e) => [...e, `${file.name}: ${messageForCode(xhr.response?.detail)}`]);
        }
        resolve();
      };
      xhr.onerror = () => {
        done();
        setErrors((e) => [...e, `${file.name}: ${NETWORK_ERROR}`]);
        resolve();
      };
      const form = new FormData();
      form.append("file", file);
      xhr.send(form);
    });
  }

  async function handleFiles(files: FileList | null) {
    if (!files?.length) return;
    setErrors([]);
    for (const file of Array.from(files)) {
      const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
      if (!ALLOWED.includes(ext)) {
        setErrors((e) => [...e, `${file.name}: ${messageForCode("unsupported_file_type")}`]);
      } else if (file.size > MAX_MB * 1024 * 1024) {
        setErrors((e) => [...e, `${file.name}: ${messageForCode("file_too_large")}`]);
      } else {
        await uploadOne(file); // one at a time keeps the server and the list calm
      }
    }
    if (inputRef.current) inputRef.current.value = "";
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  }

  /** Put a file in a topic (or take it out). */
  async function setTopic(material: Material, value: string) {
    const topicId = value ? Number(value) : null;
    setErrors([]);
    try {
      const res = await fetch(`${listUrl}/${material.id}/topic`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic_id: topicId }),
      });
      if (!res.ok) setErrors([await errorMessageFrom(res)]);
      else setMaterials((ms) => ms.map((m) => (m.id === material.id ? { ...m, topic_id: topicId } : m)));
    } catch {
      setErrors([NETWORK_ERROR]);
    }
  }

  /** Publish now (`at` = now), schedule (`at` later) or hide (`at` = null). */
  async function setVisibility(ids: number[], at: Date | null) {
    if (!ids.length) return;
    setPublishing(true);
    setErrors([]);
    setNotice(null);
    try {
      const res = await fetch(`${listUrl}/publish`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ material_ids: ids, published_at: at ? at.toISOString() : null }),
      });
      if (!res.ok) {
        setErrors([await errorMessageFrom(res)]);
        return;
      }
      const changed = new Map(((await res.json()) as Material[]).map((m) => [m.id, m]));
      setMaterials((ms) => ms.map((m) => changed.get(m.id) ?? m));
      const n = ids.length === 1 ? `«${materials.find((m) => m.id === ids[0])?.filename}»` : `${ids.length} файл`;
      setNotice(
        at === null
          ? `${n} оюутнаас нуугдлаа.`
          : at.getTime() > Date.now()
            ? `${n} ${formatDateTime(at)}-д оюутанд нээгдэнэ.`
            : `${n} оюутанд нээгдлээ.`,
      );
      setSelected([]);
      setScheduling(null);
    } catch {
      setErrors([NETWORK_ERROR]);
    } finally {
      setPublishing(false);
    }
  }

  function toggle(id: number) {
    setSelected((sel) => (sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id]));
  }

  const hiddenCount = materials.filter((m) => visibilityOf(m) === "hidden").length;
  const allSelected = materials.length > 0 && selected.length === materials.length;

  async function act(material: Material, action: "delete" | "reprocess") {
    if (action === "delete" && !confirm(`«${material.filename}» файлыг устгах уу?`)) return;
    setBusyId(material.id);
    setErrors([]);
    try {
      const res = await fetch(
        action === "delete" ? `${listUrl}/${material.id}` : `${listUrl}/${material.id}/reprocess`,
        { method: action === "delete" ? "DELETE" : "POST" },
      );
      if (!res.ok) setErrors([await errorMessageFrom(res)]);
      await reload();
    } catch {
      setErrors([NETWORK_ERROR]);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`flex flex-col items-center rounded-2xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
          dragging ? "border-primary bg-primary-soft" : "border-border bg-surface/40"
        }`}
      >
        <FileUp className="h-8 w-8 text-primary-soft-foreground" />
        <p className="mt-3 font-medium">Файлаа энд чирж оруулна уу</p>
        <p className="mt-1 text-sm text-muted">PDF эсвэл DOCX, нэг файл {MAX_MB} MB хүртэл</p>
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          className="mt-4 rounded-xl bg-brand-gradient px-5 py-2 text-sm font-medium text-white"
        >
          Файл сонгох
        </button>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(e) => handleFiles(e.target.files)}
          className="hidden"
        />
      </div>

      {errors.map((message) => (
        <FormAlert key={message} message={message} />
      ))}

      {/* Uploads in progress */}
      {uploads.map((u) => (
        <div key={u.key} className="glass rounded-xl px-4 py-3">
          <div className="flex items-center justify-between gap-3 text-sm">
            <span className="truncate">{u.name}</span>
            <span className="shrink-0 text-muted">{u.progress}%</span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-2">
            <div className="h-full bg-brand-gradient transition-[width]" style={{ width: `${u.progress}%` }} />
          </div>
        </div>
      ))}

      {notice && (
        <p
          role="status"
          className="rounded-xl bg-primary-soft px-4 py-3 text-sm font-medium text-primary-soft-foreground"
        >
          {notice}
        </p>
      )}

      {hiddenCount > 0 && (
        <p className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <strong>{hiddenCount} файл</strong> оюутанд харагдахгүй байна. Шинээр оруулсан файл нууц байдаг — «Нийтлэх»
            дарж одоо нээх, эсвэл «Товлох»-оор нээгдэх өдрийг сонгоно уу. AI туслах ч зөвхөн нийтэлсэн файлаас хариулна.
          </span>
        </p>
      )}

      {/* Files */}
      {materials.length === 0 && uploads.length === 0 ? (
        <p className="text-center text-sm text-muted">Одоогоор материал оруулаагүй байна.</p>
      ) : (
        <div className="glass overflow-hidden rounded-2xl">
          {/* Toolbar: select all + actions for the selected files */}
          <div className="flex flex-wrap items-center gap-2 border-b border-border bg-surface-2/50 px-4 py-2.5 sm:px-5">
            <label className="flex cursor-pointer items-center gap-2 text-sm font-medium">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={() => setSelected(allSelected ? [] : materials.map((m) => m.id))}
                className="h-4 w-4 cursor-pointer accent-[var(--primary)]"
              />
              {selected.length ? `${selected.length} сонгосон` : "Бүгдийг сонгох"}
            </label>
            {selected.length > 0 && (
              <div className="ml-auto flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setVisibility(selected, new Date())}
                  disabled={publishing}
                  className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg bg-primary px-3 text-sm font-semibold text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
                >
                  <Eye className="h-4 w-4" aria-hidden="true" /> Нийтлэх
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setWhen(tomorrowMorning());
                    setScheduling(selected);
                  }}
                  disabled={publishing}
                  className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-border bg-surface px-3 text-sm font-medium transition-colors hover:bg-surface-2 disabled:opacity-50"
                >
                  <CalendarClock className="h-4 w-4" aria-hidden="true" /> Товлох
                </button>
                <button
                  type="button"
                  onClick={() => setVisibility(selected, null)}
                  disabled={publishing}
                  className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-border bg-surface px-3 text-sm font-medium transition-colors hover:bg-surface-2 disabled:opacity-50"
                >
                  <EyeOff className="h-4 w-4" aria-hidden="true" /> Нуух
                </button>
              </div>
            )}
          </div>

          {scheduling && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (when) setVisibility(scheduling, new Date(when));
              }}
              className="flex flex-wrap items-end gap-3 border-b border-border bg-amber-50/60 px-4 py-3 sm:px-5"
            >
              <label className="text-sm">
                <span className="mb-1 block font-medium">
                  {scheduling.length === 1
                    ? `«${materials.find((m) => m.id === scheduling[0])?.filename}» нээгдэх цаг`
                    : `${scheduling.length} файл нээгдэх цаг`}
                </span>
                <input
                  type="datetime-local"
                  required
                  value={when}
                  onChange={(e) => setWhen(e.target.value)}
                  className="h-10 rounded-lg border border-border bg-surface px-3 outline-none focus:border-primary"
                />
              </label>
              <button
                type="submit"
                disabled={publishing}
                className="h-10 cursor-pointer rounded-lg bg-primary px-4 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
              >
                Товлох
              </button>
              <button
                type="button"
                onClick={() => setScheduling(null)}
                className="h-10 cursor-pointer rounded-lg px-3 text-sm text-muted hover:bg-surface-2 hover:text-foreground"
              >
                Болих
              </button>
              <p className="w-full text-xs text-muted">Тэр цагт файл өөрөө оюутанд нээгдэж, хуанлид харагдана.</p>
            </form>
          )}

          <ul className="divide-y divide-border">
            {materials.map((m) => (
              <li key={m.id} className="flex flex-wrap items-center gap-3 px-4 py-3 sm:px-5">
                <input
                  type="checkbox"
                  checked={selected.includes(m.id)}
                  onChange={() => toggle(m.id)}
                  aria-label={`${m.filename}-г сонгох`}
                  className="h-4 w-4 shrink-0 cursor-pointer accent-[var(--primary)]"
                />
                <FileText className="h-5 w-5 shrink-0 text-muted" aria-hidden="true" />
                <div className="min-w-0 flex-1">
                  <Link
                    href={`/teacher/courses/${courseId}/materials/${m.id}`}
                    className="block max-w-full truncate font-medium hover:underline"
                  >
                    {m.filename}
                  </Link>
                  <p className="text-xs text-muted">
                    {m.file_type.toUpperCase()} · {formatSize(m.size_bytes)}
                    {m.page_count != null && ` · ${m.page_count} хуудас`}
                    {m.status === "ready" && ` · ${m.chunk_count} хэсэг`} · {formatDate(m.created_at)}
                  </p>
                  {m.status === "no_text" && (
                    <p className="mt-1 text-xs text-amber-800">
                      Файлаас текст уншигдсангүй (скан хийсэн зураг байж магадгүй). Тексттэй хувилбарыг оруулна уу.
                    </p>
                  )}
                  {m.status === "failed" && (
                    <p className="mt-1 text-xs text-red-700">
                      {m.error === "interrupted"
                        ? "Сервер дахин эхэлсэн тул боловсруулалт тасарсан."
                        : "Файлыг уншихад алдаа гарлаа. Дахин боловсруулж үзнэ үү."}
                    </p>
                  )}
                </div>
                {topics.length > 0 && (
                  <select
                    value={m.topic_id ?? ""}
                    onChange={(e) => setTopic(m, e.target.value)}
                    aria-label={`${m.filename}-ийн сэдэв`}
                    className="max-w-40 min-w-0 rounded-lg border border-border bg-surface px-2 py-1 text-xs outline-none focus:border-primary"
                  >
                    <option value="">Сэдэвгүй</option>
                    {topics.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.title}
                      </option>
                    ))}
                  </select>
                )}
                {m.status !== "ready" && <MaterialStatusBadge status={m.status} />}
                <VisibilityBadge material={m} />
                <div className="flex items-center">
                  {visibilityOf(m) === "published" ? (
                    <button
                      type="button"
                      onClick={() => setVisibility([m.id], null)}
                      disabled={publishing}
                      className="inline-flex h-9 cursor-pointer items-center gap-1 rounded-lg px-2.5 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground disabled:opacity-50"
                    >
                      <EyeOff className="h-4 w-4" aria-hidden="true" /> Нуух
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setVisibility([m.id], new Date())}
                      disabled={publishing}
                      className="inline-flex h-9 cursor-pointer items-center gap-1 rounded-lg bg-primary-soft px-2.5 text-sm font-semibold text-primary-soft-foreground transition-colors hover:bg-primary hover:text-white disabled:opacity-50"
                    >
                      <Eye className="h-4 w-4" aria-hidden="true" /> Нийтлэх
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setWhen(
                        m.published_at && visibilityOf(m) === "scheduled"
                          ? toLocalInput(new Date(m.published_at))
                          : tomorrowMorning(),
                      );
                      setScheduling([m.id]);
                    }}
                    aria-label={`${m.filename}-г товлох`}
                    title="Нээгдэх цагийг товлох"
                    className="cursor-pointer rounded-lg p-2.5 text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
                  >
                    <CalendarClock className="h-4 w-4" />
                  </button>
                  {(m.status === "failed" || m.status === "no_text") && (
                    <button
                      type="button"
                      onClick={() => act(m, "reprocess")}
                      disabled={busyId === m.id}
                      aria-label={`${m.filename}-г дахин боловсруулах`}
                      title="Дахин боловсруулах"
                      className="rounded-lg p-2 text-muted hover:bg-surface-2 hover:text-foreground disabled:opacity-50"
                    >
                      <RotateCw className="h-4 w-4" />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => act(m, "delete")}
                    disabled={busyId === m.id || m.status === "processing"}
                    aria-label={`${m.filename}-г устгах`}
                    title="Устгах"
                    className="rounded-lg p-2 text-muted hover:bg-red-500/10 hover:text-red-700 disabled:opacity-50"
                  >
                    {busyId === m.id ? (
                      <LoaderCircle className="h-4 w-4 animate-spin" />
                    ) : (
                      <Trash2 className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
