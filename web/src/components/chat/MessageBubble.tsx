import type { ReactNode } from "react";
import Link from "next/link";
import { AlertTriangle, BadgeCheck, BookOpen, Database, FileSearch, HelpCircle, MessageCircle, Sparkles } from "lucide-react";
import Markdown, { citationHref, citeHandler } from "@/components/chat/Markdown";
import type { ChatMessage, Citation, Route } from "@/lib/types";

/** How each router step is labelled. Shown only in the teacher's test chat (students see just the answer). */
const ROUTES: Record<Route, { label: string; icon: ReactNode; className: string }> = {
  rule: { label: "Шууд хариулт", icon: <MessageCircle className="h-3 w-3" />, className: "text-muted" },
  precomputed: { label: "Багшийн баталсан", icon: <BadgeCheck className="h-3 w-3" />, className: "text-blue-700" },
  faq: { label: "Багшийн хариулт", icon: <HelpCircle className="h-3 w-3" />, className: "text-blue-700" },
  cache: { label: "Өмнө хариулсан", icon: <Database className="h-3 w-3" />, className: "text-sky-700" },
  not_found: { label: "Материалд олдсонгүй", icon: <FileSearch className="h-3 w-3" />, className: "text-amber-800" },
  llm: { label: "AI · материалаас", icon: <Sparkles className="h-3 w-3" />, className: "text-primary-soft-foreground" },
  error: { label: "Алдаа", icon: <AlertTriangle className="h-3 w-3" />, className: "text-red-700" },
};

export function RouteBadge({ route }: { route: Route }) {
  const r = ROUTES[route];
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-medium ${r.className}`}>
      {r.icon}
      {r.label}
    </span>
  );
}

/** Two passages from the same page become one chip: "1, 2 · lab2.pdf · 1-р хуудас". */
function groupByPage(citations: Citation[]) {
  const groups = new Map<string, { key: string; numbers: number[]; c: Citation }>();
  for (const c of citations) {
    const key = `${c.material_id}:${c.page ?? ""}`;
    const group = groups.get(key);
    if (group) group.numbers.push(c.n);
    else groups.set(key, { key, numbers: [c.n], c });
  }
  return [...groups.values()];
}

export default function MessageBubble({
  message,
  basePath,
  streaming = false,
  showRoute = false,
  onCite,
}: {
  message: Pick<ChatMessage, "role" | "content" | "route" | "citations">;
  basePath: string;
  streaming?: boolean;
  showRoute?: boolean; // teacher's test chat: which router step answered
  onCite?: (c: Citation) => void;
}) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <p className="max-w-[85%] rounded-2xl rounded-br-md bg-primary px-4 py-2.5 break-words whitespace-pre-line text-white">
          {message.content}
        </p>
      </div>
    );
  }

  const citations = message.citations ?? [];
  return (
    <div className="flex justify-start">
      <div className="max-w-[92%] min-w-0 rounded-2xl rounded-tl-md bg-surface-2 px-4 py-3 sm:max-w-[85%]">
        {showRoute && message.route && (
          <div className="mb-1.5">
            <RouteBadge route={message.route} />
          </div>
        )}
        <Markdown
          text={message.content}
          citations={citations}
          basePath={basePath}
          streaming={streaming}
          onCite={onCite}
        />
        {citations.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {groupByPage(citations).map(({ key, numbers, c }) => (
              <Link
                key={key}
                href={citationHref(basePath, c)}
                onClick={citeHandler(c, onCite)}
                className="inline-flex max-w-full items-center gap-1.5 rounded-lg border border-border bg-surface px-2 py-1 text-xs text-muted hover:border-primary/40 hover:text-foreground"
              >
                <span className="font-semibold text-primary-soft-foreground">{numbers.join(", ")}</span>
                <BookOpen className="h-3 w-3 shrink-0" />
                <span className="truncate">{c.filename}</span>
                {c.page && <span className="shrink-0">· {c.page}-р хуудас</span>}
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
