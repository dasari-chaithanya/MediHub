import type { Metadata } from "next";
import Link from "next/link";
import AyuvaLogo from "@/components/art/AyuvaLogo";
import { heroButton } from "@/components/ui/page-hero";

export const metadata: Metadata = { title: "Page not found, Ayuva" };

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-brand-dark px-6 text-center text-white">
      <span className="flex h-20 w-20 items-center justify-center rounded-3xl bg-mint">
        <AyuvaLogo className="h-14 w-14" />
      </span>
      <h1 className="mt-6 text-3xl font-extrabold tracking-tight sm:text-4xl">This page doesn&apos;t exist</h1>
      <p className="mt-2 text-mint">The link may be old or mistyped.</p>
      <Link href="/dashboard" className={`${heroButton} mt-8`}>Go to Home</Link>
    </main>
  );
}
