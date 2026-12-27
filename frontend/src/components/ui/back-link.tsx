import React from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";

export function BackLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="group inline-flex items-center gap-2 text-sm font-semibold text-text-secondary transition-colors hover:text-brand print:hidden">
      <ArrowLeft className="h-4 w-4 transition-transform group-hover:-translate-x-1" />
      {children}
    </Link>
  );
}
