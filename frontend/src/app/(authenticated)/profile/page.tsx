import { redirect } from "next/navigation";

/** The account details and password are on the Settings page now. */
export default function ProfilePage() {
  redirect("/settings");
}
