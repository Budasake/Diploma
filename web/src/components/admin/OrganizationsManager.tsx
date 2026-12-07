"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { Building2, Check, Eye, EyeOff, LoaderCircle, Pencil, Plus, Trash2, X } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { ORGANIZATION_KINDS, organizationKindLabel, type AdminOrganization, type OrganizationKind } from "@/lib/types";

const inputClass =
  "h-10 w-full min-w-0 rounded-xl border border-border bg-surface px-3 text-sm outline-none transition-colors focus:border-primary focus:ring-2 focus:ring-primary/30";
const iconButton =
  "flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl text-muted transition-colors hover:bg-surface-2 hover:text-foreground disabled:cursor-not-allowed disabled:opacity-50";

/** Admin: the schools / universities / companies users choose at sign-up. */
export default function OrganizationsManager({ organizations }: { organizations: AdminOrganization[] }) {
  const router = useRouter();
  const [list, setList] = useState(organizations);
  const [editing, setEditing] = useState<number | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function request(key: string, url: string, init: RequestInit): Promise<Response | null> {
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

  function json(method: string, body: unknown): RequestInit {
    return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  }

  function replace(changed: AdminOrganization) {
    setList((l) => l.map((o) => (o.id === changed.id ? changed : o)));
  }

  async function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    const res = await request(
      "create",
      "/api/admin/organizations",
      json("POST", {
        name: String(data.get("name") ?? ""),
        kind: data.get("kind"),
      }),
    );
    if (res) {
      const org = (await res.json()) as AdminOrganization;
      setList((l) => [...l, org]);
      setNotice(`«${org.name}» нэмэгдлээ. Бүртгүүлэх хуудсанд одоо харагдана.`);
      form.reset();
      router.refresh();
    }
  }

  async function save(org: AdminOrganization, e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const res = await request(
      `org-${org.id}`,
      `/api/admin/organizations/${org.id}`,
      json("PATCH", {
        name: String(data.get("name") ?? ""),
        kind: data.get("kind"),
      }),
    );
    if (res) {
      replace((await res.json()) as AdminOrganization);
      setEditing(null);
    }
  }

  async function toggle(org: AdminOrganization) {
    const res = await request(
      `org-${org.id}`,
      `/api/admin/organizations/${org.id}`,
      json("PATCH", {
        is_active: !org.is_active,
      }),
    );
    if (res) {
      const changed = (await res.json()) as AdminOrganization;
      replace(changed);
      setNotice(
        changed.is_active
          ? `«${changed.name}» бүртгүүлэх жагсаалтад дахин харагдана.`
          : `«${changed.name}» бүртгүүлэх жагсаалтаас нуугдлаа. Одоогийн хэрэглэгчид нь хэвээр.`,
      );
    }
  }

  async function remove(org: AdminOrganization) {
    if (!confirm(`«${org.name}»-г устгах уу? Энэ үйлдлийг буцаах боломжгүй.`)) return;
    const res = await request(`org-${org.id}`, `/api/admin/organizations/${org.id}`, { method: "DELETE" });
    if (res) {
      setList((l) => l.filter((o) => o.id !== org.id));
      setNotice(`«${org.name}» устгагдлаа.`);
    }
  }

  return (
    <div className="space-y-4">
      <form onSubmit={create} className="glass grid gap-3 rounded-2xl p-4 sm:grid-cols-[1fr_14rem_auto] sm:p-5">
        <label className="min-w-0">
          <span className="sr-only">Байгууллагын нэр</span>
          <input
            name="name"
            required
            minLength={2}
            maxLength={160}
            placeholder="Жишээ: Монгол Улсын Их Сургууль (МУИС)"
            className={inputClass}
          />
        </label>
        <label>
          <span className="sr-only">Төрөл</span>
          <select name="kind" defaultValue="university" className={`${inputClass} cursor-pointer`}>
            {ORGANIZATION_KINDS.map((k) => (
              <option key={k} value={k}>
                {organizationKindLabel[k]}
              </option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={busy === "create"}
          className="inline-flex h-10 cursor-pointer items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-white transition-colors hover:bg-primary-hover disabled:opacity-60"
        >
          {busy === "create" ? (
            <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <Plus className="h-4 w-4" aria-hidden="true" />
          )}
          Нэмэх
        </button>
      </form>

      {error && <FormAlert message={error} />}
      {notice && (
        <p role="status" className="rounded-xl bg-primary-soft px-4 py-3 text-sm text-primary-soft-foreground">
          {notice}
        </p>
      )}

      {list.length === 0 ? (
        <div className="glass flex flex-col items-center rounded-2xl px-6 py-10 text-center">
          <Building2 className="h-8 w-8 text-muted" aria-hidden="true" />
          <p className="mt-3 font-medium">Байгууллага алга</p>
          <p className="mt-1 text-sm text-muted">Нэг ч байгууллага байхгүй бол хэн ч бүртгүүлж чадахгүй.</p>
        </div>
      ) : (
        <ul className="glass divide-y divide-border overflow-hidden rounded-2xl">
          {list.map((org) => {
            const rowBusy = busy === `org-${org.id}`;
            if (editing === org.id) {
              return (
                <li key={org.id} className="px-4 py-3 sm:px-5">
                  <form onSubmit={(e) => save(org, e)} className="grid gap-2 sm:grid-cols-[1fr_14rem_auto]">
                    <label className="min-w-0">
                      <span className="sr-only">Нэр</span>
                      <input
                        name="name"
                        defaultValue={org.name}
                        required
                        minLength={2}
                        maxLength={160}
                        autoFocus
                        className={inputClass}
                      />
                    </label>
                    <label>
                      <span className="sr-only">Төрөл</span>
                      <select name="kind" defaultValue={org.kind} className={`${inputClass} cursor-pointer`}>
                        {ORGANIZATION_KINDS.map((k) => (
                          <option key={k} value={k}>
                            {organizationKindLabel[k]}
                          </option>
                        ))}
                      </select>
                    </label>
                    <div className="flex gap-1">
                      <button type="submit" disabled={rowBusy} aria-label="Хадгалах" className={iconButton}>
                        {rowBusy ? (
                          <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
                        ) : (
                          <Check className="h-4 w-4" aria-hidden="true" />
                        )}
                      </button>
                      <button type="button" onClick={() => setEditing(null)} aria-label="Болих" className={iconButton}>
                        <X className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  </form>
                </li>
              );
            }
            return (
              <li
                key={org.id}
                className={`flex items-center gap-3 px-4 py-3 sm:px-5 ${org.is_active ? "" : "bg-surface-2/40"}`}
              >
                <Building2 className="h-5 w-5 shrink-0 text-primary-soft-foreground" aria-hidden="true" />
                <div className="min-w-0 flex-1">
                  <p className={`font-medium break-words ${org.is_active ? "" : "text-muted"}`}>{org.name}</p>
                  <p className="text-xs text-muted">
                    {organizationKindLabel[org.kind as OrganizationKind]} · {org.user_count} хэрэглэгч
                    {!org.is_active && " · бүртгүүлэх жагсаалтаас нуусан"}
                  </p>
                </div>
                <div className="flex shrink-0 gap-1">
                  <button
                    type="button"
                    onClick={() => setEditing(org.id)}
                    disabled={busy !== null}
                    aria-label={`«${org.name}» засах`}
                    title="Засах"
                    className={iconButton}
                  >
                    <Pencil className="h-4 w-4" aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    onClick={() => toggle(org)}
                    disabled={busy !== null}
                    aria-label={org.is_active ? `«${org.name}» нуух` : `«${org.name}» харуулах`}
                    title={org.is_active ? "Бүртгүүлэх жагсаалтаас нуух" : "Бүртгүүлэх жагсаалтад харуулах"}
                    className={iconButton}
                  >
                    {rowBusy ? (
                      <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : org.is_active ? (
                      <EyeOff className="h-4 w-4" aria-hidden="true" />
                    ) : (
                      <Eye className="h-4 w-4" aria-hidden="true" />
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => remove(org)}
                    disabled={busy !== null || org.user_count > 0}
                    aria-label={`«${org.name}» устгах`}
                    title={org.user_count > 0 ? "Хэрэглэгчтэй тул устгах боломжгүй — нууж болно" : "Устгах"}
                    className={`${iconButton} hover:text-red-700`}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
