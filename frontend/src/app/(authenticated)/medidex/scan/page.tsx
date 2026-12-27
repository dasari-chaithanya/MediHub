"use client";

import React, { useState, useRef, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { AlertTriangle, ArrowRight, Camera, CheckCircle2, ScanLine, ShieldCheck, UploadCloud } from "lucide-react";
import SameNameWarning from "@/components/medicine-safety/SameNameWarning";
import { formLook } from "@/components/medidex/form-look";
import { BackLink } from "@/components/ui/back-link";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { TONES } from "@/components/ui/tile";
import { cn } from "@/lib/utils";
import styles from "@/components/ui/motion.module.css";
import { recognizeMedicine } from "@/lib/api";
import { RecognitionResponse, RecognitionCandidate } from "@/types/medicine";

const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB
const ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "image/webp"];

export default function MedicineScanPage() {
  const router = useRouter();

  // Input & preview state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [fileDetails, setFileDetails] = useState<{ name: string; size: string } | null>(null);

  const [workflowState, setWorkflowState] = useState<
    "idle" | "preview" | "analyzing" | "result" | "error"
  >("idle");

  // Recognition response
  const [recognitionResult, setRecognitionResult] = useState<RecognitionResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Camera capture modal state
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const openFiles = () => fileInputRef.current?.click();
  const [isDragging, setIsDragging] = useState(false);

  // Format bytes to human-readable size
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  // Validate and stage an image file
  const handleFileSelection = useCallback((file: File | undefined) => {
    if (!file) return;

    // Validate type
    if (!ALLOWED_MIME_TYPES.includes(file.type)) {
      setErrorMessage("This kind of file can't be read. Please choose a JPG, PNG or WEBP photo.");
      setWorkflowState("error");
      return;
    }

    // Validate size
    if (file.size > MAX_FILE_SIZE_BYTES) {
      setErrorMessage("This photo is too large. Please choose one under 10 MB.");
      setWorkflowState("error");
      return;
    }

    setSelectedFile(file);
    setImagePreview(URL.createObjectURL(file));
    setFileDetails({
      name: file.name,
      size: formatFileSize(file.size),
    });
    setErrorMessage(null);
    setWorkflowState("preview");
  }, []);

  // Stop live browser camera
  const stopCamera = useCallback(() => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    setIsCameraActive(false);
  }, []);

  // Cleanup object URL on unmount or file reset
  useEffect(() => {
    return () => {
      if (imagePreview) {
        URL.revokeObjectURL(imagePreview);
      }
      stopCamera();
    };
  }, [imagePreview, stopCamera]);

  // Start live browser camera
  const startCamera = async () => {
    setCameraError(null);

    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error("This browser can't open the camera. You can upload a photo instead.");
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });

      mediaStreamRef.current = stream;
      setIsCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play().catch(() => {});
        }
      }, 50);
    } catch (caught) {
      const err = caught instanceof Error ? caught : new Error();
      console.warn("Camera stream failed:", err);
      setIsCameraActive(false);
      const isPermission =
        err.name === "NotAllowedError" ||
        err.name === "PermissionDeniedError" ||
        err.message?.toLowerCase().includes("permission");
      const msg = isPermission
        ? "The camera is blocked for this site. You can upload a photo instead."
        : (err.message || "The camera couldn't be opened. You can upload a photo instead.");
      setCameraError(msg);
    }
  };

  // Capture frame from camera video
  const capturePhoto = () => {
    if (!videoRef.current) return;

    const video = videoRef.current;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;

    const ctx = canvas.getContext("2d");
    if (ctx) {
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(
        (blob) => {
          if (blob) {
            const capturedFile = new File([blob], `camera_capture_${Date.now()}.jpg`, {
              type: "image/jpeg",
            });
            stopCamera();
            handleFileSelection(capturedFile);
          }
        },
        "image/jpeg",
        0.92
      );
    }
  };

  // Trigger analysis call to backend
  const handleAnalyze = async () => {
    if (!selectedFile) return;

    setWorkflowState("analyzing");
    setErrorMessage(null);

    try {
      const response = await recognizeMedicine(selectedFile);
      setRecognitionResult(response);
      setWorkflowState("result");
    } catch (err) {
      setErrorMessage((err instanceof Error && err.message) || "The scanner couldn't be reached. Please try again.");
      setWorkflowState("error");
    }
  };

  // Reset entire workflow
  const handleReset = () => {
    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
    }
    setSelectedFile(null);
    setImagePreview(null);
    setFileDetails(null);
    setRecognitionResult(null);
    setErrorMessage(null);
    setWorkflowState("idle");
  };

  return (
    <div className="mx-auto max-w-4xl space-y-5 pb-12">
      <BackLink href="/medidex">MediDex</BackLink>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-text-primary">Scan a medicine strip</h1>
        <p className="mt-1 text-sm text-text-secondary sm:text-base">Take or upload a photo of the printed side, and Ayuva reads the label.</p>
      </div>

      {/* Kept outside the steps, so a photo can be replaced from any of them */}
      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        aria-label="Photo of the medicine"
        onChange={(e) => {
          handleFileSelection(e.target.files?.[0]);
          e.target.value = ""; // so the same photo can be chosen again
        }}
        className="hidden"
      />

      {workflowState === "idle" && (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragging(false);
            handleFileSelection(e.dataTransfer.files[0]);
          }}
          className={cn(
            styles.rise,
            "flex flex-col items-center gap-6 rounded-3xl border-2 border-dashed px-5 py-10 text-center transition-colors sm:py-14",
            isDragging ? "border-brand bg-brand-light" : "border-border-strong bg-surface"
          )}
        >
          {/* A strip inside a camera frame */}
          <svg viewBox="0 0 220 150" aria-hidden="true" className="h-36 w-auto">
            <g className={styles.float}>
              <rect x="38" y="34" width="144" height="82" rx="12" fill="#d4ede3" />
              {[66, 110, 154].map((x) =>
                [57, 93].map((y) => (
                  <g key={`${x},${y}`}>
                    <circle cx={x} cy={y} r="14" fill="#8fbfa8" />
                    <circle cx={x} cy={y - 1.5} r="11" fill="#fff" />
                  </g>
                ))
              )}
            </g>
            <path d="M8 36V20A12 12 0 0 1 20 8H36M184 8h16a12 12 0 0 1 12 12v16M212 114v16a12 12 0 0 1-12 12h-16M36 142H20a12 12 0 0 1-12-12v-16" fill="none" stroke="#1a7c5b" strokeWidth="6" strokeLinecap="round" />
          </svg>
          <div className="flex w-full max-w-sm flex-col gap-3 sm:flex-row">
            <Button size="lg" onClick={startCamera} className="gap-2 px-4 text-sm sm:flex-1">
              <Camera className="h-5 w-5" /> Take a photo
            </Button>
            <Button size="lg" variant="outline" onClick={openFiles} className="gap-2 px-4 text-sm sm:flex-1">
              <UploadCloud className="h-5 w-5" /> Upload a photo
            </Button>
          </div>
          {cameraError && (
            <p role="alert" className="flex max-w-md items-start gap-2 rounded-2xl bg-[#fef1e8] p-4 text-left text-sm text-text-primary">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-warning" /> {cameraError}
            </p>
          )}
          <p className="text-sm text-text-secondary">Or drop a photo here. JPG, PNG or WEBP, up to 10 MB.</p>
        </div>
      )}

      {(workflowState === "preview" || workflowState === "analyzing") && imagePreview && (
        <div className="space-y-5 rounded-3xl border border-border bg-surface p-5 text-center sm:p-8">
          <div className="relative mx-auto flex h-72 max-w-xl items-center justify-center overflow-hidden rounded-2xl bg-brand-dark">
            <img src={imagePreview} alt="Your medicine" className="h-full w-full object-contain" />
            {workflowState === "analyzing" && (
              <div className={cn(styles.scan, "absolute inset-x-0 h-1 bg-[#5fc498] shadow-[0_0_24px_8px_rgb(95_196_152/0.6)]")} />
            )}
          </div>
          {workflowState === "analyzing" ? (
            <div role="status">
              <p className="text-lg font-bold text-text-primary">Reading the label…</p>
              <p className="mt-1 text-sm text-text-secondary">This takes about 10 to 20 seconds.</p>
            </div>
          ) : (
            <>
              {fileDetails && (
                <p className="break-words text-sm text-text-secondary">
                  {fileDetails.name}, {fileDetails.size}
                </p>
              )}
              <div className="flex flex-wrap justify-center gap-3">
                <Button size="lg" onClick={handleAnalyze} className="gap-2 px-6 text-sm">
                  <ScanLine className="h-5 w-5" /> Read the label
                </Button>
                <Button size="lg" variant="outline" onClick={openFiles} className="px-6 text-sm">Use another photo</Button>
                <Button size="lg" variant="ghost" onClick={handleReset} className="px-6 text-sm">Cancel</Button>
              </div>
            </>
          )}
        </div>
      )}

      {workflowState === "result" && recognitionResult && (
        <div className="space-y-5 animate-slide-up">
          {recognitionResult.status === "model_unavailable" && (
            <Outcome title="The scanner isn't set up on this server" text="Tesseract OCR isn't installed, so photos can't be read. You can still search for a medicine by name.">
              <Button size="lg" className="px-6 text-sm" onClick={() => router.push("/medidex")}>Search by name</Button>
              <Button size="lg" variant="outline" className="px-6 text-sm" onClick={handleReset}>Try another photo</Button>
            </Outcome>
          )}

          {(["no_match", "invalid_image", "processing_error"].includes(recognitionResult.status) ||
            (recognitionResult.status === "success" && !recognitionResult.candidates.length)) && (
            <Outcome
              title={["no_match", "success"].includes(recognitionResult.status) ? "We don't recognise this medicine" : "We couldn't read this photo"}
              text={
                ["no_match", "success"].includes(recognitionResult.status)
                  ? "Its name couldn't be read, or it isn't in our list. Try the printed side of the strip in good light, or ask a pharmacist."
                  : "Try a clear JPG, PNG or WEBP photo of the printed side of the strip."
              }
            >
              <Button size="lg" className="px-6 text-sm" onClick={handleReset}>Take another photo</Button>
              <Button size="lg" variant="outline" className="px-6 text-sm" onClick={() => router.push("/medidex")}>Search by name</Button>
            </Outcome>
          )}

          {["success", "low_confidence"].includes(recognitionResult.status) &&
            (recognitionResult.candidates.length > 0 || recognitionResult.status === "low_confidence") && (
              <>
                {recognitionResult.status === "success" ? (
                  <div className="flex items-start gap-3 rounded-3xl bg-brand-light p-5 text-text-primary">
                    <ShieldCheck className="mt-0.5 h-6 w-6 shrink-0 text-brand" />
                    <div>
                      <h2 className="text-base font-bold">Possible match</h2>
                      <p className="mt-1 text-sm leading-relaxed">Check the name, every ingredient and the strength against your strip before you use it.</p>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-start gap-3 rounded-3xl bg-[#fef1e8] p-5 text-text-primary">
                    <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-warning" />
                    <div>
                      <h2 className="text-base font-bold">We aren&apos;t sure which medicine this is</h2>
                      <p className="mt-1 text-sm leading-relaxed">
                        Only part of the label could be read. Compare the full name, every ingredient and the strength below with your
                        strip. If anything differs, it isn&apos;t your medicine.
                      </p>
                    </div>
                  </div>
                )}
                {/* The photo stays beside the matches, to compare them */}
                <div className="grid items-start gap-5 md:grid-cols-[240px_1fr]">
                  {imagePreview && (
                    <img src={imagePreview} alt="Your medicine" className="max-h-72 w-full rounded-3xl bg-brand-dark object-contain md:sticky md:top-4" />
                  )}
                  <div className="min-w-0 space-y-4">
                    {recognitionResult.candidates.map((cand, i) => (
                      <CandidateCard key={cand.medicine_id} candidate={cand} order={i + 1} />
                    ))}
                  </div>
                </div>
                <div className="flex flex-wrap justify-center gap-3">
                  <Button size="lg" onClick={handleReset} className="px-6 text-sm">Scan another strip</Button>
                  <Button size="lg" variant="outline" onClick={() => router.push("/medidex")} className="px-6 text-sm">Search by name</Button>
                </div>
              </>
            )}
        </div>
      )}

      {workflowState === "error" && (
        <Outcome title="This photo couldn't be used" text={errorMessage || "Please try another photo."}>
          <Button size="lg" className="px-6 text-sm" onClick={handleReset}>Try another photo</Button>
          <Button size="lg" variant="outline" className="px-6 text-sm" onClick={() => router.push("/medidex")}>Search by name</Button>
        </Outcome>
      )}

      <p className="text-center text-sm leading-relaxed text-text-secondary">
        Use good light and fit the whole printed side in the photo. The photo is deleted once it has been read. If in doubt, ask a pharmacist.
      </p>

      <Dialog open={isCameraActive} title="Take a photo" description="Fit the printed side of the strip inside the frame." onClose={stopCamera}>
        <div className="relative aspect-4/3 overflow-hidden rounded-2xl bg-black">
          <video ref={videoRef} playsInline autoPlay muted className="h-full w-full object-cover" />
          <svg viewBox="0 0 400 300" preserveAspectRatio="none" aria-hidden="true" className="pointer-events-none absolute inset-0 h-full w-full">
            <path d="M30 80V44a14 14 0 0 1 14-14H80M320 30h36a14 14 0 0 1 14 14v36M370 220v36a14 14 0 0 1-14 14h-36M80 270H44a14 14 0 0 1-14-14v-36" fill="none" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
          </svg>
        </div>
        <div className="mt-5 flex gap-3">
          <Button size="lg" onClick={capturePhoto} className="flex-1 gap-2 text-sm">
            <Camera className="h-5 w-5" /> Take photo
          </Button>
          <Button size="lg" variant="outline" onClick={stopCamera} className="text-sm">Cancel</Button>
        </div>
      </Dialog>
    </div>
  );
}

