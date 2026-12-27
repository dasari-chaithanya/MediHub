"use client";

import React, { Suspense, useEffect, useEffectEvent, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, BookOpen, Loader2, Phone, Send, Trash2 } from "lucide-react";
import { BookArt } from "@/components/art/page-art";
import AyuvaLogo from "@/components/art/AyuvaLogo";
import { Button } from "@/components/ui/button";
import { PageHero } from "@/components/ui/page-hero";
import { Dialog } from "@/components/ui/dialog";
import AssistantReply from "@/components/assistant/AssistantReply";
import { askAssistant, clearAssistantMessages, listAssistantMessages } from "@/lib/api";
import { cn } from "@/lib/utils";
import { AssistantMessage } from "@/types/assistant";
import styles from "@/components/ui/motion.module.css";

const EXAMPLES = [
  "I have a fever. What tablet can I take?",
  "What should I do right after a dog bite?",
  "What are the warning signs of dengue?",
];

export default function AssistantPage() {
  return (
    <Suspense>
      <Assistant />
    </Suspense>
  );
}

function Assistant() {
  const router = useRouter();
  const sent = useSearchParams().get("q");
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [topics, setTopics] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [question, setQuestion] = useState("");
  const [waitingFor, setWaitingFor] = useState<string | null>(null);
  const [partial, setPartial] = useState<AssistantMessage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isClearing, setIsClearing] = useState(false);
  const waitingRef = useRef<HTMLDivElement>(null);

  // A question typed on the home page is asked once, then leaves the address so a refresh doesn't ask it again
  const askSentQuestion = useEffectEvent(() => {
    if (!sent) return;
    router.replace("/assistant");
    ask(sent);
  });

  useEffect(() => {
    let isCurrent = true;
    listAssistantMessages()
      .then((data) => {
        if (!isCurrent) return;
        setMessages(data.messages);
        setTopics(data.topics);
      })
      .catch(() => isCurrent && setError("Your earlier questions couldn't be loaded. Is the server running?"))
      .finally(() => {
        if (!isCurrent) return;
        setIsLoading(false);
        askSentQuestion();
      });
    return () => {
      isCurrent = false;
    };
  }, []);

  useEffect(() => {
    // The question goes to the top once, and the answer grows below it
    if (waitingFor) waitingRef.current?.scrollIntoView({ block: "start" });
  }, [waitingFor]);

  async function ask(text: string) {
    const asked = text.trim();
    if (asked.length < 2 || waitingFor) return;
    setError(null);
    setQuestion("");
    setWaitingFor(asked);
    try {
      const reply = await askAssistant(asked, setPartial);
      setMessages((all) => [...all, reply]);
    } catch (e) {
      setQuestion(asked);
      setError(e instanceof Error ? e.message : "Something went wrong. Please try again.");
    } finally {
      setWaitingFor(null);
      setPartial(null);
    }
  }

  async function clear() {
    try {
      await clearAssistantMessages();
      setMessages([]);
      setError(null);
    } catch {
      setError("Your questions couldn't be deleted. Please try again.");
    } finally {
      setIsClearing(false);
    }
  }

  const isEmpty = !isLoading && !messages.length && !waitingFor;

  return (
    <div className="mx-auto flex min-h-full max-w-4xl flex-col gap-6">
      {isEmpty || isLoading ? (
        <PageHero
          title="AI Assistant"
          text="It answers from Indian health ministry, WHO and NHS advice. It isn't a doctor."
          art={<BookArt />}
        />
      ) : (
        <div className="flex items-center gap-4">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-brand-light">
            <AyuvaLogo className="h-9 w-9" />
          </span>
          <div className="min-w-0 flex-1">
            <h1 className="text-xl font-extrabold tracking-tight text-text-primary">AI Assistant</h1>
            <p className="text-sm text-text-secondary">It answers from Indian health ministry, WHO and NHS advice. It isn&apos;t a doctor.</p>
          </div>
          {messages.length > 0 && (
            <Button variant="outline" className="shrink-0 gap-2 px-3 sm:px-4" disabled={!!waitingFor} onClick={() => setIsClearing(true)}>
              <Trash2 className="h-4 w-4" /> <span className="sr-only sm:not-sr-only">Clear chat</span>
            </Button>
          )}
        </div>
      )}

      <Dialog
        open={isClearing}
        title="Delete this chat?"
        description="All your questions and their answers will be deleted. This can't be undone."
        onClose={() => setIsClearing(false)}
      >
        <div className="flex gap-3">
          <Button variant="destructive" onClick={clear}>Delete all</Button>
          <Button variant="outline" onClick={() => setIsClearing(false)}>Keep</Button>
        </div>
      </Dialog>

      <div className="flex-1 space-y-8">
        {isLoading && <p className="text-sm text-text-secondary">Loading your questions…</p>}

        {isEmpty && (
          <div className="space-y-6">
            <h2 className="text-lg font-bold text-text-primary">Try one of these</h2>
            <div className="grid gap-3 md:grid-cols-3">
              {EXAMPLES.map((example, i) => (
                <div key={example} className={styles.rise} style={{ "--order": i + 1 } as React.CSSProperties}>
                  <button
                    onClick={() => ask(example)}
                    className={cn(styles.tile, "group flex h-full w-full cursor-pointer items-center gap-3 rounded-3xl border border-border bg-surface p-5 text-left text-sm font-bold leading-snug text-text-primary")}
                  >
                    <span className="flex-1">{example}</span>
                    <ArrowRight className="h-5 w-5 shrink-0 text-brand transition-transform group-hover:translate-x-1" />
                  </button>
                </div>
              ))}
            </div>
            {topics.length > 0 && (
              <p className="flex gap-3 rounded-3xl bg-brand-light p-5 text-sm leading-relaxed text-text-secondary">
                <BookOpen className="mt-0.5 h-5 w-5 shrink-0 text-brand" />
                <span>It can answer about {topics.slice(0, -1).join(", ")} and {topics.at(-1)}.</span>
              </p>
            )}
          </div>
        )}

        {messages.map((message, i) => (
          <div key={message.message_id ?? `unsaved-${i}`} className="space-y-4">
            <Question text={message.question} />
            <AssistantReply message={message} />
          </div>
        ))}

        {waitingFor && (
          <div ref={waitingRef} className="min-h-[60vh] scroll-mt-4 space-y-4">
            <div className="animate-slide-up">
              <Question text={waitingFor} />
            </div>
            {partial ? (
              <AssistantReply message={partial} />
            ) : (
              <p role="status" className="flex items-center gap-2 text-sm text-text-secondary">
                <Loader2 className="h-4 w-4 animate-spin text-brand" /> Checking your question…
              </p>
            )}
          </div>
        )}
      </div>

      <div className="sticky -bottom-4 space-y-2 bg-background pb-4 pt-3 sm:-bottom-6 md:-bottom-8">
        {error && <p role="alert" className="text-sm font-medium text-danger">{error}</p>}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(question);
          }}
          className="flex items-center gap-2 rounded-full border border-border-strong bg-surface p-1.5 pl-5 transition-shadow focus-within:border-brand focus-within:ring-4 focus-within:ring-brand-light"
        >
          <input
            aria-label="Your question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            maxLength={500}
            placeholder="Ask a health question"
            className="h-11 min-w-0 flex-1 bg-transparent text-base text-text-primary placeholder:text-text-muted"
            style={{ outline: "none" }} // the whole box shows the focus instead
          />
          <Button type="submit" className="h-11 w-11 shrink-0 rounded-full p-0" aria-label="Ask" disabled={!!waitingFor || question.trim().length < 2}>
            <Send className="h-4 w-4" />
          </Button>
        </form>
        <a href="tel:112" className="inline-flex items-center gap-1.5 px-2 py-1 text-sm font-bold text-danger">
          <Phone className="h-4 w-4" /> In an emergency, call 112
        </a>
      </div>
    </div>
  );
}

function Question({ text }: { text: string }) {
  return (
    <p className="ml-auto w-fit max-w-[85%] break-words rounded-3xl rounded-br-md bg-brand-dark px-5 py-3 text-sm font-medium leading-relaxed text-white">
      {text}
    </p>
  );
}
