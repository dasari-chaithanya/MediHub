"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { HeartPulse, Loader2, Phone, Plus, QrCode, ShieldAlert, Trash2, UserRound } from "lucide-react";
import { ProfileArt } from "@/components/art/page-art";
import TextList from "@/components/health-profile/TextList";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, selectStyle } from "@/components/ui/input";
import { heroButton, PageHero } from "@/components/ui/page-hero";
import { ResultLine, Tile } from "@/components/ui/tile";
import { TickBox } from "@/components/ui/tick-box";
import { deleteHealthProfile, fetchHealthProfile, saveHealthProfile } from "@/lib/api";
import { errorMessage, formatDate, localDate } from "@/lib/utils";
import { BLOOD_GROUPS, editable, type EmergencyContact, type HealthProfile, type HealthProfileReply } from "@/types/health-profile";

const EMPTY: HealthProfile = {
  date_of_birth: null,
  height_cm: null,
  weight_kg: null,
  blood_group: null,
  allergies: [],
  no_known_allergies: false,
  conditions: [],
  other_conditions: [],
  medicines: [],
  contacts: [],
  hidden_on_card: [],
};
const MOST_CONTACTS = 3;

const labelStyle = "block text-xs font-semibold text-text-secondary mb-1.5";

const numberOrNull = (text: string) => (text === "" ? null : Number(text));

