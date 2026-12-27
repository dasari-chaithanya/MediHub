"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { Loader2, Lock, Mail } from "lucide-react";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/utils";
import AuthField, { FormError } from "@/components/auth/AuthField";
import AuthShell from "@/components/auth/AuthShell";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    const cleanEmail = email.trim();
    if (!cleanEmail || !password) {
      setError("Please fill in all fields.");
      return;
    }
    if (!cleanEmail.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }

    try {
      setIsSubmitting(true);
      await login(cleanEmail, password);
      router.push("/dashboard");
    } catch (err) {
      setError(errorMessage(err, "Invalid email or password. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthShell title="Welcome back" text="Sign in to your Ayuva account.">
      <form onSubmit={handleSubmit} className="space-y-5" noValidate>
        {error && <FormError>{error}</FormError>}
        <AuthField
          id="email"
          label="Email"
          icon={Mail}
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          disabled={isSubmitting}
        />
        <AuthField
          id="password"
          label="Password"
          icon={Lock}
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          disabled={isSubmitting}
        />
        <Button type="submit" className="h-13 w-full rounded-2xl text-base" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-5 w-5 animate-spin" />}
          {isSubmitting ? "Signing in" : "Sign in"}
        </Button>
      </form>
      <p className="mt-8 text-center text-sm text-text-secondary">
        New to Ayuva?{" "}
        <Link href="/signup" className="font-bold text-brand hover:underline">Create an account</Link>
      </p>
    </AuthShell>
  );
}
