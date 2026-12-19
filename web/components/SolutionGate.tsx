"use client";

import { useEffect, useRef } from "react";

import type { ResumeValue, SolutionGatePayload } from "@/lib/types";

export function SolutionGate({
  pending,
  onResume,
  disabled,
}: {
  pending: SolutionGatePayload;
  onResume: (value: ResumeValue) => void;
  disabled: boolean;
}) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => root.current?.focus(), []);

  return (
    <div
      ref={root}
      tabIndex={-1}
      role="region"
      aria-label="Solution gate"
      className="mt-3 rounded-xl border border-accent/50 bg-panel px-4 py-4"
    >
      <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-accent">Solution gate</p>
      <p className="mt-2 font-medium">
        You haven&apos;t tried any hints for this problem yet. Want one first?
      </p>
      <p className="mt-1 text-sm text-muted" aria-live="polite">
        {pending.problem} · current hint level {pending.hint_level}
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => onResume({ choice: "hint" })}
          disabled={disabled}
          className="rounded-lg border border-accent px-4 py-2 text-sm hover:bg-accent-soft disabled:opacity-40"
        >
          💡 Hint first
        </button>
        <button
          type="button"
          onClick={() => onResume({ choice: "full" })}
          disabled={disabled}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-medium text-black disabled:opacity-40"
        >
          📄 Full solution
        </button>
      </div>
    </div>
  );
}
