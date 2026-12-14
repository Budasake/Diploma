"use client";

import {
  useEffect,
  useRef,
  useState,
  type DragEvent,
  type ReactNode,
} from "react";
import Link from "next/link";
import {
  BookOpen,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  CalendarRange,
  Eye,
  EyeOff,
  FileUp,
  FlaskConical,
  Info,
  LoaderCircle,
  Presentation,
  RotateCw,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import MaterialStatusBadge from "@/components/materials/MaterialStatusBadge";
import {
  NETWORK_ERROR,
  errorMessageFrom,
  messageForCode,
} from "@/lib/api-errors";
import {
  formatDateTime,
  formatSize,
  formatWeekRange,
  toLocalInput,
} from "@/lib/format";
import {
  KIND_LABEL,
  SEMESTER_WEEKS,
  visibilityOf,
  type Course,
  type Material,
  type MaterialKind,
  type Topic,
} from "@/lib/types";

const MAX_MB = 50;
const ALLOWED = ["pdf", "docx"];
const POLL_MS = 2000;
const WEEKS = Array.from({ length: SEMESTER_WEEKS }, (_, i) => i + 1);

const KIND_ICON: Record<MaterialKind, typeof BookOpen> = {
  book: BookOpen,
  lecture: Presentation,
  lab: FlaskConical,
  assignment: ClipboardList,
};
/** One line under each type in the upload card. */
const KIND_HINT: Record<MaterialKind, string> = {
  lecture: "7 хоног бүрийн лекц",
  lab: "Оюутан ажлаа илгээнэ",
  assignment: "Оюутан ажлаа илгээнэ",
  book: "Үргэлж нээлттэй",
};

function StepNo({ n }: { n: number }) {
  return (
    <span className="mr-1.5 inline-flex h-5 w-5 items-center justify-center rounded-full bg-primary text-[11px] font-bold text-white">
      {n}
    </span>
  );
}

const UPLOAD_KINDS: MaterialKind[] = ["lecture", "lab", "assignment", "book"];

type Upload = { key: string; name: string; progress: number };

/** Tomorrow 09:00 — the default time offered when scheduling. */
function tomorrowMorning(): string {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  d.setHours(9, 0, 0, 0);
  return toLocalInput(d);
}

/**
 * Teacher's materials panel.
 *
 * Every file has a type: **Ном** (textbook — open to students at once), **Лекц** or
 * **Лаборатори** (hidden until the teacher opens them) and, for lectures and labs, a
 * semester week 1–16. The list is grouped the same way: books first, then week by week.
 * With the semester start date set, «7 хоногоор товлох» makes each file open by
 * itself on the first day of its week.
 */
export default function MaterialsManager({
  course,
  initialMaterials,
  topics = [],
}: {
  course: Course;
  initialMaterials: Material[];
  topics?: Topic[];
}) {
  const courseId = course.id;
  const [materials, setMaterials] = useState(initialMaterials);
  const [startsOn, setStartsOn] = useState(course.starts_on ?? "");
  const [savedStart, setSavedStart] = useState(course.starts_on);
  const [uploadKind, setUploadKind] = useState<MaterialKind>("lecture");
  const [uploadWeek, setUploadWeek] = useState<number | "">(
    course.current_week ?? "",
  );
  const [uploads, setUploads] = useState<Upload[]>([]);
  const [errors, setErrors] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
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

  function fail(message: string) {
    setErrors([message]);
    setNotice(null);
  }

  // ---------- semester start ----------

  async function saveStart() {
    setErrors([]);
    setNotice(null);
    try {
      const res = await fetch(`/api/courses/${courseId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ starts_on: startsOn || null }),
      });
      if (!res.ok) return fail(await errorMessageFrom(res));
      const saved = (await res.json()) as Course;
      setSavedStart(saved.starts_on);
      setNotice(
        saved.starts_on
          ? "Улирлын эхлэх өдрийг хадгаллаа."
          : "Улирлын эхлэх өдрийг арилгалаа.",
      );
    } catch {
      fail(NETWORK_ERROR);
    }
  }

  // ---------- upload ----------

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
        setUploads((u) =>
          u.map((x) => (x.key === key ? { ...x, progress } : x)),
        );
      };
      xhr.onload = () => {
        done();
        if (xhr.status === 202) {
          setMaterials((m) => [...m, xhr.response as Material]);
        } else {
          setErrors((e) => [
            ...e,
            `${file.name}: ${messageForCode(xhr.response?.detail)}`,
          ]);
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
      form.append("kind", uploadKind);
      if (uploadKind !== "book" && uploadWeek !== "")
        form.append("week", String(uploadWeek));
      xhr.send(form);
    });
  }

  async function handleFiles(files: FileList | null) {
    if (!files?.length) return;
    setErrors([]);
    for (const file of Array.from(files)) {
      const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
      if (!ALLOWED.includes(ext)) {
        setErrors((e) => [
          ...e,
          `${file.name}: ${messageForCode("unsupported_file_type")}`,
        ]);
      } else if (file.size > MAX_MB * 1024 * 1024) {
        setErrors((e) => [
          ...e,
          `${file.name}: ${messageForCode("file_too_large")}`,
        ]);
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

  // ---------- one file: type, week, topic ----------

  async function patchMaterial(
    material: Material,
    body: { kind?: MaterialKind; week?: number | null },
  ) {
    setErrors([]);
    try {
      const res = await fetch(`${listUrl}/${material.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) return fail(await errorMessageFrom(res));
      const changed = (await res.json()) as Material;
      setMaterials((ms) => ms.map((m) => (m.id === changed.id ? changed : m)));
      if (body.kind === "book")
        setNotice(
          `«${changed.filename}» ном болсон тул оюутанд шууд нээгдлээ.`,
        );
    } catch {
      fail(NETWORK_ERROR);
    }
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
      if (!res.ok) fail(await errorMessageFrom(res));
      else
        setMaterials((ms) =>
          ms.map((m) =>
            m.id === material.id ? { ...m, topic_id: topicId } : m,
          ),
        );
    } catch {
      fail(NETWORK_ERROR);
    }
  }

  // ---------- visibility ----------

  const nameOf = (ids: number[]) =>
    ids.length === 1
      ? `«${materials.find((m) => m.id === ids[0])?.filename}»`
      : `${ids.length} файл`;

  async function applyChanged(res: Response): Promise<Material[] | null> {
    if (!res.ok) {
      fail(await errorMessageFrom(res));
      return null;
    }
    const list = (await res.json()) as Material[];
    const changed = new Map(list.map((m) => [m.id, m]));
    setMaterials((ms) => ms.map((m) => changed.get(m.id) ?? m));
    setSelected([]);
    setScheduling(null);
    return list;
  }

  /** Publish now (`at` = now), schedule (`at` later) or hide (`at` = null). Books are skipped. */
  async function setVisibility(ids: number[], at: Date | null) {
    const todo = ids.filter(
      (id) => materials.find((m) => m.id === id)?.kind !== "book",
    );
    if (!todo.length) {
      setNotice("Ном оюутанд үргэлж нээлттэй байдаг.");
      return;
    }
    setPublishing(true);
    setErrors([]);
    setNotice(null);
    try {
      const res = await fetch(`${listUrl}/publish`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          material_ids: todo,
          published_at: at ? at.toISOString() : null,
        }),
      });
      if (!(await applyChanged(res))) return;
      const n = nameOf(todo);
      setNotice(visibilityNotice(n, at));
    } catch {
      fail(NETWORK_ERROR);
    } finally {
      setPublishing(false);
    }
  }

  /** Each file opens by itself on the first day of its semester week. */
  async function scheduleByWeek(ids: number[]) {
    const todo = ids.filter(
      (id) => materials.find((m) => m.id === id)?.kind !== "book",
    );
    if (!todo.length) return;
    setPublishing(true);
    setErrors([]);
    setNotice(null);
    try {
      const res = await fetch(`${listUrl}/publish-by-week`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ material_ids: todo }),
      });
      if (await applyChanged(res))
        setNotice(
          `${nameOf(todo)} өөрийн 7 хоногийн эхний өдөр нээгдэхээр товлогдлоо.`,
        );
    } catch {
      fail(NETWORK_ERROR);
    } finally {
      setPublishing(false);
    }
  }

  function toggle(id: number) {
    setSelected((sel) =>
      sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id],
    );
  }

  async function act(material: Material, action: "delete" | "reprocess") {
    if (
      action === "delete" &&
      !confirm(`«${material.filename}» файлыг устгах уу?`)
    )
      return;
    setBusyId(material.id);
    setErrors([]);
    try {
      const res = await fetch(
        action === "delete"
          ? `${listUrl}/${material.id}`
          : `${listUrl}/${material.id}/reprocess`,
        { method: action === "delete" ? "DELETE" : "POST" },
      );
      if (!res.ok) fail(await errorMessageFrom(res));
      await reload();
    } catch {
      fail(NETWORK_ERROR);
    } finally {
      setBusyId(null);
    }
  }

  // ---------- groups ----------

  const books = sortFiles(materials.filter((m) => m.kind === "book"));
  const byWeek = WEEKS.map((w) => ({
    week: w,
    items: sortFiles(
      materials.filter(
        (m) => (m.kind === "lecture" || m.kind === "lab") && m.week === w,
      ),
    ),
  })).filter((g) => g.items.length);
  const assignments = [
    ...materials.filter((m) => m.kind === "assignment"),
  ].sort(
    (a, b) =>
      (a.week ?? 99) - (b.week ?? 99) ||
      sortKey(a.filename).localeCompare(sortKey(b.filename), "mn", {
        numeric: true,
      }),
  );
  const noWeek = sortFiles(
    materials.filter(
      (m) => (m.kind === "lecture" || m.kind === "lab") && m.week == null,
    ),
  );
  const hiddenCount = materials.filter(
    (m) => m.kind !== "book" && visibilityOf(m) === "hidden",
  ).length;
  const allSelected =
    materials.length > 0 && selected.length === materials.length;
  const btn =
    "inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-border bg-surface px-3 text-sm font-medium transition-colors hover:bg-surface-2 disabled:opacity-50";
  const iconBtn =
    "inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-muted transition-colors hover:bg-surface-2 hover:text-foreground disabled:opacity-50";

  /** One file: compact enough to sit in half a row (Лекц | Лаборатори). */
  function item(m: Material, showWeek = false) {
    const Icon = KIND_ICON[m.kind];
    const isBook = m.kind === "book";
    const visibility = visibilityOf(m);
    const isEditing = editingId === m.id;
    return (
      <li
        key={m.id}
        className={selected.includes(m.id) ? "bg-primary-soft/40" : undefined}
      >
        <div className="flex items-center gap-3 px-4 py-2.5 transition-colors hover:bg-surface-2/40 sm:px-5">
          <input
            type="checkbox"
            checked={selected.includes(m.id)}
            onChange={() => toggle(m.id)}
            aria-label={`${m.filename}-г сонгох`}
            className="h-4 w-4 shrink-0 cursor-pointer accent-[var(--primary)]"
          />
          <span
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${KIND_TINT[m.kind]}`}
          >
            <Icon className="h-4 w-4" aria-hidden="true" />
          </span>
          <div className="min-w-0 flex-1">
            <Link
              href={`/teacher/courses/${courseId}/materials/${m.id}`}
              title={m.filename}
              className="block truncate text-sm font-medium hover:underline"
            >
              {displayName(m.filename)}
            </Link>
            <p className="flex flex-wrap items-center gap-x-1.5 gap-y-1 text-xs text-muted">
              {showWeek && (
                <span className="font-medium text-foreground">
                  {m.week ? `${m.week}-р 7 хоног` : "7 хоноггүй"} ·
                </span>
              )}
              <span>
                {m.file_type.toUpperCase()} · {formatSize(m.size_bytes)}
                {m.page_count != null && ` · ${m.page_count} х.`}
              </span>
              <span aria-hidden="true">·</span>
              <StatusCell material={m} />
              {m.status === "processing" && (
                <MaterialStatusBadge status={m.status} />
              )}
              {m.status !== "ready" && m.status !== "processing" && (
                <ProblemChip material={m} />
              )}
              {m.status === "ready" && !!m.ocr_pages?.length && (
                <span
                  title="Эдгээр хуудас зураг байсан тул текстийг OCR-оор уншсан. Файлыг нээж текстийг нь шалгана уу."
                  className="rounded-md bg-amber-500/10 px-1.5 py-px font-medium text-amber-800"
                >
                  OCR · {m.ocr_pages.length} х.
                </span>
              )}
            </p>
          </div>
          <div className="flex shrink-0 items-center">
            {!isBook &&
              (visibility === "published" ? (
                <button
                  type="button"
                  onClick={() => setVisibility([m.id], null)}
                  disabled={publishing}
                  aria-label={`${m.filename}-г нуух`}
                  title="Оюутнаас нуух"
                  className={iconBtn}
                >
                  <EyeOff className="h-4 w-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setVisibility([m.id], new Date())}
                  disabled={publishing}
                  aria-label={`${m.filename}-г нийтлэх`}
                  title="Одоо нийтлэх"
                  className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-primary-soft-foreground transition-colors hover:bg-primary-soft disabled:opacity-50"
                >
                  <Eye className="h-4 w-4" />
                </button>
              ))}
            {!isBook && (
              <button
                type="button"
                onClick={() => {
                  setWhen(
                    m.published_at && visibility === "scheduled"
                      ? toLocalInput(new Date(m.published_at))
                      : tomorrowMorning(),
                  );
                  setScheduling([m.id]);
                }}
                aria-label={`${m.filename}-г товлох`}
                title="Нээгдэх цагийг товлох"
                className={iconBtn}
              >
                <CalendarClock className="h-4 w-4" />
              </button>
            )}
            {(m.status === "failed" || m.status === "no_text") && (
              <button
                type="button"
                onClick={() => act(m, "reprocess")}
                disabled={busyId === m.id}
                aria-label={`${m.filename}-г дахин боловсруулах`}
                title="Дахин боловсруулах"
                className={iconBtn}
              >
                <RotateCw className="h-4 w-4" />
              </button>
            )}
            <button
              type="button"
              onClick={() => setEditingId(isEditing ? null : m.id)}
              aria-label={`${m.filename}: төрөл, 7 хоног, сэдэв`}
              aria-expanded={isEditing}
              title="Төрөл, 7 хоног, сэдэв"
              className={`${iconBtn} ${isEditing ? "bg-surface-2 text-foreground" : ""}`}
            >
              <SlidersHorizontal className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => act(m, "delete")}
              disabled={busyId === m.id || m.status === "processing"}
              aria-label={`${m.filename}-г устгах`}
              title="Устгах"
              className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-muted transition-colors hover:bg-red-500/10 hover:text-red-700 disabled:opacity-50"
            >
              {busyId === m.id ? (
                <LoaderCircle className="h-4 w-4 animate-spin" />
              ) : (
                <Trash2 className="h-4 w-4" />
              )}
            </button>
          </div>
        </div>

        {/* Type, week, topic — opened with the sliders button */}
        {isEditing && (
          <div className="flex flex-wrap items-center gap-2 border-t border-dashed border-border bg-surface-2/40 py-2.5 pr-4 pl-11 sm:pr-5 sm:pl-12">
            <select
              value={m.kind}
              onChange={(e) =>
                patchMaterial(m, { kind: e.target.value as MaterialKind })
              }
              aria-label={`${m.filename}-ийн төрөл`}
              className={editSelect}
            >
              {UPLOAD_KINDS.map((k) => (
                <option key={k} value={k}>
                  {KIND_LABEL[k]}
                </option>
              ))}
            </select>
            {!isBook && (
              <select
                value={m.week ?? ""}
                onChange={(e) =>
                  patchMaterial(m, {
                    week: e.target.value ? Number(e.target.value) : null,
                  })
                }
                aria-label={`${m.filename}-ийн 7 хоног`}
                className={editSelect}
              >
                <option value="">7 хоног —</option>
                {WEEKS.map((w) => (
                  <option key={w} value={w}>
                    {w}-р 7 хоног
                  </option>
                ))}
              </select>
            )}
            {topics.length > 0 && (
              <select
                value={m.topic_id ?? ""}
                onChange={(e) => setTopic(m, e.target.value)}
                aria-label={`${m.filename}-ийн сэдэв`}
                className={editSelect}
              >
                <option value="">Сэдэвгүй</option>
                {topics.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={() => setEditingId(null)}
              className="h-8 cursor-pointer rounded-lg px-2.5 text-xs font-medium text-muted hover:bg-surface hover:text-foreground"
            >
              Хаах
            </button>
          </div>
        )}
      </li>
    );
  }

  /** A group's title bar: name, count, optional date range and actions. */
  function header(
    id: string,
    title: ReactNode,
    count: number,
    options: { hint?: string; actions?: ReactNode; current?: boolean } = {},
  ) {
    return (
      <div
        className={`flex flex-wrap items-center gap-x-3 gap-y-1 border-y border-border px-4 py-2.5 sm:px-5 ${
          options.current ? "bg-primary-soft/60" : "bg-surface-2/50"
        }`}
      >
        <h3 id={id} className="flex items-center gap-2 text-sm font-semibold">
          {title}
        </h3>
        <span className="rounded-full bg-surface px-2 py-0.5 text-xs text-muted">
          {count}
        </span>
        {options.hint && (
          <span className="text-xs text-muted">{options.hint}</span>
        )}
        {options.actions && (
          <div className="ml-auto flex flex-wrap gap-1">{options.actions}</div>
        )}
      </div>
    );
  }

  /** A simple group (Ном, Бие даалт, files without a week). */
  function group(
    key: string,
    title: ReactNode,
    items: Material[],
    options: { hint?: string; showWeek?: boolean } = {},
  ) {
    if (!items.length) return null;
    return (
      <section key={key} aria-labelledby={`group-${key}`}>
        {header(`group-${key}`, title, items.length, options)}
        <ul className="divide-y divide-border">
          {items.map((m) => item(m, options.showWeek))}
        </ul>
      </section>
    );
  }

  /** One semester week: lectures on the left, labs on the right. */
  function weekGroup(week: number, items: Material[]) {
    const current = course.current_week === week;
    return (
      <section key={`week-${week}`} aria-labelledby={`group-week-${week}`}>
        {header(
          `group-week-${week}`,
          <>
            {week}-р 7 хоног
            {current && (
              <span className="rounded-full bg-primary px-2 py-0.5 text-[11px] font-semibold text-white">
                Одоо
              </span>
            )}
          </>,
          items.length,
          {
            current,
            hint: savedStart ? formatWeekRange(savedStart, week) : undefined,
            actions: (
              <>
                <button
                  type="button"
                  onClick={() =>
                    setVisibility(
                      items.map((m) => m.id),
                      new Date(),
                    )
                  }
                  disabled={publishing}
                  className="inline-flex h-8 cursor-pointer items-center gap-1 rounded-lg px-2 text-xs font-semibold text-primary-soft-foreground hover:bg-primary-soft disabled:opacity-50"
                >
                  <Eye className="h-3.5 w-3.5" aria-hidden="true" /> Бүгдийг
                  нийтлэх
                </button>
                {savedStart && (
                  <button
                    type="button"
                    onClick={() => scheduleByWeek(items.map((m) => m.id))}
                    disabled={publishing}
                    className="inline-flex h-8 cursor-pointer items-center gap-1 rounded-lg px-2 text-xs font-medium text-muted hover:bg-surface hover:text-foreground disabled:opacity-50"
                  >
                    <CalendarRange className="h-3.5 w-3.5" aria-hidden="true" />{" "}
                    7 хоногийн эхэнд нээх
                  </button>
                )}
              </>
            ),
          },
        )}
        <div className="grid gap-3 p-3 sm:p-4 md:grid-cols-2">
          {(["lecture", "lab"] as const).map((k) => {
            const Icon = KIND_ICON[k];
            const column = items.filter((m) => m.kind === k);
            return (
              <div
                key={k}
                className={`min-w-0 overflow-hidden rounded-xl border border-border border-l-4 bg-surface ${COLUMN_ACCENT[k]}`}
              >
                <p
                  className={`flex items-center gap-1.5 px-3 py-2 text-xs font-semibold ${KIND_TINT[k]}`}
                >
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                  {KIND_LABEL[k]}
                  <span className="ml-auto font-medium opacity-80">
                    {column.length}
                  </span>
                </p>
                {column.length ? (
                  <ul className="divide-y divide-border">
                    {column.map((m) => item(m))}
                  </ul>
                ) : (
                  <p className="px-4 py-4 text-center text-xs text-muted italic">
                    {k === "lecture" ? "Лекц алга" : "Лаборатори алга"}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </section>
    );
  }

  const fileInput = (
    <input
      ref={inputRef}
      type="file"
      multiple
      accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
      onChange={(e) => handleFiles(e.target.files)}
      className="hidden"
    />
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node))
          setDragging(false);
      }}
      onDrop={onDrop}
      className={`relative space-y-4 rounded-2xl ${dragging ? "ring-2 ring-primary ring-offset-4 ring-offset-background" : ""}`}
    >
      {dragging && (
        <div className="pointer-events-none absolute inset-0 z-10 flex items-center justify-center rounded-2xl bg-primary-soft/80 text-base font-semibold text-primary-soft-foreground">
          <FileUp className="mr-2 h-5 w-5" aria-hidden="true" />
          {KIND_LABEL[uploadKind]}
          {uploadKind !== "book" && uploadWeek
            ? ` · ${uploadWeek}-р 7 хоног`
            : ""}{" "}
          болгож оруулах
        </div>
      )}

      {/* Upload card: 1 type → 2 week → 3 drop / choose files */}
      <section
        aria-labelledby="upload-title"
        className="glass space-y-5 rounded-2xl px-4 py-4 sm:px-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="upload-title" className="text-base font-bold">
            Файл нэмэх
          </h2>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <CalendarRange
              className="h-4 w-4 shrink-0 text-primary-soft-foreground"
              aria-hidden="true"
            />
            <label htmlFor="semester-start" className="text-muted">
              Улирал эхэлсэн
            </label>
            <input
              id="semester-start"
              type="date"
              value={startsOn}
              onChange={(e) => setStartsOn(e.target.value)}
              className="h-8 rounded-lg border border-border bg-surface px-2 text-sm outline-none focus:border-primary"
            />
            {(startsOn || null) !== savedStart ? (
              <button
                type="button"
                onClick={saveStart}
                className="h-8 cursor-pointer rounded-lg bg-primary px-3 text-sm font-semibold text-white hover:bg-primary-hover"
              >
                Хадгалах
              </button>
            ) : (
              <span className="text-xs text-muted">
                {savedStart
                  ? course.current_week
                    ? `Одоо ${course.current_week}-р 7 хоног`
                    : `${SEMESTER_WEEKS} долоо хоног`
                  : "7 хоногоор товлоход хэрэгтэй"}
              </span>
            )}
          </div>
        </div>

        {/* Step 1: type */}
        <div>
          <p className="mb-2 text-sm font-semibold">
            <StepNo n={1} /> Ямар файл вэ?
          </p>
          <div
            role="radiogroup"
            aria-label="Оруулах файлын төрөл"
            className="grid grid-cols-2 gap-2 lg:grid-cols-4"
          >
            {UPLOAD_KINDS.map((k) => {
              const Icon = KIND_ICON[k];
              const on = uploadKind === k;
              return (
                <button
                  key={k}
                  type="button"
                  role="radio"
                  aria-checked={on}
                  onClick={() => setUploadKind(k)}
                  className={`relative flex min-w-0 cursor-pointer flex-col items-center gap-1.5 rounded-xl border px-2 py-2.5 text-center transition-colors sm:flex-row sm:gap-3 sm:py-2.5 sm:pr-6 sm:pl-3 sm:text-left ${
                    on
                      ? "border-primary bg-primary-soft/50 ring-2 ring-primary/30"
                      : "border-border bg-surface hover:border-primary/50 hover:bg-surface-2"
                  }`}
                >
                  <span
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${KIND_TINT[k]}`}
                  >
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold">
                      {KIND_LABEL[k]}
                    </span>
                    <span className="hidden text-xs leading-snug text-muted sm:block">
                      {KIND_HINT[k]}
                    </span>
                  </span>
                  {on && (
                    <CheckCircle2
                      className="absolute top-2 right-2 h-4 w-4 text-primary"
                      aria-hidden="true"
                    />
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Step 2: week (books have none) */}
        {uploadKind !== "book" && (
          <div>
            <p className="mb-2 text-sm font-semibold">
              <StepNo n={2} /> Аль 7 хоногийнх вэ?
            </p>
            <div
              role="radiogroup"
              aria-label="Аль 7 хоногийнх"
              className="grid grid-cols-6 gap-1.5 sm:grid-cols-9 lg:grid-cols-[repeat(17,minmax(0,1fr))]"
            >
              {[...WEEKS, null].map((w) => {
                const on = (uploadWeek || null) === w;
                const now = w !== null && course.current_week === w;
                return (
                  <button
                    key={w ?? "none"}
                    type="button"
                    role="radio"
                    aria-checked={on}
                    aria-label={w ? `${w}-р 7 хоног` : "7 хоног оноохгүй"}
                    title={
                      w && savedStart
                        ? formatWeekRange(savedStart, w)
                        : undefined
                    }
                    onClick={() => setUploadWeek(w ?? "")}
                    className={`relative h-9 cursor-pointer rounded-lg border text-sm font-medium transition-colors ${
                      w === null ? "col-span-2 sm:col-span-1" : ""
                    } ${
                      on
                        ? "border-primary bg-primary text-white"
                        : now
                          ? "border-primary/60 bg-primary-soft/50 text-primary-soft-foreground hover:bg-primary-soft"
                          : "border-border bg-surface hover:border-primary/50 hover:bg-surface-2"
                    }`}
                  >
                    {w ?? "—"}
                    {now && !on && (
                      <span className="absolute -top-1.5 -right-1 rounded-full bg-primary px-1 text-[9px] leading-tight font-semibold text-white">
                        одоо
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Step 3: drop zone */}
        <div>
          <p className="mb-2 text-sm font-semibold">
            <StepNo n={uploadKind === "book" ? 2 : 3} /> Файлаа оруулах
          </p>
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="flex w-full cursor-pointer flex-col items-center gap-1 rounded-xl border-2 border-dashed border-primary/40 bg-primary-soft/20 px-4 py-6 text-center transition-colors hover:border-primary hover:bg-primary-soft/50"
          >
            <FileUp
              className="h-7 w-7 text-primary-soft-foreground"
              aria-hidden="true"
            />
            <span className="text-sm font-semibold">
              Файлаа энд чирж оруулах эсвэл{" "}
              <span className="text-primary underline underline-offset-2">
                сонгох
              </span>
            </span>
            <span className="text-xs text-muted">
              <strong className="font-semibold text-foreground">
                {KIND_LABEL[uploadKind]}
                {uploadKind !== "book" &&
                  (uploadWeek ? ` · ${uploadWeek}-р 7 хоног` : " · 7 хоноггүй")}
              </strong>{" "}
              болж орно · PDF, DOCX · {MAX_MB} MB хүртэл · олон файл зэрэг
            </span>
            <span className="text-xs text-muted">
              {uploadKind === "book"
                ? "Ном оюутанд шууд нээгдэнэ."
                : "Таныг нийтлэх хүртэл оюутанд харагдахгүй."}
            </span>
          </button>
          {fileInput}
        </div>
      </section>

      {errors.map((message) => (
        <FormAlert key={message} message={message} />
      ))}

      {uploads.map((u) => (
        <div key={u.key} className="glass rounded-xl px-4 py-3">
          <div className="flex items-center justify-between gap-3 text-sm">
            <span className="truncate">{u.name}</span>
            <span className="shrink-0 text-muted">{u.progress}%</span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-2">
            <div
              className="h-full bg-brand-gradient transition-[width]"
              style={{ width: `${u.progress}%` }}
            />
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
        <p className="flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm text-amber-900">
          <Info className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <strong>{hiddenCount} файл нууц</strong> — оюутан болон AI туслах
            харахгүй. Нийтлэх эсвэл товлоно уу.
          </span>
        </p>
      )}

      {materials.length === 0 && uploads.length === 0 ? (
        <p className="glass rounded-2xl px-6 py-10 text-center text-sm text-muted">
          Одоогоор файл алга. Дээрээс төрлөө сонгоод анхны файлаа оруулна уу.
        </p>
      ) : (
        <div className="glass overflow-hidden rounded-2xl">
          {/* Selection bar */}
          <div className="flex min-h-14 flex-wrap items-center gap-2 px-4 py-2.5 sm:px-5">
            <label className="flex cursor-pointer items-center gap-3 text-sm font-medium">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={() =>
                  setSelected(allSelected ? [] : materials.map((m) => m.id))
                }
                className="h-4 w-4 cursor-pointer accent-[var(--primary)]"
              />
              {selected.length
                ? `${selected.length} файл сонгосон`
                : `Бүх файл (${materials.length})`}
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
                {savedStart && (
                  <button
                    type="button"
                    onClick={() => scheduleByWeek(selected)}
                    disabled={publishing}
                    className={btn}
                  >
                    <CalendarRange className="h-4 w-4" aria-hidden="true" /> 7
                    хоногоор товлох
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => {
                    setWhen(tomorrowMorning());
                    setScheduling(selected);
                  }}
                  disabled={publishing}
                  className={btn}
                >
                  <CalendarClock className="h-4 w-4" aria-hidden="true" />{" "}
                  Товлох
                </button>
                <button
                  type="button"
                  onClick={() => setVisibility(selected, null)}
                  disabled={publishing}
                  className={btn}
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
              className="flex flex-wrap items-end gap-3 border-t border-border bg-amber-50/60 px-4 py-3 sm:px-5"
            >
              <label className="text-sm">
                <span className="mb-1 block font-medium">
                  {nameOf(scheduling)} нээгдэх цаг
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
              <p className="w-full text-xs text-muted">
                Тэр цагт файл өөрөө оюутанд нээгдэж, хуанлид харагдана.
              </p>
            </form>
          )}

          {group(
            "books",
            <>
              <BookOpen
                className="h-4 w-4 text-violet-700"
                aria-hidden="true"
              />
              Ном
            </>,
            books,
            { hint: "оюутанд үргэлж нээлттэй" },
          )}
          {byWeek.map(({ week, items }) => weekGroup(week, items))}
          {group(
            "assignments",
            <>
              <ClipboardList
                className="h-4 w-4 text-orange-800"
                aria-hidden="true"
              />
              Бие даалт
            </>,
            assignments,
            { hint: "оюутан «Бие даалт» хэсэгт илгээнэ", showWeek: true },
          )}
          {group("no-week", "7 хоног оноогоогүй", noWeek, {
            hint: "7 хоногийг нь сонговол улирлын хуваарьт орно",
          })}
        </div>
      )}
    </div>
  );
}

// ---------- small pieces ----------

/** The message after publishing, scheduling or hiding files. */
function visibilityNotice(n: string, at: Date | null): string {
  if (at === null) return `${n} оюутнаас нуугдлаа.`;
  return at.getTime() > Date.now()
    ? `${n} ${formatDateTime(at)}-д нээгдэнэ.`
    : `${n} оюутанд нээгдлээ.`;
}

/** Coloured left edge so the lecture and lab boxes of a week read as two things. */
const COLUMN_ACCENT = {
  lecture: "border-l-primary",
  lab: "border-l-teal-600",
} as const;

const KIND_TINT: Record<MaterialKind, string> = {
  book: "bg-violet-500/10 text-violet-700",
  lecture: "bg-primary-soft text-primary-soft-foreground",
  lab: "bg-teal-500/10 text-teal-800",
  assignment: "bg-orange-500/10 text-orange-800",
};

const editSelect =
  "h-8 min-w-0 cursor-pointer rounded-lg border border-border bg-surface px-2 text-xs outline-none focus:border-primary";

/** Lectures first, then labs; inside each, "Лекц 2" before "Лекц 10". */
function sortFiles(items: Material[]): Material[] {
  const order: Record<MaterialKind, number> = {
    lecture: 0,
    lab: 1,
    assignment: 2,
    book: 3,
  };
  return [...items].sort(
    (a, b) =>
      order[a.kind] - order[b.kind] ||
      sortKey(a.filename).localeCompare(sortKey(b.filename), "mn", {
        numeric: true,
        sensitivity: "base",
      }),
  );
}

/** File name without the extension and with "_" shown as spaces. */
function displayName(filename: string): string {
  return filename
    .replace(/\.(pdf|docx)$/i, "")
    .replace(/_+/g, " ")
    .trim();
}

/** Who sees the file — short enough to fit one table cell. */
function StatusCell({ material }: { material: Material }) {
  if (material.kind === "book") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-primary-soft-foreground">
        <Eye className="h-3.5 w-3.5" aria-hidden="true" /> Үргэлж нээлттэй
      </span>
    );
  }
  const visibility = visibilityOf(material);
  if (visibility === "scheduled") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-800">
        <CalendarClock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        {formatDateTime(material.published_at!)}
      </span>
    );
  }
  return visibility === "published" ? (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-primary-soft-foreground">
      <Eye className="h-3.5 w-3.5" aria-hidden="true" /> Нээлттэй
    </span>
  ) : (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600">
      <EyeOff className="h-3.5 w-3.5" aria-hidden="true" /> Нууц
    </span>
  );
}

/** A short chip for a file the AI can't use; the full reason is in its tooltip. */
function ProblemChip({ material }: { material: Material }) {
  const [label, reason, tone] =
    material.status === "failed"
      ? [
          "Алдаа",
          material.error === "interrupted"
            ? "Сервер дахин эхэлсэн тул боловсруулалт тасарсан. Дахин боловсруулна уу."
            : "Файлыг уншихад алдаа гарлаа. Дахин боловсруулж үзнэ үү.",
          "bg-red-500/10 text-red-700",
        ]
      : material.error === "ocr_unavailable"
        ? [
            "Скан · OCR суугаагүй",
            "Файл зөвхөн зурагтай. Сервер дээр Tesseract суулгасны дараа «Дахин боловсруулах» дарна уу.",
            "bg-amber-500/10 text-amber-800",
          ]
        : [
            "Текст олдсонгүй",
            "Файлаас текст уншигдсангүй. Тод скан эсвэл тексттэй хувилбарыг оруулна уу.",
            "bg-amber-500/10 text-amber-800",
          ];
  return (
    <span
      title={reason}
      className={`rounded-md px-1.5 py-px font-medium ${tone}`}
    >
      {label}
    </span>
  );
}

/** Name for sorting: only letters and digits, so "Лекц №4" sorts like "Лекц4". */
function sortKey(filename: string) {
  return filename.replace(/\.(pdf|docx)$/i, "").replace(/[^\p{L}\p{N}]+/gu, "");
}
