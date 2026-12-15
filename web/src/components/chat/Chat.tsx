"use client";

import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { BookOpen, CornerDownRight, FlaskConical, GraduationCap, ExternalLink, LoaderCircle, MessageSquare, MessageSquarePlus, Presentation, SendHorizontal, Sparkles, Trash2, X } from "lucide-react";
import MessageBubble from "@/components/chat/MessageBubble";
import PracticeCard from "@/components/chat/PracticeCard";
import FormAlert from "@/components/auth/FormAlert";
import { NETWORK_ERROR, errorMessageFrom } from "@/lib/api-errors";
import type { ChatMessage, ChatScope, ChatStarters, Citation, Conversation, ConversationDetail, PracticeQuestion, Route } from "@/lib/types";


type Draft = { content: string; route: Route | null };

// Chat categories: which files the answer is searched in (the FAQ belongs to «Ном»).
// A conversation stays in the category it started in; picking another opens a new chat.
type Scope = ChatScope;
const SCOPES: { value: Scope; label: string; hint: string; icon: typeof BookOpen }[] = [
  { value: "book", label: "Ном", hint: "Хичээлийн ном, хөтөлбөрөөс", icon: BookOpen },
  { value: "lecture", label: "Лекц", hint: "Лекцийн материалаас", icon: Presentation },
  { value: "lab", label: "Лаборатори", hint: "Лаборатори, бие даалтаас", icon: FlaskConical },
];

function ScopeIcon({ scope }: { scope: Scope | null }) {
  const Icon = SCOPES.find((x) => x.value === scope)?.icon ?? MessageSquare;
  return <Icon className="h-3.5 w-3.5 shrink-0 opacity-70" aria-hidden="true" />;
}

function ScopePicker({ scope, onChange, compact = false }: { scope: Scope; onChange: (s: Scope) => void; compact?: boolean }) {
  return (
    <div role="radiogroup" aria-label="Хаанаас асуух вэ" className={compact ? "flex gap-1.5" : "space-y-1"}>
      {SCOPES.map(({ value, label, hint, icon: Icon }) => {
        const active = value === scope;
        return (
          <button
            key={value}
            type="button"
            role="radio"
            aria-checked={active}
            onClick={() => onChange(value)}
            title={hint}
            className={`flex cursor-pointer items-center gap-2 rounded-xl text-sm transition-colors ${
              compact ? "px-2.5 py-1.5" : "w-full px-3 py-2"
            } ${active ? "bg-primary text-white" : "text-muted hover:bg-surface-2 hover:text-foreground"}`}
          >
            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span className={compact ? "" : "flex-1 text-left"}>{label}</span>
          </button>
        );
      })}
    </div>
  );
}

/**
 * The course chat. Sends the question to POST /api/courses/{id}/chat and reads the
 * answer as a stream of Server-Sent Events (meta → route → delta… → done), so the
 * text appears while the AI is still writing.
 */
