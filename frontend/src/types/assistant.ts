export interface AssistantSource {
  number: number;
  title: string;
  /** Missing for a web page */
  pages: string | null;
  url: string | null;
  excerpt: string;
}

export interface AssistantPoint {
  text: string;
  /** Missing on first-aid steps */
  sources?: number[];
}

export interface AssistantMessage {
  /** null when the message isn't stored */
  message_id: number | null;
  asked_at: string | null;
  question: string;
  /** "writing" until the answer is finished; "ready" for a fixed answer; "chat" for a greeting; "steps" when there are only first-aid steps */
  kind: "writing" | "ready" | "chat" | "answer" | "steps" | "refused" | "urgent";
  /** Shown first, in red, when the question sounds like an emergency */
  urgent: string | null;
  message: string | null;
  /** The direct answer in one sentence, for "ready" only */
  answer?: string | null;
  /** Fixed first-aid steps, not written by the AI. Missing in chats saved before this was added. */
  first_steps?: { title: string; points: AssistantPoint[] } | null;
  points: AssistantPoint[];
  sources: AssistantSource[];
}
