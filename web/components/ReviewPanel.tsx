"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";

import type { ResumeValue, ReviewPayload } from "@/lib/types";

export function ReviewPanel({
  pending,
  onResume,
  disabled,
  role,
}: {
  pending: ReviewPayload;
  onResume: (value: ResumeValue) => void;
  disabled: boolean;
  role: "student" | "ta";
}) {
  const root = useRef<HTMLDivElement>(null);
  const [mode, setMode] = useState<"actions" | "edit" | "revise">("actions");
  const [editedAnswer, setEditedAnswer] = useState(pending.answer);
  const [feedback, setFeedback] = useState("");

  useEffect(() => root.current?.focus(), []);

  if (role !== "ta") {
    return (
      <div ref={root} tabIndex={-1} role="region" aria-label="Teaching assistant review" className="mt-3 rounded-xl border border-line-strong bg-panel px-4 py-4">
        <p className="font-medium">Waiting for a teaching assistant to review this answer.</p>
        <p className="mt-1 text-sm text-muted">Switch to TA to approve, edit, or request changes.</p>
      </div>
    );
  }

  const codeCheck = "ran" in pending.code_check ? pending.code_check : null;

  return (
    <div
      ref={root}
      tabIndex={-1}
      role="region"
      aria-label="Teaching assistant review"
    aria-live="polite"
      className="mt-3 rounded-xl border border-route-clarify/50 bg-panel px-4 py-4"
    >
      <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-route-clarify">TA review</p>
      {pending.low_confidence && (
        <p className="mt-3 rounded-lg border border-route-clarify/30 bg-route-clarify/10 px-3 py-2 text-sm">
          ⚠️ Low confidence: limited supporting material.
        </p>
      )}
      {mode === "actions" ? (
        <div className="markdown mt-3 max-h-72 overflow-y-auto rounded-lg border border-line p-3 text-sm">
          <ReactMarkdown rehypePlugins={[rehypeHighlight]}>{pending.answer}</ReactMarkdown>
        </div>
      ) : (
        <textarea
          value={mode === "edit" ? editedAnswer : feedback}
          onChange={(event) => mode === "edit" ? setEditedAnswer(event.target.value) : setFeedback(event.target.value)}
          rows={8}
          disabled={disabled}
          aria-label={mode === "edit" ? "Edited answer" : "Requested changes"}
          className="mt-3 w-full rounded-lg border border-line bg-raised p-3 font-mono text-sm outline-none focus:border-accent"
        />
      )}

      <div className="mt-3 text-xs text-muted">
        Compile: {codeCheck?.ran ? (codeCheck.ok ? "✅ passed" : "❌ failed") : "— not run"}
        {codeCheck?.ran && codeCheck.ok === false && codeCheck.errors && (
          <pre className="mt-2 max-h-32 overflow-auto rounded bg-raised p-2 text-bad">{codeCheck.errors}</pre>
        )}
      </div>

      {pending.sources.length > 0 && (
        <div className="mt-3 text-xs text-muted">
          Sources: {pending.sources.map((source) => `[${source.n}] ${source.title}`).join(" · ")}
        </div>
      )}

      {mode === "actions" ? (
        <div className="mt-4 flex flex-wrap gap-2">
          <button type="button" disabled={disabled} onClick={() => onResume({ action: "approve" })} className="rounded-lg bg-ok px-4 py-2 text-sm font-medium text-black disabled:opacity-40">
            Approve
          </button>
          <button type="button" disabled={disabled} onClick={() => setMode("edit")} className="rounded-lg border border-line-strong px-4 py-2 text-sm disabled:opacity-40">
            Edit
          </button>
          <button type="button" disabled={disabled} onClick={() => setMode("revise")} className="rounded-lg border border-bad/50 px-4 py-2 text-sm text-bad disabled:opacity-40">
            Request changes
          </button>
        </div>
      ) : (
        <div className="mt-3 flex gap-2">
          <button
            type="button"
            disabled={disabled || (mode === "edit" ? !editedAnswer.trim() : !feedback.trim())}
            onClick={() => mode === "edit"
              ? onResume({ action: "edit", edited_answer: editedAnswer })
              : onResume({ action: "revise", feedback })}
            className="rounded-lg bg-accent px-4 py-2 text-sm font-medium text-black disabled:opacity-40"
          >
            Save
          </button>
          <button type="button" onClick={() => setMode("actions")} className="rounded-lg border border-line px-4 py-2 text-sm">
            Cancel
          </button>
        </div>
      )}
    </div>
  );
}