export default function Chat({
  courseId,
  basePath,
  conversations: initialConversations,
  initial,
  showRoutes = false,
}: {
  courseId: number;
  basePath: string; // e.g. /student/courses/3 — citations link to {basePath}/materials/…
  conversations: Conversation[];
  initial: ConversationDetail | null;
  showRoutes?: boolean; // teacher's test chat shows which router step answered
}) {
  const [conversations, setConversations] = useState(initialConversations);
  const [conversationId, setConversationId] = useState<number | null>(initial?.id ?? null);
  const [messages, setMessages] = useState<ChatMessage[]>(initial?.messages ?? []);
  const [draft, setDraft] = useState<Draft | null>(null); // the answer being streamed
  const [input, setInput] = useState("");
  const [scope, setScope] = useState<Scope>(initial?.scope ?? "book"); // a new chat starts with the course book
  const [starters, setStarters] = useState<ChatStarters | null>(null); // example questions per category
  const [error, setError] = useState<string | null>(null);
  const [source, setSource] = useState<Citation | null>(null); // PDF page open beside the chat
  // Follow-up questions under the newest answer (built by the backend from approved content).
  const [suggestions, setSuggestions] = useState<string[]>([]);
  // «Өөрийгөө шалгах» question about the newest answer's cited pages.
  // Offered as a button; the card opens only when the student asks for it.
  const [practice, setPractice] = useState<PracticeQuestion | null>(null);
  const [practiceOpen, setPracticeOpen] = useState(false);
  const shownPractice = useRef<Set<number>>(new Set()); // questions already opened in this conversation
  const bottomRef = useRef<HTMLDivElement>(null);
  const busy = draft !== null;

  useEffect(() => {
    fetch(`/api/courses/${courseId}/chat/starters`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data: ChatStarters | null) => setStarters(data))
      .catch(() => setStarters(null));
  }, [courseId]);

  // Another category = another chat: the current one stays in the history list.
  function changeScope(next: Scope) {
    if (next === scope || busy) return;
    setScope(next);
    if (conversationId !== null || messages.length > 0) newConversation();
  }

  // Keep the newest message in view.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, draft?.content, suggestions, practice, practiceOpen]);

  function openConversation(id: number | null) {
    window.history.replaceState(null, "", id ? `?c=${id}` : "?");
  }

  async function load(id: number) {
    setError(null);
    const res = await fetch(`/api/courses/${courseId}/conversations/${id}`);
    if (!res.ok) return setError(await errorMessageFrom(res));
    const detail = (await res.json()) as ConversationDetail;
    setConversationId(detail.id);
    setMessages(detail.messages);
    if (detail.scope) setScope(detail.scope);
    setSuggestions([]);
    setPractice(null);
    shownPractice.current = new Set();
    openConversation(detail.id);
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setSuggestions([]);
    setPractice(null);
    shownPractice.current = new Set();
    setError(null);
    openConversation(null);
  }

  async function remove(c: Conversation) {
    if (!confirm(`«${c.title}» яриаг устгах уу?`)) return;
    const res = await fetch(`/api/courses/${courseId}/conversations/${c.id}`, { method: "DELETE" });
    if (!res.ok) return setError(await errorMessageFrom(res));
    setConversations((list) => list.filter((x) => x.id !== c.id));
    if (c.id === conversationId) newConversation();
  }

  async function send(text: string) {
    const question = text.trim();
    if (!question || busy) return;
    setError(null);
    setInput("");
    setSuggestions([]);
    setPractice(null);
    const tempId = -Date.now();
    setMessages((m) => [
      ...m,
      { id: tempId, role: "user", content: question, route: null, citations: null, created_at: new Date().toISOString() },
    ]);
    setDraft({ content: "", route: null });

    try {
      const res = await fetch(`/api/courses/${courseId}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question, conversation_id: conversationId, scope }),
      });
      if (!res.ok || !res.body) {
        setError(await errorMessageFrom(res));
        setMessages((m) => m.filter((x) => x.id !== tempId));
        setInput(question);
        return;
      }

      // Read the event stream: blocks separated by a blank line, "event:" + "data:".
      const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      let content = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += value;
        let end;
        while ((end = buffer.indexOf("\n\n")) !== -1) {
          const block = buffer.slice(0, end);
          buffer = buffer.slice(end + 2);
          const event = block.match(/^event: (.*)$/m)?.[1];
          const data = JSON.parse(block.match(/^data: (.*)$/m)?.[1] ?? "{}");
          if (event === "meta" && conversationId === null) {
            setConversationId(data.conversation_id);
            openConversation(data.conversation_id);
            setConversations((list) => [
              { id: data.conversation_id, title: question.slice(0, 120), scope, created_at: "", updated_at: "" },
              ...list,
            ]);
          } else if (event === "route") {
            setDraft((d) => ({ content: d?.content ?? "", route: data.route }));
          } else if (event === "delta") {
            content += data.text;
            setDraft((d) => ({ route: d?.route ?? null, content }));
          } else if (event === "done") {
            setMessages((m) => [...m, data.message as ChatMessage]);
            setSuggestions(Array.isArray(data.suggestions) ? (data.suggestions as string[]) : []);
            const next = (data.practice as PracticeQuestion | null) ?? null;
            // Don't offer a question the student already opened in this conversation.
            setPractice(next && !shownPractice.current.has(next.id) ? next : null);
            setPracticeOpen(false);
          }
        }
      }
    } catch {
      setError(NETWORK_ERROR);
    } finally {
      setDraft(null);
    }
  }

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    send(input);
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter sends, Shift+Enter makes a new line.
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send(input);
    }
  }

  return (
    <div className={`grid gap-6 lg:grid-cols-[15rem_1fr] ${source ? "xl:grid-cols-[15rem_minmax(0,1fr)_26rem]" : ""}`}>
      {/* Conversation list */}
      <aside className="hidden min-w-0 lg:block">
        <p className="mb-1.5 px-1 text-xs font-semibold uppercase tracking-wide text-muted">Хаанаас асуух вэ</p>
        <ScopePicker scope={scope} onChange={changeScope} />
        <p className="mb-1.5 mt-5 px-1 text-xs font-semibold uppercase tracking-wide text-muted">Ярианы түүх</p>
        <button
          type="button"
          onClick={newConversation}
          className="flex w-full items-center gap-2 rounded-xl border border-border px-3 py-2 text-sm hover:bg-surface-2"
        >
          <MessageSquarePlus className="h-4 w-4" /> Шинэ яриа
        </button>
        <ul className="mt-3 space-y-1">
          {conversations.map((c) => (
            <li key={c.id} className="group flex items-center">
              <button
                type="button"
                onClick={() => load(c.id)}
                title={SCOPES.find((x) => x.value === c.scope)?.label}
                className={`flex min-w-0 flex-1 items-center gap-2 rounded-lg px-3 py-2 text-left text-sm ${
                  c.id === conversationId ? "bg-surface-2 text-foreground" : "text-muted hover:bg-surface-2/60"
                }`}
              >
                <ScopeIcon scope={c.scope} />
                <span className="min-w-0 flex-1 truncate">{c.title}</span>
              </button>
              <button
                type="button"
                onClick={() => remove(c)}
                aria-label={`«${c.title}» яриаг устгах`}
                className="rounded-lg p-1.5 text-muted opacity-0 group-hover:opacity-100 hover:text-red-700 focus:opacity-100"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </li>
          ))}
        </ul>
      </aside>

      {/* Messages + input */}
      {/* Inline height: Tailwind did not generate arbitrary vh classes here (see CLAUDE.md). */}
      <section style={{ height: "calc(100dvh - 17rem)", minHeight: "28rem" }} className="glass flex min-w-0 flex-col rounded-2xl">
        <div className="flex items-center justify-between gap-2 border-b border-border px-3 py-2 lg:hidden">
          <ScopePicker scope={scope} onChange={changeScope} compact />
          <button
            type="button"
            onClick={newConversation}
            aria-label="Шинэ яриа"
            title="Шинэ яриа"
            className="shrink-0 rounded-lg p-2 text-muted hover:bg-surface-2 hover:text-foreground"
          >
            <MessageSquarePlus className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto px-4 py-5 sm:px-6">
          {messages.length === 0 && !busy && (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary text-white">
                <Sparkles className="h-6 w-6" />
              </span>
              <p className="mt-4 font-medium">{SCOPES.find((x) => x.value === scope)?.hint} асуугаарай</p>
              <p className="mt-1 max-w-sm text-sm text-muted">
                Хариулт бүр хаанаас авсныг (файл, хуудас) харуулна. Материалд байхгүй зүйлийг зохиохгүй.
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {(starters?.[scope] ?? []).map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => send(q)}
                    className="rounded-full border border-border px-3 py-1.5 text-sm text-muted hover:bg-surface-2 hover:text-foreground"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) => (
            <MessageBubble key={m.id} message={m} basePath={basePath} showRoute={showRoutes} onCite={setSource} />
          ))}
          {draft &&
            (draft.content ? (
              <MessageBubble
                message={{ role: "assistant", content: draft.content, route: draft.route, citations: null }}
                basePath={basePath}
                showRoute={showRoutes}
                streaming
              />
            ) : (
              <div className="flex items-center gap-2 text-sm text-muted">
                <LoaderCircle className="h-4 w-4 animate-spin" />
                {draft.route === "llm" ? "Материалаас хайж, хариулт бичиж байна…" : "Хайж байна…"}
              </div>
            ))}
          {!busy && practice && practiceOpen && (
            <PracticeCard
              key={practice.id}
              courseId={courseId}
              basePath={basePath}
              practice={practice}
              onCite={setSource}
            />
          )}
          {!busy && (suggestions.length > 0 || (practice && !practiceOpen)) && (
            <div className="pl-1">
              <p className="mb-1.5 text-xs font-medium text-muted">Дараа нь:</p>
              <div className="flex flex-wrap gap-2">
                {practice && !practiceOpen && (
                  <button
                    type="button"
                    onClick={() => {
                      shownPractice.current.add(practice.id);
                      setPracticeOpen(true);
                    }}
                    className="inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-full bg-primary-soft px-3.5 py-1.5 text-left text-sm font-semibold text-primary-soft-foreground transition-colors hover:bg-primary hover:text-white"
                  >
                    <GraduationCap className="h-4 w-4 shrink-0" aria-hidden="true" />
                    Өөрийгөө шалгах
                  </button>
                )}
                {suggestions.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => send(q)}
                    className="inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-full border border-primary/30 bg-surface px-3.5 py-1.5 text-left text-sm text-primary-soft-foreground transition-colors hover:border-primary hover:bg-primary-soft"
                  >
                    <CornerDownRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {error && (
          <div className="px-4 pb-2">
            <FormAlert message={error} />
          </div>
        )}

        <form onSubmit={onSubmit} className="flex items-end gap-2 border-t border-border p-3">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            rows={1}
            maxLength={2000}
            placeholder="Асуултаа бичнэ үү…"
            aria-label="Асуулт"
            className="max-h-40 min-h-[2.75rem] flex-1 resize-none rounded-xl border border-border bg-surface px-4 py-2.5 outline-none focus:border-primary focus:ring-2 focus:ring-primary/30"
          />
          <button
            type="submit"
            disabled={busy || !input.trim()}
            aria-label="Илгээх"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary text-white hover:bg-primary-hover disabled:opacity-50"
          >
            {busy ? <LoaderCircle className="h-5 w-5 animate-spin" /> : <SendHorizontal className="h-5 w-5" />}
          </button>
        </form>
      </section>

      {/* The cited PDF page, beside the chat (wide screens only; elsewhere the link opens the viewer page). */}
      {source && (
        <aside
          aria-label="Эх сурвалж"
          style={{ height: "calc(100dvh - 17rem)", minHeight: "28rem" }}
          className="glass hidden min-w-0 flex-col rounded-2xl xl:flex"
        >
          <div className="flex items-center gap-2 border-b border-border px-4 py-3">
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-semibold">{source.filename}</span>
              <span className="block text-xs text-muted">{source.page}-р хуудас</span>
            </span>
            <a
              href={`${basePath}/materials/${source.material_id}?page=${source.page}`}
              aria-label="Бүтэн хуудсаар нээх"
              title="Бүтэн хуудсаар нээх"
              className="rounded-lg p-2 text-muted hover:bg-surface-2 hover:text-foreground"
            >
              <ExternalLink className="h-4 w-4" />
            </a>
            <button
              type="button"
              onClick={() => setSource(null)}
              aria-label="Хаах"
              className="rounded-lg p-2 text-muted hover:bg-surface-2 hover:text-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <iframe
            key={`${source.material_id}-${source.page}`}
            src={`/api/courses/${courseId}/materials/${source.material_id}/file#page=${source.page}`}
            title={`${source.filename}, ${source.page}-р хуудас`}
            className="min-h-0 w-full flex-1 rounded-b-2xl bg-white"
          />
        </aside>
      )}
    </div>
  );
}
