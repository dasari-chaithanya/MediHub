import React from "react";
import { FolderLock, Pill, ScanLine, type LucideIcon } from "lucide-react";
import AyuvaLogo from "@/components/art/AyuvaLogo";
import { DayArt } from "@/components/art/page-art";
import { Ground } from "@/components/ui/page-hero";
import styles from "@/components/ui/motion.module.css";

const PROMISES: { icon: LucideIcon; text: string }[] = [
  { icon: Pill, text: "Look up what's in more than 1,000 Indian medicines" },
  { icon: ScanLine, text: "Scan a strip, and be told when Ayuva isn't sure" },
  { icon: FolderLock, text: "Keep your health files, stored encrypted" },
];

/** The two halves of the sign-in and sign-up pages: what Ayuva is, and the form. */
export default function AuthShell({ title, text, children }: { title: string; text: string; children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen grid-rows-[auto_1fr] bg-background lg:grid-rows-1 lg:grid-cols-[1.1fr_1fr]">
      <section className="relative overflow-hidden bg-brand-dark px-6 py-6 text-white sm:px-10 lg:flex lg:flex-col lg:p-14">
        <div className="hidden lg:block">
          <Ground />
        </div>
        <div className="relative flex items-center gap-3">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-mint">
            <AyuvaLogo className="h-9 w-9" />
          </span>
          <span>
            <span className="block text-xl font-extrabold leading-none tracking-tight">AYUVA</span>
            <span className="mt-1 block text-sm text-mint">Health Companion</span>
          </span>
        </div>
        <div className="relative mt-14 hidden max-w-lg lg:block">
          <p className="text-5xl font-extrabold leading-[1.1] tracking-tight">Your health, looked after in one place.</p>
          <ul className="mt-8 space-y-4">
            {PROMISES.map(({ icon: Icon, text: promise }, i) => (
              <li key={promise} className={`${styles.rise} flex items-center gap-4 text-base text-mint`} style={{ "--order": i + 2 } as React.CSSProperties}>
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/10">
                  <Icon className="h-5 w-5" />
                </span>
                {promise}
              </li>
            ))}
          </ul>
        </div>
        <div className="absolute bottom-0 right-0 hidden h-[34vh] max-h-80 [aspect-ratio:360/280] lg:block">
          <DayArt hour={9} />
        </div>
      </section>

      <main className="flex items-start justify-center px-6 py-10 sm:px-10 lg:items-center">
        <div className="w-full max-w-md animate-slide-up">
          <h1 className="text-3xl font-extrabold tracking-tight text-text-primary">{title}</h1>
          <p className="mb-8 mt-2 text-base text-text-secondary">{text}</p>
          {children}
        </div>
      </main>
    </div>
  );
}
