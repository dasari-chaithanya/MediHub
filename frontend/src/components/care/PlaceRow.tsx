import React from "react";
import { Navigation, Phone } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { CarePlace } from "@/types/care";

/** One place with its distance, phone and directions. */
export default function PlaceRow({ place }: { place: CarePlace }) {
  const address = place.pin && !place.address.includes(place.pin) ? `${place.address} ${place.pin}`.trim() : place.address;
  return (
    <div className="p-4 transition-colors hover:bg-background sm:px-6 sm:py-5 flex flex-col sm:flex-row sm:items-center gap-3">
      <div className="flex-1 min-w-0">
        <p className="text-base font-bold leading-snug text-text-primary break-words">
          {place.name}
          {place.government && (
            <span className="ml-2 px-2 py-0.5 rounded-full bg-brand-light text-brand text-xs font-bold">Government</span>
          )}
        </p>
        <p className="mt-1 break-words text-sm text-text-secondary">
          <span className="font-bold text-brand-dark">{place.distance_km < 0.1 ? "Under 0.1" : place.distance_km} km</span>
          {address && `, ${address}`}
        </p>
      </div>
      <div className="flex flex-wrap gap-2 shrink-0">
        {place.phone && (
          <Button asChild variant="outline" size="sm">
            <a href={`tel:${place.phone}`} aria-label={`Call ${place.name}`}>
              <Phone className="w-3.5 h-3.5 mr-1.5" /> {place.phone}
            </a>
          </Button>
        )}
        <Button asChild variant="secondary" size="sm">
          <a
            href={`https://www.google.com/maps/dir/?api=1&destination=${place.lat},${place.lon}`}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`Directions to ${place.name}`}
          >
            <Navigation className="w-3.5 h-3.5 mr-1.5" /> Directions
          </a>
        </Button>
      </div>
    </div>
  );
}
