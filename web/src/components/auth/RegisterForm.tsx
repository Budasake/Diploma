"use client";

import { useId, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { GraduationCap, Presentation, type LucideIcon } from "lucide-react";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import { ORGANIZATION_KINDS, organizationKindLabel, type Organization } from "@/lib/types";
import FormAlert from "./FormAlert";
import FormField from "./FormField";
import SubmitButton from "./SubmitButton";

type SignupRole = "student" | "teacher";
type FieldErrors = Partial<Record<"organization" | "full_name" | "email" | "password" | "confirm", string>>;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const ROLE_CHOICES: { value: SignupRole; label: string; hint: string; icon: LucideIcon }[] = [
  { value: "student", label: "Оюутан", hint: "Хичээлд нэгдэж, асуулт асууна", icon: GraduationCap },
  { value: "teacher", label: "Багш", hint: "Хичээл үүсгэж, материал оруулна", icon: Presentation },
];

/** Check the form in the browser first, so obvious mistakes don't need a server round-trip. */
function validate(form: FormData): FieldErrors {
  const errors: FieldErrors = {};
  const name = String(form.get("full_name") ?? "").trim();
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  const confirm = String(form.get("confirm") ?? "");

  if (!form.get("organization_id")) errors.organization = "Байгууллагаа сонгоно уу.";
  if (name.length < 2) errors.full_name = "Нэрээ оруулна уу.";
  if (!EMAIL_RE.test(email)) errors.email = "Зөв имэйл хаяг оруулна уу.";
  if (password.length < 8) errors.password = "Нууц үг дор хаяж 8 тэмдэгттэй байна.";
  if (confirm !== password) errors.confirm = "Нууц үг таарахгүй байна.";
  return errors;
}

/** Sign-up: student or teacher, organization from the admin's list, name, email, password. */
export default function RegisterForm({ organizations }: { organizations: Organization[] | null }) {
  const router = useRouter();
  const orgId = useId();
  const [role, setRole] = useState<SignupRole>("student");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setFormError(null);

    const fieldErrors = validate(form);
    setErrors(fieldErrors);
    if (Object.keys(fieldErrors).length > 0) return;

    setPending(true);
    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          role,
          organization_id: Number(form.get("organization_id")),
          full_name: form.get("full_name"),
          email: form.get("email"),
          password: form.get("password"),
        }),
      });
      if (!res.ok) {
        setFormError(await errorMessageFrom(res));
        setPending(false);
        return;
      }
      // New accounts are logged in right away.
      router.replace(`/${role}`);
      router.refresh();
    } catch {
      setFormError(NETWORK_ERROR);
      setPending(false);
    }
  }

  const groups = ORGANIZATION_KINDS.map((kind) => ({
    kind,
    items: (organizations ?? []).filter((o) => o.kind === kind),
  })).filter((g) => g.items.length > 0);
  const noOrganizations = organizations !== null && organizations.length === 0;

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      {formError && <FormAlert message={formError} />}
      {organizations === null && (
        <FormAlert message="Байгууллагын жагсаалтыг ачаалж чадсангүй. Хуудсаа дахин ачаална уу." />
      )}
      {noOrganizations && <FormAlert message="Одоогоор бүртгэлтэй байгууллага алга. Админтай холбогдоно уу." />}

      <fieldset>
        <legend className="mb-1.5 block text-sm font-medium">Та хэн бэ?</legend>
        <div className="grid grid-cols-2 gap-3">
          {ROLE_CHOICES.map(({ value, label, hint, icon: Icon }) => {
            const active = role === value;
            return (
              <label
                key={value}
                className={`flex cursor-pointer flex-col gap-1 rounded-2xl border-2 p-3 transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary ${
                  active ? "border-primary bg-primary-soft" : "border-border bg-surface hover:border-primary/50"
                }`}
              >
                <input
                  type="radio"
                  name="role"
                  value={value}
                  checked={active}
                  onChange={() => setRole(value)}
                  className="sr-only"
                />
                <span className="flex items-center gap-2 font-semibold">
                  <Icon
                    className={`h-5 w-5 ${active ? "text-primary-soft-foreground" : "text-muted"}`}
                    aria-hidden="true"
                  />
                  {label}
                </span>
                <span className="text-xs leading-snug text-muted">{hint}</span>
              </label>
            );
          })}
        </div>
      </fieldset>

      <div>
        <label htmlFor={orgId} className="mb-1.5 block text-sm font-medium">
          {role === "teacher" ? "Ажилладаг байгууллага" : "Сургууль, байгууллага"}
        </label>
        <select
          id={orgId}
          name="organization_id"
          defaultValue=""
          disabled={!organizations?.length}
          aria-invalid={errors.organization ? true : undefined}
          aria-describedby={errors.organization ? `${orgId}-error` : `${orgId}-hint`}
          className={`w-full cursor-pointer rounded-xl border bg-surface px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary focus:ring-2 focus:ring-primary/30 disabled:cursor-not-allowed disabled:opacity-60 ${
            errors.organization ? "border-red-400/70" : "border-border"
          }`}
        >
          <option value="" disabled>
            Сонгоно уу…
          </option>
          {groups.map(({ kind, items }) => (
            <optgroup key={kind} label={organizationKindLabel[kind]}>
              {items.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.name}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
        {errors.organization ? (
          <p id={`${orgId}-error`} className="mt-1.5 text-xs text-red-700">
            {errors.organization}
          </p>
        ) : (
          <p id={`${orgId}-hint`} className="mt-1.5 text-xs text-muted">
            Жагсаалтад байхгүй бол админд хандана уу.
          </p>
        )}
      </div>

      <FormField label="Овог нэр" name="full_name" autoComplete="name" error={errors.full_name} placeholder="Б.Болд" />
      <FormField
        label="Имэйл"
        name="email"
        type="email"
        autoComplete="email"
        error={errors.email}
        placeholder="ner@must.edu.mn"
      />
      <FormField label="Нууц үг" name="password" type="password" autoComplete="new-password" error={errors.password} />
      <FormField
        label="Нууц үг давтах"
        name="confirm"
        type="password"
        autoComplete="new-password"
        error={errors.confirm}
      />
      <SubmitButton pending={pending}>
        {pending ? "Бүртгэж байна…" : role === "teacher" ? "Багшаар бүртгүүлэх" : "Оюутнаар бүртгүүлэх"}
      </SubmitButton>
    </form>
  );
}
