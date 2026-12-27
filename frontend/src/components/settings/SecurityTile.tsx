"use client";

import React, { useRef, useState } from "react";
import { Eye, EyeOff, KeyRound, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/lib/auth-context";
import { cn, errorMessage } from "@/lib/utils";
import { fieldLabel, ResultLine, Reveal, Tile, type Result } from "@/components/ui/tile";

const SHORTEST = 6;
const STRENGTHS = [
  { label: `At least ${SHORTEST} characters`, colour: "bg-border-strong" },
  { label: "Weak: make it longer", colour: "bg-danger" },
  { label: "Fair: longer is better", colour: "bg-warning" },
  { label: "Good", colour: "bg-brand" },
  { label: "Strong", colour: "bg-brand" },
];

/** A rough guide from length and variety, 0 to 4. It can't tell that a password is a common one. */
function strength(password: string): number {
  if (password.length < SHORTEST) return 0;
  const kinds = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z\d]/].filter((kind) => kind.test(password)).length;
  if (new Set(password).size < 5) return 1;
  if (password.length >= 16 || (password.length >= 12 && kinds >= 3)) return 4;
  if (password.length >= 12 || (password.length >= 9 && kinds >= 3)) return 3;
  return password.length >= 8 && kinds >= 2 ? 2 : 1;
}

/** Changes the password in place. */
export default function SecurityTile({ order }: { order: number }) {
  const { user, changePassword } = useAuth();
  const [open, setOpen] = useState(false);
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  const [visible, setVisible] = useState(false);
  const [saving, setSaving] = useState(false);
  const [result, setResult] = useState<Result>(null);
  const currentInput = useRef<HTMLInputElement>(null);
  const changeButton = useRef<HTMLButtonElement>(null);
  const score = strength(next);

  const start = () => {
    setResult(null);
    setOpen(true);
    requestAnimationFrame(() => currentInput.current?.focus({ preventScroll: true }));
  };

  const close = () => {
    setOpen(false);
    setCurrent("");
    setNext("");
    setAgain("");
    setVisible(false);
    changeButton.current?.focus();
  };

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    if (next !== again) {
      setResult({ type: "error", text: "The two new passwords are different." });
      return;
    }
    setSaving(true);
    setResult(null);
    try {
      await changePassword({ current_password: current, new_password: next });
      setResult({ type: "success", text: "Password changed. Other devices are signed out." });
      close();
    } catch (error) {
      setResult({ type: "error", text: errorMessage(error, "Your password couldn't be changed.") });
    } finally {
      setSaving(false);
    }
  };

  const type = visible ? "text" : "password";

  return (
    <Tile
      title="Password"
      icon={KeyRound}
      tone="violet"
      order={order}
      action={
        <Button ref={changeButton} size="sm" variant="secondary" aria-expanded={open} onClick={open ? close : start}>
          {open ? "Close" : "Change"}
        </Button>
      }
    >
      <p className="text-sm text-text-secondary">
        A new password signs you out on your other devices.
      </p>

      <Reveal open={open}>
        <form onSubmit={save} className="space-y-4 px-0.5 pt-5 pb-0.5">
          {/* Lets a password manager know which account this is */}
          <input type="text" name="username" autoComplete="username" value={user?.email ?? ""} readOnly hidden />
          <div>
            <label htmlFor="password-current" className={fieldLabel}>
              Current password
            </label>
            <Input
              ref={currentInput}
              id="password-current"
              type={type}
              autoComplete="current-password"
              required
              maxLength={128}
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="password-new" className={fieldLabel}>
              New password
            </label>
            <Input
              id="password-new"
              type={type}
              autoComplete="new-password"
              aria-describedby="password-strength"
              required
              minLength={SHORTEST}
              maxLength={128}
              value={next}
              onChange={(e) => setNext(e.target.value)}
            />
            <div className="mt-2 grid grid-cols-4 gap-1.5" aria-hidden="true">
              {[1, 2, 3, 4].map((bar) => (
                <span key={bar} className="h-1.5 overflow-hidden rounded-full bg-surface-muted">
                  <span
                    className={cn(
                      "block h-full origin-left rounded-full transition-[transform,background-color] duration-300",
                      STRENGTHS[score].colour,
                      score >= bar ? "scale-x-100" : "scale-x-0"
                    )}
                  />
                </span>
              ))}
            </div>
            <p id="password-strength" className="mt-1.5 text-xs text-text-secondary">
              {STRENGTHS[score].label}
            </p>
          </div>
          <div>
            <label htmlFor="password-again" className={fieldLabel}>
              New password again
            </label>
            <Input
              id="password-again"
              type={type}
              autoComplete="new-password"
              required
              maxLength={128}
              value={again}
              onChange={(e) => setAgain(e.target.value)}
            />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit" disabled={saving}>
              {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Change password
            </Button>
            <Button type="button" variant="ghost" aria-pressed={visible} onClick={() => setVisible(!visible)}>
              {visible ? <EyeOff className="mr-2 h-4 w-4" /> : <Eye className="mr-2 h-4 w-4" />}
              Show passwords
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
