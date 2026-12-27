"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import ReminderForm from "@/components/reminders/ReminderForm";
import { listReminders, updateReminder } from "@/lib/api";
import { errorMessage } from "@/lib/utils";
import { Reminder } from "@/types/reminder";

export default function EditReminderPage() {
  const { reminder_id: id } = useParams<{ reminder_id: string }>();
  const [reminder, setReminder] = useState<Reminder | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isCurrent = true;
    listReminders()
      .then((all) => {
        if (!isCurrent) return;
        const found = all.find((r) => r.reminder_id === id);
        if (found) setReminder(found);
        else setError("This reminder doesn't exist any more.");
      })
      .catch((err) => isCurrent && setError(errorMessage(err, "Could not load the reminder.")));
    return () => {
      isCurrent = false;
    };
  }, [id]);

  if (error) {
    return (
      <div className="py-16 text-center space-y-3">
        <p className="text-sm text-text-secondary">{error}</p>
        <Link href="/reminders" className="text-sm font-bold text-brand hover:underline">Back to reminders</Link>
      </div>
    );
  }
  if (!reminder) return <p className="py-16 text-center text-sm text-text-secondary">Loading…</p>;
  return <ReminderForm title="Edit reminder" initial={reminder} onSave={(data) => updateReminder(id, data)} />;
}
