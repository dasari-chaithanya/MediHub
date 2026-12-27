"use client";

import React, { useId, useRef, useState } from "react";
import { Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

/** A list of short texts, such as allergies. What is typed is also added when the person leaves the box. */
export default function TextList({
  label,
  placeholder,
  items,
  most,
  onChange,
}: {
  label: string;
  placeholder: string;
  items: string[];
  most: number;
  onChange: (items: string[]) => void;
}) {
  const id = useId();
  const box = useRef<HTMLInputElement>(null);
  const [text, setText] = useState("");

  const add = () => {
    const fresh = text
      .split(",")
      .map((part) => part.trim())
      .filter((part, i, all) => part && [...items, ...all.slice(0, i)].every((old) => old.toLowerCase() !== part.toLowerCase()));
    if (fresh.length > 0) onChange([...items, ...fresh].slice(0, most));
    setText("");
  };

  return (
    <div>
      <label htmlFor={id} className="block text-xs font-semibold text-text-secondary mb-1.5">
        {label}
      </label>
      <div className="flex gap-2">
        <Input
          id={id}
          ref={box}
          placeholder={placeholder}
          value={text}
          maxLength={60}
          disabled={items.length >= most}
          onChange={(e) => setText(e.target.value)}
          onBlur={add}
          onKeyDown={(e) => {
            if (e.key !== "Enter") return;
            e.preventDefault(); // don't save the whole form
            add();
          }}
        />
        <Button type="button" variant="outline" className="h-11 w-11 shrink-0 p-0 text-brand" onClick={() => (text ? add() : box.current?.focus())} aria-label={`Add to ${label}`}>
          <Plus className="w-4 h-4" />
        </Button>
      </div>
      {items.length > 0 && (
        <ul className="flex flex-wrap gap-2 mt-3" aria-label={label}>
          {items.map((item) => (
            <li key={item} className="flex items-center gap-1 break-all rounded-full bg-brand-light py-0.5 pl-4 pr-1 text-sm font-bold text-brand-dark animate-slide-up">
              {item}
              <button
                type="button"
                aria-label={`Remove ${item}`}
                onClick={() => onChange(items.filter((other) => other !== item))}
                className="flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-full text-brand hover:bg-surface"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
