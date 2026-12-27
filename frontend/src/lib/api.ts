import {
  MedicineKind,
  MedicineRecord,
  PaginatedMedicinesResponse,
  RecognitionResponse,
  User,
  AuthResponse,
  HealthDocument,
  HealthDocumentListResponse,
} from "@/types/medicine";
import { AssistantMessage } from "@/types/assistant";
import type { CabinetInput, CabinetItem } from "@/types/cabinet";
import type { CareArea, CareKind, NearbyCare } from "@/types/care";
import type { ChosenMedicine, DoseDecision, LoggedDose, SafetyCheck } from "@/types/medicine-safety";
import type { EmergencyCard, FirstAidGuide, HealthProfile, HealthProfileReply } from "@/types/health-profile";
import { Dose, DoseDay, DoseStatus, Reminder, ReminderInput } from "@/types/reminder";
import type { WellnessChanges, WellnessDay } from "@/types/wellness";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

// Helper for credentials-included fetch calls
async function apiFetch(endpoint: string, options: RequestInit = {}): Promise<Response> {
  const url = `${API_BASE_URL}${endpoint}`;
  const defaultHeaders: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (options.body && !(options.body instanceof FormData)) {
    defaultHeaders["Content-Type"] = "application/json";
  }

  return fetch(url, {
    ...options,
    headers: defaultHeaders,
    credentials: "include", // Required for HttpOnly session cookie handling
    cache: "no-store",
  });
}

// -----------------------------------------------------------------------------
// MEDICINE APIS
// -----------------------------------------------------------------------------

export async function fetchMedicines(params?: {
  search?: string;
  kind?: MedicineKind | null;
  page?: number;
  limit?: number;
}): Promise<PaginatedMedicinesResponse> {
  const queryParams = new URLSearchParams();
  if (params?.search && params.search.trim()) {
    queryParams.set("search", params.search.trim());
  }
  if (params?.kind) {
    queryParams.set("kind", params.kind);
  }
  if (params?.page) {
    queryParams.set("page", params.page.toString());
  }
  if (params?.limit) {
    queryParams.set("limit", params.limit.toString());
  }

  const endpoint = `/api/medicines${queryParams.toString() ? `?${queryParams.toString()}` : ""}`;
  const response = await apiFetch(endpoint, { method: "GET" });

  if (!response.ok) {
    throw new Error(`Failed to fetch medicines: ${response.status} ${response.statusText}`);
  }

  return response.json();
}

export async function fetchMedicineById(medicineId: string): Promise<MedicineRecord> {
  const cleanId = encodeURIComponent(medicineId.trim());
  const endpoint = `/api/medicines/${cleanId}`;
  const response = await apiFetch(endpoint, { method: "GET" });

  if (response.status === 404) {
    throw new Error("Medicine not found");
  }

  if (!response.ok) {
    throw new Error(`Failed to fetch medicine details: ${response.status} ${response.statusText}`);
  }

  return response.json();
}

/** Other brands with the same ingredients, strengths and dosage form. */
export async function listSameMedicines(medicineId: string): Promise<MedicineRecord[]> {
  return (await request<{ medicines: MedicineRecord[] }>(`/api/medicines/${encodeURIComponent(medicineId)}/same`)).medicines;
}

export async function recognizeMedicine(file: File): Promise<RecognitionResponse> {
  const endpoint = `/api/recognize-medicine`;
  const formData = new FormData();
  formData.append("file", file);

  const response = await apiFetch(endpoint, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let detail = "The photo couldn't be read. Please try again.";
    try {
      const errData = await response.json();
      if (typeof errData.detail === "string") {
        detail = errData.detail;
      }
    } catch {
      // ignore JSON parse error
    }
    throw new Error(detail);
  }

  return response.json();
}

// -----------------------------------------------------------------------------
// USER AUTHENTICATION APIS
// -----------------------------------------------------------------------------

