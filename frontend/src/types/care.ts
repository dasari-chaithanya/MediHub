export type CareKind = "hospital" | "clinic" | "pharmacy" | "lab" | "dentist" | "ayush" | "blood_bank";

export interface CarePlace {
  place_id: number;
  name: string;
  kind: CareKind;
  /** Judged from the name, and only for hospitals */
  government: boolean;
  lat: number;
  lon: number;
  address: string;
  pin: string;
  phone: string;
  distance_km: number;
}

export interface NearbyCare {
  places: CarePlace[];
  radius_km: number;
  /** Date of the map data, such as "2026-12-16.0" */
  release: string;
}

export interface CareArea {
  name: string;
  inside: string;
  lat: number;
  lon: number;
}
