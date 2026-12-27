import type { CareArea } from "@/types/care";

/** Where the person is now, if the browser may share it and it is in India. */
export function currentPosition(): Promise<CareArea> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error("This browser can't share a location. Type your area instead."));
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords: { latitude: lat, longitude: lon } }) =>
        lat >= 6 && lat <= 38 && lon >= 68 && lon <= 98
          ? resolve({ name: "your location", inside: "", lat, lon })
          : reject(new Error("Ayuva only has places in India. Type an Indian area to search there.")),
      (error) =>
        reject(
          new Error(
            error.code === error.PERMISSION_DENIED
              ? "Location is blocked for this site. Type your area instead, or allow it in the browser."
              : "Your location couldn't be found. Type your area instead."
          )
        ),
      { enableHighAccuracy: true, timeout: 15000 }
    );
  });
}
