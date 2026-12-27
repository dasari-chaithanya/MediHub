export type Mood = 1 | 2 | 3 | 4 | 5;

export const MOODS: Record<Mood, string> = { 1: "Very bad", 2: "Bad", 3: "Okay", 4: "Good", 5: "Very good" };

export interface WellnessDay {
  /** "2027-01-04" */
  date: string;
  mood: Mood | null;
  sleep_hours: number | null;
  water_glasses: number | null;
  breathing_minutes: number;
}

/** Only the parts that are sent are changed. null clears one. */
export interface WellnessChanges {
  mood?: Mood | null;
  sleep_hours?: number | null;
  water_glasses?: number | null;
  add_breathing_minutes?: number;
}
