"use client";

import { useEffect } from "react";
import { useParams, useRouter } from "next/navigation";

export default function MedidexMedicineRedirect() {
  const params = useParams();
  const router = useRouter();
  const medicineId = (params?.medicine_id as string) || "";

  useEffect(() => {
    if (medicineId) {
      router.replace(`/medicines/${encodeURIComponent(medicineId)}`);
    } else {
      router.replace("/medidex");
    }
  }, [medicineId, router]);

  return (
    <div className="flex items-center justify-center py-16">
      <div className="w-8 h-8 rounded-full border-4 border-brand-light border-t-brand animate-spin" />
    </div>
  );
}
