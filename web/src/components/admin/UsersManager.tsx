"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { LoaderCircle, Plus, Search, UserPlus, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { formatDate } from "@/lib/format";
import { roleLabel, type AdminOrganization, type AdminUser, type Role } from "@/lib/types";

const inputClass =
  "w-full min-w-0 rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/30";
const ROLES: Role[] = ["student", "teacher", "admin"];

/** Admin: find users, create teachers/admins, change role and organization, (de)activate. */
export default function UsersManager({
  users,
  organizations,
  meId,
}: {
  users: AdminUser[];
  organizations: AdminOrganization[];
  meId: number;
}) {
  const router = useRouter();
  const [list, setList] = useState(users);
  const [q, setQ] = useState("");
  const [role, setRole] = useState<Role | "">("");
  const [org, setOrg] = useState("");
  const [adding, setAdding] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function request(key: string, url: string, init?: RequestInit): Promise<Response | null> {
    setBusy(key);
    setError(null);
    setNotice(null);
    try {
      const res = await fetch(url, init);
      if (!res.ok) {
        setError(await errorMessageFrom(res));
        return null;
      }
      return res;
    } catch {
      setError(NETWORK_ERROR);
      return null;
    } finally {
      setBusy(null);
    }
  }

  async function search(e?: FormEvent) {
    e?.preventDefault();
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (role) params.set("role", role);
    if (org) params.set("organization_id", org);
    const res = await request("search", `/api/admin/users?${params}`, { cache: "no-store" });
    if (res) setList((await res.json()) as AdminUser[]);
  }

  async function update(user: AdminUser, body: { role?: Role; is_active?: boolean; organization_id?: number | null }) {
    if (body.is_active === false && !confirm(`${user.full_name}-г идэвхгүй болгох уу? Тэр нэвтэрч чадахгүй болно.`)) return;
    if (body.role && !confirm(`${user.full_name}-ийн эрхийг «${roleLabel[body.role]}» болгох уу?`)) return;
    const res = await request(`user-${user.id}`, `/api/admin/users/${user.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (res) {
      const changed = (await res.json()) as AdminUser;
      setList((l) => l.map((u) => (u.id === changed.id ? changed : u)));
      router.refresh();
    }
  }

  async function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    const res = await request("create", "/api/admin/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        full_name: String(data.get("full_name") ?? "").trim(),
        email: String(data.get("email") ?? "").trim(),
        role: data.get("role"),
        password: String(data.get("password") ?? ""),
        organization_id: data.get("organization_id") ? Number(data.get("organization_id")) : null,
      }),
    });
    if (res) {
      const user = (await res.json()) as AdminUser;
      setList((l) => [user, ...l]);
      setNotice(`${user.full_name} (${roleLabel[user.role]}) бүртгэгдлээ. Нууц үгийг өөрт нь найдвартай дамжуулна уу.`);
      form.reset();
      setAdding(false);
      router.refresh();
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <form onSubmit={search} className="flex w-full min-w-0 gap-2 sm:w-auto sm:flex-1">
          <label className="relative min-w-0 flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-muted" />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Нэр эсвэл имэйл…" className={`${inputClass} pl-9`} />
          </label>
          <select
            value={role}
            onChange={(e) => setRole(e.target.value as Role | "")}
            aria-label="Эрх"
            className="shrink-0 rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary"
          >
            <option value="">Бүх эрх</option>
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {roleLabel[r]}
              </option>
            ))}
          </select>
          <select
            value={org}
            onChange={(e) => setOrg(e.target.value)}
            aria-label="Байгууллага"
            className="min-w-0 shrink rounded-xl border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-primary sm:max-w-[14rem]"
          >
            <option value="">Бүх байгууллага</option>
            {organizations.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name}
              </option>
            ))}
          </select>
          <button type="submit" className="rounded-xl border border-border px-4 py-2 text-sm hover:bg-surface-2">
            {busy === "search" ? <LoaderCircle className="h-4 w-4 animate-spin" /> : "Хайх"}
          </button>
        </form>
        <button
          type="button"
          onClick={() => setAdding((a) => !a)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand-gradient px-4 py-2 text-sm font-medium text-white"
        >
          {adding ? <X className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />} Хэрэглэгч нэмэх
        </button>
      </div>

      {adding && (
        <form onSubmit={create} className="glass grid gap-3 rounded-2xl p-5 sm:grid-cols-2">
          <input name="full_name" placeholder="Овог нэр" required minLength={2} maxLength={120} className={inputClass} />
          <input name="email" type="email" placeholder="Имэйл" required className={inputClass} />
          <select name="role" defaultValue="teacher" className={inputClass} aria-label="Эрх">
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {roleLabel[r]}
              </option>
            ))}
          </select>
          <select name="organization_id" defaultValue="" className={inputClass} aria-label="Байгууллага">
            <option value="">Байгууллагагүй</option>
            {organizations.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name}
              </option>
            ))}
          </select>
          <input name="password" type="password" placeholder="Түр нууц үг (8+ тэмдэгт)" required minLength={8} maxLength={128} autoComplete="new-password" className={inputClass} />
          <button
            type="submit"
            disabled={busy === "create"}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-brand-gradient px-4 py-2 text-sm font-medium text-white disabled:opacity-60 sm:col-span-2 sm:justify-self-start"
          >
            {busy === "create" ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />} Бүртгэх
          </button>
        </form>
      )}

      {error && <FormAlert message={error} />}
      {notice && (
        <p role="status" className="rounded-xl bg-blue-500/10 px-4 py-3 text-sm text-blue-700">
          {notice}
        </p>
      )}

      <div className="glass overflow-x-auto rounded-2xl">
        <table className="w-full min-w-[48rem] text-sm">
          <thead className="text-left text-xs text-muted">
            <tr className="border-b border-border">
              <th className="px-4 py-3 font-medium">Хэрэглэгч</th>
              <th className="px-4 py-3 font-medium">Эрх</th>
              <th className="px-4 py-3 font-medium">Байгууллага</th>
              <th className="px-4 py-3 font-medium">Бүртгүүлсэн</th>
              <th className="px-4 py-3 font-medium">Төлөв</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {list.map((u) => {
              const me = u.id === meId;
              return (
                <tr key={u.id} className={u.is_active ? "" : "opacity-60"}>
                  <td className="px-4 py-3">
                    <p className="font-medium">
                      {u.full_name} {me && <span className="text-xs text-muted">(та)</span>}
                    </p>
                    <p className="text-xs break-all text-muted">{u.email}</p>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      disabled={me || busy !== null}
                      onChange={(e) => update(u, { role: e.target.value as Role })}
                      aria-label={`${u.full_name}-ийн эрх`}
                      className="rounded-lg border border-border bg-surface px-2 py-1 text-xs outline-none focus:border-primary disabled:opacity-60"
                    >
                      {ROLES.map((r) => (
                        <option key={r} value={r}>
                          {roleLabel[r]}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={u.organization?.id ?? ""}
                      disabled={busy !== null}
                      onChange={(e) => update(u, { organization_id: e.target.value ? Number(e.target.value) : null })}
                      aria-label={`${u.full_name}-ийн байгууллага`}
                      className="max-w-[12rem] rounded-lg border border-border bg-surface px-2 py-1 text-xs outline-none focus:border-primary disabled:opacity-60"
                    >
                      <option value="">—</option>
                      {organizations.map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.name}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-4 py-3 text-muted">{formatDate(u.created_at)}</td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      disabled={me || busy !== null}
                      onClick={() => update(u, { is_active: !u.is_active })}
                      className={`rounded-full border px-2.5 py-0.5 text-xs disabled:opacity-60 ${
                        u.is_active
                          ? "border-blue-400/40 bg-blue-500/10 text-blue-700 hover:bg-red-500/10 hover:text-red-700"
                          : "border-border bg-surface-2 text-muted hover:text-foreground"
                      }`}
                      title={u.is_active ? "Идэвхгүй болгох" : "Идэвхжүүлэх"}
                    >
                      {busy === `user-${u.id}` ? "…" : u.is_active ? "Идэвхтэй" : "Идэвхгүй"}
                    </button>
                  </td>
                </tr>
              );
            })}
            {list.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-muted">
                  Олдсонгүй.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
