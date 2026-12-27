"use client";

import React, { useRef, useState } from "react";
import { Loader2, UserRound } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/lib/auth-context";
import { errorMessage, } from "@/lib/utils";
import { fieldLabel, ResultLine, Reveal, Tile, type Result } from "@/components/ui/tile";

/** Name and email, edited in place. */
export default function AccountTile({ order }: { order: number }) {
  const { user, updateProfile } = useAuth();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [saving, setSaving] = useState(false);
  const [result, setResult] = useState<Result>(null);
  const nameInput = useRef<HTMLInputElement>(null);
  const editButton = useRef<HTMLButtonElement>(null);

  const edit = () => {
    setName(user?.name ?? "");
    setEmail(user?.email ?? "");
    setResult(null);
    setOpen(true);
    // The form can take focus only once it is open
    requestAnimationFrame(() => nameInput.current?.focus({ preventScroll: true }));
  };

  const close = () => {
    setOpen(false);
    editButton.current?.focus();
  };

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setResult(null);
    try {
      await updateProfile({ name: name.trim(), email: email.trim() });
      setResult({ type: "success", text: "Your details are saved." });
      close();
    } catch (error) {
      setResult({ type: "error", text: errorMessage(error, "Your details couldn't be saved.") });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Tile
      title="Your account"
      icon={UserRound}
      tone="green"
      order={order}
      action={
        <Button ref={editButton} size="sm" variant="secondary" aria-expanded={open} onClick={open ? close : edit}>
          {open ? "Close" : "Edit"}
        </Button>
      }
    >
      <div className="flex items-center gap-4">
        <span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-brand-dark text-2xl font-extrabold text-mint">
          {user?.name?.[0]?.toUpperCase()}
        </span>
        <div className="min-w-0">
          <p className="truncate text-xl font-extrabold tracking-tight text-text-primary">{user?.name}</p>
          <p className="truncate text-sm text-text-secondary">{user?.email}</p>
        </div>
      </div>

      <Reveal open={open}>
        <form onSubmit={save} className="grid gap-4 px-0.5 pt-5 pb-0.5 sm:grid-cols-2">
          <div>
            <label htmlFor="account-name" className={fieldLabel}>
              Name
            </label>
            <Input
              ref={nameInput}
              id="account-name"
              autoComplete="name"
              required
              maxLength={100}
              pattern=".*\S.*"
              title="Enter your name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="account-email" className={fieldLabel}>
              Email you sign in with
            </label>
            <Input
              id="account-email"
              type="email"
              autoComplete="email"
              required
              maxLength={255}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="flex gap-2 sm:col-span-2">
            <Button type="submit" disabled={saving}>
              {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Save
            </Button>
            <Button type="button" variant="ghost" onClick={close}>
              Cancel
            </Button>
          </div>
        </form>
      </Reveal>
      {result && (
        <div className="pt-4">
          <ResultLine result={result} />
        </div>
      )}
    </Tile>
  );
}
