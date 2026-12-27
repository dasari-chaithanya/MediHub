import React from "react";
import { cn } from "@/lib/utils";
import styles from "./motion.module.css";

/** The ground under the picture, the full width of the panel. */
export function Ground({ className = "fill-[#0c4230]" }: { className?: string }) {
  return (
    <svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-x-0 bottom-0 h-16 w-full">
      <path d="M0 20V15C30 15 45 2 72 2S94 7 100 9V20Z" className={className} />
    </svg>
  );
}

interface PageHeroProps {
  title: string;
  /** One or two sentences under the title */
  text?: React.ReactNode;
  /** A drawing for the right side. Phones leave it out, so what the person came for stays near the top */
  art?: React.ReactNode;
  /** What people do most on the page, such as a search */
  children?: React.ReactNode;
  /** Lets the children use the whole width, below the picture */
  wide?: React.ReactNode;
}

/** The green panel that opens every page. */
export function PageHero({ title, text, art, children, wide }: PageHeroProps) {
  return (
    <section className={cn(styles.rise, "relative rounded-3xl bg-brand-dark text-white print:hidden")}>
      <div className="absolute inset-0 overflow-hidden rounded-3xl">
        <Ground />
        {art && <div className="absolute right-4 bottom-0 hidden h-[94%] w-[34%] md:block">{art}</div>}
      </div>
      <div className={cn("relative p-6 sm:p-8", art && "md:max-w-[66%]")}>
        <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">{title}</h1>
        {text && <p className="mt-2 max-w-xl text-sm leading-relaxed text-mint sm:text-base">{text}</p>}
        {children && <div className="mt-6">{children}</div>}
      </div>
      {wide && <div className="relative px-6 pb-6 sm:px-8 sm:pb-8">{wide}</div>}
    </section>
  );
}

/** The look of a text box inside the panel. */
export const heroInput =
  "h-13 w-full min-w-0 rounded-2xl border-0 bg-white px-4 text-base text-text-primary placeholder:text-text-muted focus:outline-none focus:ring-4 focus:ring-[#5fc498]/60";

/** The look of the main button inside the panel. */
export const heroButton =
  "inline-flex h-13 shrink-0 cursor-pointer items-center justify-center gap-2 rounded-2xl bg-mint px-5 text-sm font-bold text-brand-dark transition-[background-color,transform] duration-200 hover:bg-white active:scale-[0.97] disabled:cursor-default disabled:opacity-60 focus-visible:outline-white";

/** The look of a second button inside the panel. */
export const heroButtonQuiet =
  "inline-flex h-13 shrink-0 cursor-pointer items-center justify-center gap-2 rounded-2xl bg-white/12 px-5 text-sm font-bold text-white transition-[background-color,transform] duration-200 hover:bg-white/20 active:scale-[0.97] disabled:cursor-default disabled:opacity-60 focus-visible:outline-white";
