import type { Metadata } from "next";
import Link from "next/link";
import AyuvaLogo from "@/components/art/AyuvaLogo";
import { PageHero } from "@/components/ui/page-hero";

export const metadata: Metadata = { title: "How Ayuva keeps your data" };

const PARTS: { title: string; points: string[] }[] = [
  {
    title: "What is stored encrypted",
    points: [
      "Your health profile, the files in your Health Locker, your Wellness check-ins, your medicine cabinet and your chat with the assistant.",
      "The key is kept on the computer that runs Ayuva, so whoever looks after that computer could open them.",
    ],
  },
  {
    title: "What is stored without encryption",
    points: [
      "Your name and email address, your reminders, the doses you mark, and the names and kinds of your records.",
      "Your password itself is never stored. Ayuva keeps only a scrambled form of it to check it against.",
    ],
  },
  {
    title: "What isn't kept",
    points: [
      "Photos of medicine strips are deleted as soon as they have been read.",
      "Find Care uses your location once, to search its own list, and doesn't save it.",
    ],
  },
  {
    title: "What you can delete",
    points: [
      "You can delete your health profile, your check-ins, each record, each medicine in your cabinet, each reminder and your whole chat on their own pages.",
      "There is no button yet to delete a whole account.",
    ],
  },
  {
    title: "What Ayuva can't do",
    points: [
      "It gives general health information. It doesn't replace a doctor's advice, diagnosis or treatment.",
      "It can make mistakes, and no doctor has reviewed it yet. In an emergency, call 112.",
    ],
  },
];

export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-3xl space-y-5 px-4 py-6 sm:py-10">
      <Link href="/" className="inline-flex items-center gap-2 text-lg font-extrabold text-brand-dark">
        <AyuvaLogo className="h-9 w-9" /> AYUVA
      </Link>
      <PageHero title="How Ayuva keeps your data" text="What is stored, what isn't, and what you can delete." />
      {PARTS.map(({ title, points }) => (
        <section key={title} className="rounded-3xl border border-border bg-surface p-5 sm:p-6">
          <h2 className="text-lg font-bold text-text-primary">{title}</h2>
          {points.map((point) => (
            <p key={point} className="mt-2 text-sm leading-relaxed text-text-secondary">{point}</p>
          ))}
        </section>
      ))}
    </main>
  );
}
