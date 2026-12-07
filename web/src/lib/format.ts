/** Format a date as "2026.11.21". */
export function formatDate(iso: string): string {
  const d = new Date(iso);
  return `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, "0")}.${String(d.getDate()).padStart(2, "0")}`;
}

/** Format a file size as "820 KB" or "4.2 MB". */
export function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

const MONTHS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"];

/** "12-р сарын 15" — Mongolian day and month. */
export function formatDay(iso: string | Date): string {
  const d = new Date(iso);
  return `${MONTHS[d.getMonth()]}-р сарын ${d.getDate()}`;
}

/** "09:30" */
export function formatTime(iso: string | Date): string {
  const d = new Date(iso);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

/** "12-р сарын 15, 09:30" */
export function formatDateTime(iso: string | Date): string {
  return `${formatDay(iso)}, ${formatTime(iso)}`;
}

/** Value for <input type="datetime-local"> in the browser's time zone. */
export function toLocalInput(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