export default function HealthProfilePage() {
  const [saved, setSaved] = useState<HealthProfileReply | null>(null);
  const [profile, setProfile] = useState<HealthProfile>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [askDelete, setAskDelete] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const show = (reply: HealthProfileReply) => {
    setSaved(reply);
    setProfile(reply.profile ? editable(reply.profile) : EMPTY);
  };

  useEffect(() => {
    fetchHealthProfile()
      .then(show)
      .catch((e) => setError(errorMessage(e, "Your health profile couldn't be loaded.")));
  }, []);

  const change = (update: Partial<HealthProfile>) => {
    setMessage("");
    setError("");
    setProfile((old) => ({ ...old, ...update }));
  };

  const changeContact = (index: number, update: Partial<EmergencyContact>) =>
    change({ contacts: profile.contacts.map((contact, i) => (i === index ? { ...contact, ...update } : contact)) });

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");
    try {
      show(await saveHealthProfile(profile));
      setMessage("Saved.");
    } catch (e) {
      setError(errorMessage(e, "Your health profile couldn't be saved."));
    } finally {
      setSaving(false);
    }
  };

  const remove = async () => {
    try {
      await deleteHealthProfile();
      setSaved((old) => old && { ...old, profile: null, dose_risks: [] });
      setProfile(EMPTY);
      setAskDelete(false);
      setError("");
      setMessage("Your health profile is deleted.");
    } catch (e) {
      setAskDelete(false);
      setError(errorMessage(e, "Your health profile couldn't be deleted."));
    }
  };

  const { height_cm: height, weight_kg: weight } = profile;

  return (
    <div className="mx-auto max-w-4xl space-y-5 pb-12">
      <PageHero
        title="Health Profile"
        text={
          <>
            Fill in only what you want. It goes on your emergency card and helps{" "}
            <Link href="/medicine-safety" className="font-semibold underline">
              Medicine Safety
            </Link>{" "}
            warn you.
          </>
        }
        art={<ProfileArt />}
      >
        {saved?.profile && (
          <Link href="/emergency-card" className={heroButton}>
            <QrCode className="h-4 w-4" /> See my emergency card
          </Link>
        )}
      </PageHero>

      {!saved && !error && (
        <p className="flex items-center gap-2 text-sm text-text-secondary">
          <Loader2 className="w-4 h-4 animate-spin" /> Loading
        </p>
      )}

      {saved && (
        <form onSubmit={save} className="space-y-5">
          <Tile title="About you" icon={UserRound} tone="green" order={1}>
            <div className="space-y-5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="born" className={labelStyle}>
                    Date of birth
                  </label>
                  <Input
                    id="born"
                    type="date"
                    min="1900-01-01"
                    max={localDate()}
                    value={profile.date_of_birth ?? ""}
                    onChange={(e) => change({ date_of_birth: e.target.value || null })}
                  />
                </div>
                <div>
                  <label htmlFor="blood" className={labelStyle}>
                    Blood group
                  </label>
                  <select
                    id="blood"
                    className={selectStyle}
                    value={profile.blood_group ?? ""}
                    onChange={(e) => change({ blood_group: (e.target.value || null) as HealthProfile["blood_group"] })}
                  >
                    <option value="">Not sure</option>
                    {BLOOD_GROUPS.map((group) => (
                      <option key={group}>{group}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="height" className={labelStyle}>
                    Height in cm
                  </label>
                  <Input
                    id="height"
                    type="number"
                    min={30}
                    max={250}
                    step="any"
                    value={height ?? ""}
                    onChange={(e) => change({ height_cm: numberOrNull(e.target.value) })}
                  />
                </div>
                <div>
                  <label htmlFor="weight" className={labelStyle}>
                    Weight in kg
                  </label>
                  <Input
                    id="weight"
                    type="number"
                    min={1}
                    max={400}
                    step="any"
                    value={weight ?? ""}
                    onChange={(e) => change({ weight_kg: numberOrNull(e.target.value) })}
                  />
                </div>
              </div>
            </div>
          </Tile>

          <Tile title="Allergies" icon={ShieldAlert} tone="orange" order={2}>
            <div className="space-y-5">
              {!profile.no_known_allergies && (
                <TextList
                  label="Medicines, foods or other things you are allergic to"
                  placeholder="Such as penicillin or peanuts"
                  items={profile.allergies}
                  most={20}
                  onChange={(allergies) => change({ allergies })}
                />
              )}
              {profile.allergies.length === 0 && (
                <TickBox
                  label="I have no allergies that I know of"
                  checked={profile.no_known_allergies}
                  onChange={({ target: { checked } }) => change({ no_known_allergies: checked })}
                />
              )}
            </div>
          </Tile>

          <Tile title="Health conditions" icon={HeartPulse} tone="violet" order={3}>
            <div className="space-y-5">
              <div className="grid sm:grid-cols-2 gap-3">
                {Object.entries(saved.conditions).map(([key, name]) => (
                  <TickBox
                    key={key}
                    label={name}
                    checked={profile.conditions.includes(key)}
                    onChange={({ target: { checked } }) =>
                      change({ conditions: checked ? [...profile.conditions, key] : profile.conditions.filter((c) => c !== key) })
                    }
                  />
                ))}
              </div>
              <TextList
                label="Other conditions"
                placeholder="Such as thyroid disease"
                items={profile.other_conditions}
                most={10}
                onChange={(other_conditions) => change({ other_conditions })}
              />
              <TextList
                label="Medicines you take regularly"
                placeholder="Such as Thyronorm 50"
                items={profile.medicines}
                most={20}
                onChange={(medicines) => change({ medicines })}
              />
            </div>
          </Tile>

          <Tile title="People to call in an emergency" icon={Phone} tone="blue" order={4}>
            <div className="space-y-5">
              {profile.contacts.map((contact, i) => (
                <div key={i} role="group" aria-label={`Person ${i + 1}`} className="grid items-end gap-3 rounded-2xl bg-surface-muted p-4 sm:grid-cols-[1fr_1fr_1fr_auto]">
                  <div>
                    <label htmlFor={`contact-name-${i}`} className={labelStyle}>
                      Name
                    </label>
                    <Input
                      id={`contact-name-${i}`}
                      value={contact.name}
                      maxLength={60}
                      required
                      onChange={(e) => changeContact(i, { name: e.target.value })}
                    />
                  </div>
                  <div>
                    <label htmlFor={`contact-relation-${i}`} className={labelStyle}>
                      Who they are
                    </label>
                    <Input
                      id={`contact-relation-${i}`}
                      placeholder="Such as mother"
                      value={contact.relation}
                      maxLength={30}
                      onChange={(e) => changeContact(i, { relation: e.target.value })}
                    />
                  </div>
                  <div>
                    <label htmlFor={`contact-phone-${i}`} className={labelStyle}>
                      Phone
                    </label>
                    <Input
                      id={`contact-phone-${i}`}
                      type="tel"
                      value={contact.phone}
                      maxLength={20}
                      required
                      onChange={(e) => changeContact(i, { phone: e.target.value })}
                    />
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Remove ${contact.name || `person ${i + 1}`}`}
                    onClick={() => change({ contacts: profile.contacts.filter((_, other) => other !== i) })}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              ))}
              {profile.contacts.length < MOST_CONTACTS && (
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => change({ contacts: [...profile.contacts, { name: "", relation: "", phone: "" }] })}
                >
                  <Plus className="mr-2 h-4 w-4 text-brand" /> Add a person
                </Button>
              )}
            </div>
          </Tile>

          {/* Stays in view, because the form is long */}
          <div className="sticky -bottom-4 z-10 -mx-2 flex flex-wrap items-center gap-4 rounded-t-3xl bg-background/95 px-2 py-4 sm:-bottom-6 md:-bottom-8">
            <Button type="submit" size="lg" disabled={saving}>
              {saving && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Save
            </Button>
            <ResultLine result={message ? { type: "success", text: message } : error ? { type: "error", text: error } : null} />
            {saved.profile && !message && !error && (
              <p className="text-xs text-text-secondary">Last saved on {formatDate(saved.profile.updated_at)}</p>
            )}
          </div>
        </form>
      )}

      {error && !saved && (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      )}

      {(saved?.profile || (error && !saved)) && (
        <button type="button" className="cursor-pointer text-sm font-semibold text-text-secondary underline hover:text-danger" onClick={() => setAskDelete(true)}>
          Delete my health profile
        </button>
      )}

      <Dialog
        open={askDelete}
        title="Delete your health profile?"
        description="Everything on this page will be deleted. A card you already printed keeps working."
        onClose={() => setAskDelete(false)}
      >
        <div className="flex gap-3">
          <Button type="button" variant="destructive" onClick={remove}>Yes, delete it</Button>
          <Button type="button" variant="outline" onClick={() => setAskDelete(false)}>Keep it</Button>
        </div>
      </Dialog>
    </div>
  );
}
