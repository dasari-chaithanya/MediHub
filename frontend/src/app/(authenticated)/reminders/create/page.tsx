"use client";

import React, { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import ReminderForm, { emptyReminder } from "@/components/reminders/ReminderForm";
import { createReminder } from "@/lib/api";

function CreateReminder() {
  const medicine = useSearchParams().get("medicine") ?? "";
  return <ReminderForm title="New reminder" initial={emptyReminder(medicine.slice(0, 120))} onSave={createReminder} />;
}

export default function CreateReminderPage() {
  return (
    <Suspense>
      <CreateReminder />
    </Suspense>
  );
}
