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

/** First day of semester week `week` (course `starts_on` = "YYYY-MM-DD" is day 1 of week 1). */
export function weekStartDate(startsOn: string, week: number): Date {
  const [y, m, d] = startsOn.split("-").map(Number);
  return new Date(y, m - 1, d + 7 * (week - 1));
}

/** "2-р сарын 1 – 2-р сарын 7" for a semester week. */
export function formatWeekRange(startsOn: string, week: number): string {
  const start = weekStartDate(startsOn, week);
  const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 6);
  return `${formatDay(start)} – ${formatDay(end)}`;
}

/** "3 хоног 4 цаг үлдсэн" / "2 цаг хэтэрсэн" — time to a deadline. */
export function formatTimeLeft(iso: string, now = Date.now()): string {
  const ms = new Date(iso).getTime() - now;
  const past = ms < 0;
  const minutes = Math.floor(Math.abs(ms) / 60000);
  const days = Math.floor(minutes / 1440);
  const hours = Math.floor((minutes % 1440) / 60);
  const text = days > 0 ? `${days} хоног ${hours} цаг` : hours > 0 ? `${hours} цаг` : `${minutes % 60} минут`;
  return past ? `${text} хэтэрсэн` : `${text} үлдсэн`;
}
