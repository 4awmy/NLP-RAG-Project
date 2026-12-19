"use client";

import { useEffect, useRef, useState } from "react";

import type { ClarificationPayload, ResumeValue } from "@/lib/types";

export function ClarifyBox({
  pending,
  onResume,
  disabled,
}: {
  pending: ClarificationPayload;
  onResume: (value: ResumeValue) => void;
  disabled: boolean;
}) {
  const root = useRef<HTMLDivElement>(null);
  const [clarification, setClarification] = useState("");

  useEffect(() => root.current?.focus(), []);

  return (
    <div
      ref={root}
      tabIndex={-1}
      role="region"
      aria-label="Clarification"
      className="mt-3 rounded-xl border border-route-clarify/50 bg-panel px-4 py-4"
    >
      <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-route-clarify">Clarification needed</p>
      <p className="mt-2 text-sm text-muted">Original question: <span className="text-text">{pending.question}</span></p>
      <p className="mt-2 font-medium">{pending.clarifying_question}</p>
      <label className="mt-3 block text-xs text-muted" htmlFor="clarification-answer">
        Code or error details
      </label>
      <textarea
        id="clarification-answer"
        value={clarification}
        onChange={(event) => setClarification(event.target.value)}
        disabled={disabled}
        rows={5}
        className="mt-1 w-full resize-y rounded-lg border border-line bg-raised p-3 font-mono text-sm outline-none focus:border-accent"
        placeholder="Paste the relevant C++ code or compiler/runtime error..."
        aria-describedby="clarification-answer-count"
      />
      <p id="clarification-answer-count" className="mt-1 text-right font-mono text-[11px] text-faint" aria-live="polite">
        {clarification.length} characters
      </p>
      <button
        type="button"
        onClick={() => onResume({ clarification })}
        disabled={disabled || !clarification.trim()}
        className="mt-3 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-black disabled:cursor-not-allowed disabled:opacity-40"
      >
        Send
      </button>
    </div>
  );
}
