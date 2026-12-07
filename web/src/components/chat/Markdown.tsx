"use client";

import { useState, type MouseEvent } from "react";
import Link from "next/link";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkBreaks from "remark-breaks";
import remarkGfm from "remark-gfm";
import { Check, Copy } from "lucide-react";
import MermaidDiagram from "./MermaidDiagram";
import type { Citation } from "@/lib/types";

const CITE = "#cite-";

/**
 * "… [1, 2]" → "… [1](#cite-1)[2](#cite-2)" so the Markdown renderer gives us links we
 * can turn into citation chips. Code blocks (``` … ```) are left alone.
 */
function linkCitations(text: string): string {
  return text
    .split(/(```[\s\S]*?(?:```|$))/g)
    .map((part, i) =>
      i % 2 === 1
        ? part
        : part.replace(/\[(\d{1,2}(?:\s*,\s*\d{1,2})*)\](?!\()/g, (_, nums: string) =>
            nums
              .split(",")
              .map((n) => `[${n.trim()}](${CITE}${n.trim()})`)
              .join(""),
          ),
    )
    .join("");
}

export function citationHref(basePath: string, c: Citation) {
  return `${basePath}/materials/${c.material_id}${c.page ? `?page=${c.page}` : ""}`;
}

/** Wide screens with a side panel: open a PDF page there instead of leaving the chat. */
export function citeHandler(c: Citation, onCite?: (c: Citation) => void) {
  return (e: MouseEvent<HTMLAnchorElement>) => {
    if (!onCite || !c.page || !window.matchMedia("(min-width: 1280px)").matches) return;
    e.preventDefault();
    onCite(c);
  };
}

const chip =
  "mx-0.5 inline-flex h-4 min-w-4 items-center justify-center rounded bg-primary-soft px-1 align-super text-[10px] font-semibold text-primary-soft-foreground no-underline";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        await navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 1500);
      }}
      aria-label={copied ? "Хуулсан" : "Код хуулах"}
      className="absolute top-2 right-2 flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg text-slate-300 transition-colors hover:bg-white/10 hover:text-white"
    >
      {copied ? <Check className="h-4 w-4" aria-hidden="true" /> : <Copy className="h-4 w-4" aria-hidden="true" />}
    </button>
  );
}

/**
 * An AI answer as formatted text: bold, lists, tables, code (with a copy button),
 * mermaid diagrams, and [n] citation links. Raw HTML in the answer is not rendered.
 */
export default function Markdown({
  text,
  citations,
  basePath,
  streaming = false,
  onCite,
}: {
  text: string;
  citations: Citation[];
  basePath: string;
  streaming?: boolean;
  onCite?: (c: Citation) => void;
}) {
  const byN = new Map(citations.map((c) => [c.n, c]));

  const components: Components = {
    a({ href, children }) {
      if (href?.startsWith(CITE)) {
        const n = Number(href.slice(CITE.length));
        const c = byN.get(n);
        if (!c) return streaming ? <span className={chip}>{n}</span> : null; // citations arrive at the end
        return (
          <Link
            href={citationHref(basePath, c)}
            onClick={citeHandler(c, onCite)}
            title={`${c.filename}${c.page ? `, ${c.page}-р хуудас` : ""}`}
            aria-label={`Эх сурвалж ${n}: ${c.filename}${c.page ? `, ${c.page}-р хуудас` : ""}`}
            className={`${chip} transition-colors hover:bg-primary hover:text-white`}
          >
            {n}
          </Link>
        );
      }
      return (
        <a href={href} target="_blank" rel="noopener noreferrer nofollow" className="text-primary underline">
          {children}
        </a>
      );
    },
    p: ({ children }) => <p className="my-2 first:mt-0 last:mb-0">{children}</p>,
    ul: ({ children }) => <ul className="my-2 list-disc space-y-1 pl-5 marker:text-primary">{children}</ul>,
    ol: ({ children }) => (
      <ol className="my-2 list-decimal space-y-1 pl-5 marker:font-semibold marker:text-primary">{children}</ol>
    ),
    h1: ({ children }) => <h3 className="mt-4 mb-1.5 text-base font-bold first:mt-0">{children}</h3>,
    h2: ({ children }) => <h3 className="mt-4 mb-1.5 text-base font-bold first:mt-0">{children}</h3>,
    h3: ({ children }) => <h3 className="mt-4 mb-1.5 text-base font-bold first:mt-0">{children}</h3>,
    h4: ({ children }) => <h4 className="mt-3 mb-1 font-semibold first:mt-0">{children}</h4>,
    strong: ({ children }) => <strong className="font-semibold text-foreground">{children}</strong>,
    blockquote: ({ children }) => (
      <blockquote className="my-2 border-l-4 border-primary/40 pl-3 text-muted">{children}</blockquote>
    ),
    hr: () => <hr className="my-3 border-border" />,
    table: ({ children }) => (
      <div className="my-3 overflow-x-auto rounded-xl border border-border bg-surface">
        <table className="w-full text-left text-sm">{children}</table>
      </div>
    ),
    thead: ({ children }) => <thead className="bg-primary-soft text-primary-soft-foreground">{children}</thead>,
    th: ({ children }) => <th className="px-3 py-2 font-semibold whitespace-nowrap">{children}</th>,
    td: ({ children }) => <td className="border-t border-border px-3 py-2 align-top">{children}</td>,
    pre: ({ children }) => <>{children}</>, // code blocks are drawn by `code` below
    code({ className, children }) {
      const lang = /language-([\w-]+)/.exec(className ?? "")?.[1];
      const source = String(children ?? "").replace(/\n$/, "");
      if (lang === "mermaid") return <MermaidDiagram key={source} code={source} streaming={streaming} />;
      const block = lang !== undefined || source.includes("\n");
      if (!block) {
        return (
          <code className="rounded bg-surface px-1.5 py-0.5 font-mono text-[0.9em] text-foreground">{children}</code>
        );
      }
      return (
        <div className="relative my-3">
          {lang && (
            <span className="absolute top-2 left-3 text-[11px] font-medium tracking-wide text-slate-400 uppercase">
              {lang}
            </span>
          )}
          {!streaming && <CopyButton text={source} />}
          <pre
            className={`overflow-x-auto rounded-xl bg-slate-900 p-3 text-sm leading-relaxed text-slate-100 ${lang ? "pt-8" : ""}`}
          >
            <code className="font-mono">{source}</code>
          </pre>
        </div>
      );
    },
  };

  return (
    <div className="leading-relaxed break-words">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkBreaks]} components={components}>
        {linkCitations(text)}
      </ReactMarkdown>
      {streaming && (
        <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-primary align-middle motion-reduce:animate-none" />
      )}
    </div>
  );
}