export async function registerUser(data: {
  name: string;
  email: string;
  password: string;
}): Promise<AuthResponse> {
  const response = await apiFetch("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    let detail = "Your account couldn't be created. Please check what you typed.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }

  return response.json();
}

export async function loginUser(data: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  const response = await apiFetch("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    let detail = "Invalid email or password.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }

  return response.json();
}

export async function logoutUser(): Promise<{ status: string }> {
  const response = await apiFetch("/api/auth/logout", {
    method: "POST",
  });

  if (!response.ok) {
    return { status: "success" };
  }

  return response.json();
}

export async function getCurrentUser(): Promise<User | null> {
  try {
    const response = await apiFetch("/api/auth/me", { method: "GET" });
    if (response.status === 401) {
      return null;
    }
    if (!response.ok) {
      return null;
    }
    return await response.json();
  } catch {
    return null;
  }
}

export async function updateUserProfile(data: {
  name?: string;
  email?: string;
}): Promise<AuthResponse> {
  const response = await apiFetch("/api/users/me", {
    method: "PATCH",
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    let detail = "Your details couldn't be saved.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }

  return response.json();
}

export async function changeUserPassword(data: {
  current_password: string;
  new_password: string;
}): Promise<{ status: string; message: string }> {
  const response = await apiFetch("/api/users/me/password", {
    method: "POST",
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    let detail = "Your password couldn't be changed.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }

  return response.json();
}

// -----------------------------------------------------------------------------
// HEALTH LOCKER APIS
// -----------------------------------------------------------------------------

export async function listHealthDocuments(
  documentType?: string
): Promise<HealthDocumentListResponse> {
  const query = documentType && documentType !== "All" ? `?document_type=${encodeURIComponent(documentType)}` : "";
  const response = await apiFetch(`/api/health-locker/documents${query}`, { method: "GET" });

  if (!response.ok) {
    throw new Error("Your records couldn't be loaded.");
  }

  return response.json();
}

export async function getHealthDocument(documentId: string): Promise<HealthDocument> {
  const response = await apiFetch(`/api/health-locker/documents/${documentId}`, { method: "GET" });

  if (!response.ok) {
    throw new Error("This record couldn't be found.");
  }

  return response.json();
}

export async function uploadHealthDocument(
  title: string,
  documentType: string,
  file: File
): Promise<HealthDocument> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("document_type", documentType);
  formData.append("file", file);

  const response = await apiFetch("/api/health-locker/documents", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let detail = "The record couldn't be saved.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }

  return response.json();
}

export async function updateHealthDocument(
  documentId: string,
  title?: string,
  documentType?: string
): Promise<HealthDocument> {
  const formData = new FormData();
  if (title) formData.append("title", title);
  if (documentType) formData.append("document_type", documentType);

  const response = await apiFetch(`/api/health-locker/documents/${documentId}`, {
    method: "PATCH",
    body: formData,
  });

  if (!response.ok) {
    let detail = "The record couldn't be changed.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }

  return response.json();
}

export async function deleteHealthDocument(documentId: string): Promise<void> {
  const response = await apiFetch(`/api/health-locker/documents/${documentId}`, {
    method: "DELETE",
  });

  if (!response.ok) {
    let detail = "The record couldn't be deleted.";
    try {
      const err = await response.json();
      if (typeof err.detail === "string") detail = err.detail;
    } catch {}
    throw new Error(detail);
  }
}

/** The file itself, to show or to save. */
export async function fetchHealthFile(documentId: string): Promise<Blob> {
  const response = await apiFetch(`/api/health-locker/documents/${documentId}/download`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("The file couldn't be opened.");
  }
  return response.blob();
}

export async function downloadHealthDocument(documentId: string, fileName: string): Promise<void> {
  const blob = await fetchHealthFile(documentId);
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}

// -----------------------------------------------------------------------------
// REMINDER APIS
// -----------------------------------------------------------------------------

/** Sends a request and turns an error reply into an Error with a readable message. */
async function requestOk(endpoint: string, options: RequestInit = {}): Promise<Response> {
  const response = await apiFetch(endpoint, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    let message = "Something went wrong. Please try again.";
    if (typeof body?.detail === "string") {
      message = body.detail;
    } else if (typeof body?.detail?.[0]?.msg === "string") {
      message = body.detail[0].msg.replace(/^Value error, /, "");
    }
    throw new Error(message);
  }
  return response;
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const response = await requestOk(endpoint, options);
  return response.status === 204 ? (undefined as T) : response.json();
}

export async function listReminders(): Promise<Reminder[]> {
  return (await request<{ reminders: Reminder[] }>("/api/reminders")).reminders;
}

export function createReminder(data: ReminderInput): Promise<Reminder> {
  return request("/api/reminders", { method: "POST", body: JSON.stringify(data) });
}

export function updateReminder(id: string, data: ReminderInput): Promise<Reminder> {
  return request(`/api/reminders/${encodeURIComponent(id)}`, { method: "PUT", body: JSON.stringify(data) });
}

export function deleteReminder(id: string): Promise<void> {
  return request(`/api/reminders/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function listDoses(day: string): Promise<Dose[]> {
  return (await request<{ doses: Dose[] }>(`/api/reminders/doses?day=${day}`)).doses;
}

/** The last days up to and including `until`, oldest first. */
export async function listDoseHistory(until: string, count: number): Promise<DoseDay[]> {
  return (await request<{ days: DoseDay[] }>(`/api/reminders/history?until=${until}&count=${count}`)).days;
}

export function recordDose(dose: Dose, status: DoseStatus): Promise<unknown> {
  return request(`/api/reminders/${encodeURIComponent(dose.reminder_id)}/doses`, {
    method: "POST",
    body: JSON.stringify({ date: dose.date, time: dose.time, status }),
  });
}

// -----------------------------------------------------------------------------
// WELLNESS APIS
// -----------------------------------------------------------------------------

/** The last days up to and including `until`, oldest first. */
export async function listWellnessDays(until: string, count: number): Promise<WellnessDay[]> {
  return (await request<{ days: WellnessDay[] }>(`/api/wellness/days?until=${until}&count=${count}`)).days;
}

export function changeWellnessDay(day: string, changes: WellnessChanges): Promise<WellnessDay> {
  return request(`/api/wellness/days/${day}`, { method: "PATCH", body: JSON.stringify(changes) });
}

export function deleteWellnessDays(): Promise<void> {
  return request("/api/wellness/days", { method: "DELETE" });
}

// -----------------------------------------------------------------------------
// ASSISTANT APIS
// -----------------------------------------------------------------------------

export function listAssistantMessages(): Promise<{ messages: AssistantMessage[]; topics: string[] }> {
  return request("/api/assistant/messages");
}

/** Calls onUpdate each time there is more of the answer to show, and returns the finished one. */
export async function askAssistant(
  question: string,
  onUpdate: (message: AssistantMessage) => void
): Promise<AssistantMessage> {
  const response = await requestOk("/api/assistant/ask", { method: "POST", body: JSON.stringify({ question }) });
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let latest: AssistantMessage | null = null;
  let unread = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const lines = (unread + value).split("\n");
    unread = lines.pop()!; // the last line may be only half here
    for (const line of lines) {
      const { reply, error } = JSON.parse(line) as { reply?: AssistantMessage; error?: string };
      if (!reply) throw new Error(error);
      latest = reply;
      onUpdate(reply);
    }
  }
  if (!latest || latest.kind === "writing") throw new Error("The answer stopped halfway. Please ask again.");
  return latest;
}

export function clearAssistantMessages(): Promise<void> {
  return request("/api/assistant/messages", { method: "DELETE" });
}

// -----------------------------------------------------------------------------
// NEARBY CARE APIS
// -----------------------------------------------------------------------------

export function findNearbyCare(area: CareArea, kind: CareKind, government: boolean): Promise<NearbyCare> {
  const query = new URLSearchParams({
    lat: String(area.lat),
    lon: String(area.lon),
    kind,
    government: String(government),
  });
  return request(`/api/care/nearby?${query}`);
}

export async function findCareAreas(text: string): Promise<CareArea[]> {
  return (await request<{ areas: CareArea[] }>(`/api/care/areas?${new URLSearchParams({ q: text })}`)).areas;
}

// -----------------------------------------------------------------------------
// MEDICINE CABINET APIS
// -----------------------------------------------------------------------------

export async function listCabinet(): Promise<CabinetItem[]> {
  return (await request<{ items: CabinetItem[] }>("/api/cabinet")).items;
}

export function addToCabinet(item: CabinetInput): Promise<unknown> {
  return request("/api/cabinet", { method: "POST", body: JSON.stringify(item) });
}

export function changeInCabinet(id: string, item: CabinetInput): Promise<unknown> {
  return request(`/api/cabinet/${encodeURIComponent(id)}`, { method: "PUT", body: JSON.stringify(item) });
}

export function removeFromCabinet(id: string): Promise<void> {
  return request(`/api/cabinet/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function emptyCabinet(): Promise<void> {
  return request("/api/cabinet", { method: "DELETE" });
}

// -----------------------------------------------------------------------------
// MEDICINE SAFETY APIS
// -----------------------------------------------------------------------------

const asBody = ({ medicine_id, name }: ChosenMedicine) => (medicine_id ? { medicine_id } : { name });

export function checkMedicines(medicines: ChosenMedicine[]): Promise<SafetyCheck> {
  return request("/api/medicine-safety/check", { method: "POST", body: JSON.stringify({ medicines: medicines.map(asBody) }) });
}

/** Doses of the last 24 hours, newest first. */
export async function listLoggedDoses(): Promise<LoggedDose[]> {
  return (await request<{ doses: LoggedDose[] }>("/api/medicine-safety/doses")).doses;
}

export function logDose(medicine: ChosenMedicine, amount: number, takenAt: Date): Promise<unknown> {
  return request("/api/medicine-safety/doses", {
    method: "POST",
    body: JSON.stringify({ medicine: asBody(medicine), amount, taken_at: takenAt.toISOString() }),
  });
}

export function deleteLoggedDose(id: string): Promise<void> {
  return request(`/api/medicine-safety/doses/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function canITakeIt(
  medicine: ChosenMedicine,
  amount: number,
  hasRisk: boolean,
  logIsComplete: boolean
): Promise<DoseDecision> {
  return request("/api/medicine-safety/can-i-take-it", {
    method: "POST",
    body: JSON.stringify({ medicine: asBody(medicine), amount, has_risk: hasRisk, log_is_complete: logIsComplete }),
  });
}

// -----------------------------------------------------------------------------
// HEALTH PROFILE AND EMERGENCY APIS
// -----------------------------------------------------------------------------

export function fetchHealthProfile(): Promise<HealthProfileReply> {
  return request("/api/health-profile");
}

export function saveHealthProfile(profile: HealthProfile): Promise<HealthProfileReply> {
  return request("/api/health-profile", { method: "PUT", body: JSON.stringify(profile) });
}

export function deleteHealthProfile(): Promise<void> {
  return request("/api/health-profile", { method: "DELETE" });
}

export function fetchEmergencyCard(): Promise<EmergencyCard> {
  return request("/api/health-profile/card");
}

export async function fetchFirstAidGuides(): Promise<FirstAidGuide[]> {
  return (await request<{ guides: FirstAidGuide[] }>("/api/emergency/guides")).guides;
}
