/** The filter of MediDex. The server decides which dosage form belongs where. */
export type MedicineKind = "tablet" | "capsule" | "liquid" | "drops" | "skin" | "inhaler" | "injection" | "other";

export interface MedicineRecord {
  medicine_id: string;
  brand_name: string;
  product_name: string;
  generic_composition: string;
  manufacturer: string;
  dosage_form: string;
  ingredients_checked?: boolean;
  /** Only the single-medicine endpoint sends these three. */
  uses?: string[];
  side_effects?: string[];
  precautions?: string[];
}

export interface PaginatedMedicinesResponse {
  medicines: MedicineRecord[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
}

export type RecognitionStatus =
  | "success"
  | "low_confidence"
  | "no_match"
  | "model_unavailable"
  | "invalid_image"
  | "processing_error";

/** What the scanner actually read on the label. */
export interface LabelEvidence {
  name_read: boolean;
  strength_read: boolean;
  ingredients_read: number;
  ingredients_total: number;
  other_ingredients_read: boolean;
}

export interface RecognitionCandidate {
  medicine_id: string;
  confidence: number;
  evidence?: LabelEvidence | null;
  medicine: MedicineRecord;
}

export interface RecognitionResponse {
  status: RecognitionStatus;
  candidates: RecognitionCandidate[];
  message?: string;
}

export interface User {
  user_id: string;
  name: string;
  email: string;
  created_at?: string;
}

export interface AuthResponse {
  status: string;
  user: User;
  message?: string;
}

export type HealthDocumentType =
  | "Prescription"
  | "Lab Report"
  | "Medical Report"
  | "Scan / Imaging"
  | "Vaccination Record"
  | "Insurance"
  | "Other";

export interface HealthDocument {
  document_id: string;
  user_id: string;
  title: string;
  document_type: HealthDocumentType;
  file_name: string;
  mime_type: string;
  file_size: number;
  uploaded_at: string;
  updated_at: string;
}

export interface HealthDocumentListResponse {
  documents: HealthDocument[];
  total: number;
}

