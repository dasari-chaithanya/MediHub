"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { Loader2, Lock, Mail, User } from "lucide-react";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/utils";
import AuthField, { FieldError, FormError } from "@/components/auth/AuthField";
import AuthShell from "@/components/auth/AuthShell";
import { TickBox } from "@/components/ui/tick-box";

export default function SignupPage() {
  const router = useRouter();
  const { register } = useAuth();

  // Form fields
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [understands, setUnderstands] = useState(false);

  // Errors
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    if (!name.trim()) {
      newErrors.name = "Enter your name.";
    }

    if (!email.trim()) {
      newErrors.email = "Enter your email address.";
    } else if (!email.includes("@") || !email.includes(".")) {
      newErrors.email = "Please enter a valid email address.";
    }

    if (!password) {
      newErrors.password = "Choose a password.";
    } else if (password.length < 6) {
      newErrors.password = "Use at least 6 characters.";
    }

    if (!confirmPassword) {
      newErrors.confirmPassword = "Type the password again.";
    } else if (password !== confirmPassword) {
      newErrors.confirmPassword = "The two passwords are different.";
    }

    if (!understands) {
      newErrors.understands = "Please tick this box to go on.";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) return;

    try {
      setIsSubmitting(true);
      await register(name.trim(), email.trim(), password);
      router.push("/dashboard");
    } catch (err) {
      setErrors({ form: errorMessage(err, "Your account couldn't be created. Please try again.") });
    } finally {
      setIsSubmitting(false);
    }
  };

  const clearError = (field: string) => setErrors((old) => (old[field] ? { ...old, [field]: "" } : old));

  return (
    <AuthShell title="Create your account" text="It takes less than a minute.">
      <form onSubmit={handleSubmit} className="space-y-5" noValidate>
        {errors.form && <FormError>{errors.form}</FormError>}
        <AuthField
          id="name"
          label="Full name"
          icon={User}
          type="text"
          autoComplete="name"
          placeholder="Your name"
          value={name}
          error={errors.name}
          onChange={(e) => {
            setName(e.target.value);
            clearError("name");
          }}
          disabled={isSubmitting}
        />
        <AuthField
          id="email"
          label="Email"
          icon={Mail}
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          error={errors.email}
          onChange={(e) => {
            setEmail(e.target.value);
            clearError("email");
          }}
          disabled={isSubmitting}
        />
        <AuthField
          id="password"
          label="Password"
          icon={Lock}
          type="password"
          autoComplete="new-password"
          placeholder="At least 6 characters"
          value={password}
          error={errors.password}
          onChange={(e) => {
            setPassword(e.target.value);
            clearError("password");
          }}
          disabled={isSubmitting}
        />
        <AuthField
          id="confirmPassword"
          label="Password again"
          icon={Lock}
          type="password"
          autoComplete="new-password"
          placeholder="The same password"
          value={confirmPassword}
          error={errors.confirmPassword}
          onChange={(e) => {
            setConfirmPassword(e.target.value);
            clearError("confirmPassword");
          }}
          disabled={isSubmitting}
        />
        <div>
          <TickBox
            label="I understand that Ayuva gives general information and doesn't replace a doctor."
            checked={understands}
            onChange={(e) => {
              setUnderstands(e.target.checked);
              clearError("understands");
            }}
            disabled={isSubmitting}
          />
          {errors.understands && <FieldError>{errors.understands}</FieldError>}
          <Link href="/privacy" target="_blank" className="mt-3 inline-block text-sm font-semibold text-brand underline">
            How Ayuva keeps your data
          </Link>
        </div>
        <Button type="submit" className="h-13 w-full rounded-2xl text-base" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-5 w-5 animate-spin" />}
          {isSubmitting ? "Creating your account" : "Create account"}
        </Button>
      </form>
      <p className="mt-8 text-center text-sm text-text-secondary">
        Already have an account?{" "}
        <Link href="/login" className="font-bold text-brand hover:underline">Sign in</Link>
      </p>
    </AuthShell>
  );
}
