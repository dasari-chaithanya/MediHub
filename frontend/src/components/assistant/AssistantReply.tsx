import React from "react";
import { AlertTriangle, ExternalLink, Loader2 } from "lucide-react";
import { AssistantMessage, AssistantPoint, AssistantSource } from "@/types/assistant";

/** One reply: the emergency warning, the direct answer, first-aid steps, then points and the guideline pages. */
export default function AssistantReply({ message }: { message: AssistantMessage }) {
  const { urgent, message: note, answer, first_steps: firstSteps, points, sources, kind } = message;
  // Only what the AI wrote is marked and numbered. Ready answers and first-aid steps are fixed text.
  const isByAI = kind !== "ready" && points.length > 0;

  const text = (note || answer || points.length > 0) && (
    <div className="rounded-3xl border border-border bg-surface p-5 sm:p-6 space-y-4 text-sm text-text-primary leading-relaxed">
      {note && <p>{note}</p>}
      {answer && <p className="text-base font-bold">{answer}</p>}
      {points.length > 0 && <Points points={points} isNumbered={isByAI} />}
      {isByAI && <p className="text-xs text-text-secondary">Written by AI, so it can be wrong. Check with a doctor.</p>}
    </div>
  );
  const steps = firstSteps && (
    <div className="rounded-3xl bg-brand-light p-5 sm:p-6 space-y-3 text-sm text-text-primary leading-relaxed">
      <h3 className="text-base font-bold text-brand-dark">{firstSteps.title}</h3>
      <Points points={firstSteps.points} isNumbered={false} />
    </div>
  );

  return (
    <div className="space-y-3">
      {urgent && (
        <div role="alert" className="flex gap-3 rounded-3xl border border-danger/30 bg-danger-light p-5 text-sm font-semibold text-danger">
          <AlertTriangle className="w-5 h-5 shrink-0" />
          <p>{urgent}</p>
        </div>
      )}

      {/* A fixed answer comes first. The AI's points come after the steps, which must not move while it writes. */}
      {answer ? text : steps}
      {answer ? steps : text}

      {kind === "writing" && (
        <p role="status" className="flex items-center gap-2 text-sm text-text-secondary">
          <Loader2 className="w-4 h-4 animate-spin text-brand" />
          {points.length > 0 ? "Still writing…" : "Reading the guidelines. This can take a minute."}
        </p>
      )}

      {kind !== "writing" && sources.length > 0 && (
        <Sources sources={sources} isNumbered={isByAI} />
      )}
    </div>
  );
}

function Points({ points, isNumbered }: { points: AssistantPoint[]; isNumbered: boolean }) {
  return (
    <ul className="space-y-2.5 list-disc pl-5 marker:text-brand">
      {points.map((point, i) => (
        <li key={i}>
          {point.text}
          {isNumbered && point.sources && (
            <span className="text-xs font-bold text-brand whitespace-nowrap"> {point.sources.map((n) => `[${n}]`).join(" ")}</span>
          )}
        </li>
      ))}
    </ul>
  );
}

function Sources({ sources, isNumbered }: { sources: AssistantSource[]; isNumbered: boolean }) {
  return (
    <details className="px-2 text-sm">
      <summary className="w-fit cursor-pointer font-bold text-text-secondary hover:text-text-primary">
        Sources ({sources.length})
      </summary>
      <ul className="mt-2 space-y-2">
        {sources.map((source) => {
          const name = source.pages ? `${source.title}, page ${source.pages}` : source.title;
          return (
            <li key={source.number} className="text-text-secondary leading-relaxed break-words">
              {isNumbered && <span className="font-bold text-brand">[{source.number}] </span>}
              {source.url ? (
                <a href={source.url} target="_blank" rel="noopener noreferrer" className="font-medium text-brand hover:underline">
                  {name} <ExternalLink className="inline h-3 w-3" aria-hidden />
                </a>
              ) : (
                <span className="font-medium text-text-primary">{name}</span>
              )}
            </li>
          );
        })}
      </ul>
    </details>
  );
}