/** Said when there is no medicine to show. */
function Outcome({ title, text, children }: { title: string; text: string; children: React.ReactNode }) {
  return (
    <div role="alert" className="space-y-5 rounded-3xl border border-border bg-surface px-5 py-10 text-center animate-slide-up">
      <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#fef1e8] text-[#c2570c]">
        <AlertTriangle className="h-7 w-7" />
      </span>
      <div className="mx-auto max-w-md">
        <h2 className="text-xl font-bold text-text-primary">{title}</h2>
        <p className="mt-2 text-sm leading-relaxed text-text-secondary">{text}</p>
      </div>
      <div className="flex flex-wrap justify-center gap-3">{children}</div>
    </div>
  );
}

function CandidateCard({ candidate, order }: { candidate: RecognitionCandidate; order: number }) {
  const { medicine, evidence } = candidate;
  const { icon: Icon, tone } = formLook(medicine.dosage_form);

  const checks = evidence
    ? [
        { label: "Name", ok: evidence.name_read },
        {
          label: `Ingredients ${evidence.ingredients_read} of ${evidence.ingredients_total}`,
          ok: evidence.ingredients_read === evidence.ingredients_total && !evidence.other_ingredients_read,
        },
        { label: "Strength", ok: evidence.strength_read },
      ]
    : [];

  return (
    <div className={styles.rise} style={{ "--order": order } as React.CSSProperties}>
      <Link
        href={`/medicines/${encodeURIComponent(candidate.medicine_id)}`}
        className={cn(styles.tile, "group block rounded-3xl border border-border bg-surface p-5")}
      >
        <div className="flex items-start gap-3">
          <span className={cn(styles.icon, "flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl", TONES[tone])}>
            <Icon className="h-5 w-5" />
          </span>
          <div className="min-w-0 flex-1">
            <h3 className="text-base font-bold leading-snug text-text-primary">{medicine.product_name}</h3>
            <p className="text-xs font-medium text-text-secondary">{medicine.dosage_form}</p>
          </div>
          <ArrowRight className="h-5 w-5 shrink-0 text-brand transition-transform group-hover:translate-x-1" />
        </div>

        {/* Never shortened: a hidden second ingredient is how medicines get mixed up. */}
        <p className="mt-4 text-sm font-semibold leading-relaxed text-text-primary">{medicine.generic_composition}</p>

        {checks.length > 0 && (
          <ul className="mt-4 flex flex-wrap gap-2" aria-label="What was read on the label">
            {checks.map((check) => (
              <li
                key={check.label}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold",
                  check.ok ? "bg-brand-light text-brand-dark" : "bg-[#fef1e8] text-[#9a3f04]"
                )}
              >
                {check.ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
                {check.label} {check.ok ? "read" : "not confirmed"}
              </li>
            ))}
          </ul>
        )}

        <SameNameWarning medicine={{ medicine_id: medicine.medicine_id, name: medicine.product_name }} className="mt-4" />
      </Link>
    </div>
  );
}
