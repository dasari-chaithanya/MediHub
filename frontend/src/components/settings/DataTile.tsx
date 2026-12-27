import React from "react";
import Link from "next/link";
import { ArrowUpRight, Database } from "lucide-react";
import { formatDate } from "@/lib/utils";
import { Tile } from "@/components/ui/tile";
import type { Loaded, StoredData } from "./use-setup";

function shown<T>(value: Loaded<T>, text: (value: T) => string): string {
  if (value === undefined) return "…";
  return value === "failed" ? "Couldn't load" : text(value as T);
}

/** What Ayuva keeps about the person, and where to see it. */
export default function DataTile({ data, order }: { data: StoredData; order: number }) {
  const items = [
    {
      name: "Health profile",
      href: "/health-profile",
      value: shown(data.profile, (profile) => (profile ? `Saved ${formatDate(profile.updated_at)}` : "Not filled in")),
    },
    {
      name: "Health Locker",
      href: "/health-locker",
      value: shown(data.documents, (all) => `${all.length} ${all.length === 1 ? "file" : "files"}`),
    },
    {
      name: "Assistant chat",
      href: "/assistant",
      value: shown(data.questions, (n) => `${n} ${n === 1 ? "question" : "questions"}`),
    },
    {
      name: "Reminders",
      href: "/reminders",
      value: shown(data.activeReminders, (active) => `${active.length} active`),
    },
  ];

  return (
    <Tile title="Your data" icon={Database} tone="blue" order={order} className="flex-1">
      <ul className="grid gap-3 sm:grid-cols-2">
        {items.map((item) => (
          <li key={item.name}>
            <Link
              href={item.href}
              className="group block h-full rounded-2xl border border-border bg-background p-4 transition-colors hover:border-brand-muted hover:bg-brand-light"
            >
              <span className="flex items-center justify-between gap-2 text-sm font-semibold text-text-secondary">
                {item.name}
                <ArrowUpRight className="h-4 w-4 shrink-0 text-brand transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
              </span>
              <span className="mt-1 block text-lg font-extrabold tracking-tight text-text-primary">{item.value}</span>
            </Link>
          </li>
        ))}
      </ul>
    </Tile>
  );
}
