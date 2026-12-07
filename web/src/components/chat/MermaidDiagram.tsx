"use client";

import { useEffect, useId, useState } from "react";
import { LoaderCircle, Workflow } from "lucide-react";

/**
 * A ```mermaid block from an AI answer, drawn as a diagram. Mermaid is a big
 * library, so it is loaded only when an answer actually contains a diagram.
 * If the AI wrote invalid diagram code, the code is shown instead (nothing breaks).
 * Give the component `key={code}` so a changed diagram starts fresh.
 */
export default function MermaidDiagram({ code, streaming = false }: { code: string; streaming?: boolean }) {
  const id = `mmd-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const [svg, setSvg] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (streaming) return; // the code is still arriving
    let cancelled = false;
    (async () => {
      try {
        const mermaid = (await import("mermaid")).default;
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict", // no scripts / HTML from the diagram text
          theme: "base",
          fontFamily: "Inter, Arial, sans-serif",
          themeVariables: {
            primaryColor: "#E6F0FF",
            primaryBorderColor: "#1F6FE5",
            primaryTextColor: "#0F1B2D",
            lineColor: "#5B6B82",
            fontSize: "14px",
          },
        });
        await mermaid.parse(code); // throws on invalid code
        const { svg } = await mermaid.render(id, code);
        if (!cancelled) setSvg(svg);
      } catch {
        if (!cancelled) setFailed(true);
        document.getElementById(`d${id}`)?.remove(); // mermaid leaves an error box in <body>
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [code, id, streaming]);

  if (failed) {
    return (
      <figure className="my-3">
        <pre className="overflow-x-auto rounded-xl bg-slate-900 p-3 text-xs text-slate-100">
          <code>{code}</code>
        </pre>
        <figcaption className="mt-1 text-xs text-muted">Диаграммыг зурж чадсангүй — кодыг нь харуулав.</figcaption>
      </figure>
    );
  }

  if (!svg) {
    return (
      <div className="my-3 flex h-24 items-center justify-center gap-2 rounded-xl border border-dashed border-border bg-surface text-sm text-muted">
        {streaming ? (
          <Workflow className="h-4 w-4" aria-hidden="true" />
        ) : (
          <LoaderCircle className="h-4 w-4 animate-spin motion-reduce:animate-none" aria-hidden="true" />
        )}
        Диаграмм бэлтгэж байна…
      </div>
    );
  }

  return (
    <figure
      role="img"
      aria-label="Тайлбарын диаграмм"
      className="my-3 overflow-x-auto rounded-xl border border-border bg-surface p-3 [&_svg]:mx-auto [&_svg]:h-auto [&_svg]:max-w-full"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
