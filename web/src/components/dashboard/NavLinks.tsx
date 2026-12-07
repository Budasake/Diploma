"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookOpen, CalendarDays } from "lucide-react";
import type { Role } from "@/lib/types";

/** Main sections in the top bar; the current one is highlighted. */
export default function NavLinks({ role }: { role: Role }) {
  const pathname = usePathname();
  if (role === "admin") return null;
  const home = `/${role}`;
  const links = [
    { href: home, label: "Хичээлүүд", icon: BookOpen, active: !pathname.startsWith(`${home}/calendar`) },
    { href: `${home}/calendar`, label: "Хуанли", icon: CalendarDays, active: pathname.startsWith(`${home}/calendar`) },
  ];

  return (
    <nav aria-label="Үндсэн цэс" className="flex items-center gap-1">
      {links.map(({ href, label, icon: Icon, active }) => (
        <Link
          key={href}
          href={href}
          aria-current={active ? "page" : undefined}
          className={`inline-flex h-10 items-center gap-2 rounded-xl px-3 text-sm font-semibold transition-colors ${
            active
              ? "bg-primary-soft text-primary-soft-foreground"
              : "text-muted hover:bg-surface-2 hover:text-foreground"
          }`}
        >
          <Icon className="h-4 w-4" aria-hidden="true" />
          <span className="hidden sm:inline">{label}</span>
          <span className="sr-only sm:hidden">{label}</span>
        </Link>
      ))}
    </nav>
  );
}
