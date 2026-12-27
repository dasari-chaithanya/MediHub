import React from "react";
import styles from "@/components/ui/motion.module.css";

/* Drawings for the top of each page. They share the sprout's leaves, one light from the left and the same greens.
   They are decoration, so screen readers skip them. */

const LEAF = "M0 0C16-36 60-48 100-24 78 10 30 20 0 0Z";
const LEAF_SHADE = "M0 0C34-10 66-18 100-24 78 10 30 20 0 0Z";

const order = (n: number) => ({ "--order": n }) as React.CSSProperties;

export function Leaf({ transform, dark, n = 0 }: { transform: string; dark?: boolean; n?: number }) {
  return (
    <g transform={transform}>
      <g className={styles.grow} style={order(n)}>
        <path d={LEAF} fill={dark ? "#0f6a4c" : "#8fd6b4"} />
        <path d={LEAF_SHADE} fill={dark ? "#0b5a41" : "#4fae84"} />
      </g>
    </g>
  );
}

function Art({ children, label }: { children: React.ReactNode; label: string }) {
  return (
    <svg viewBox="0 0 360 280" preserveAspectRatio="xMidYMax meet" aria-hidden="true" data-art={label} className="h-full w-full overflow-visible">
      {children}
    </svg>
  );
}

/** Two halves of a capsule, lying along x. */
function Capsule({ transform, left, right, n = 0 }: { transform: string; left: string; right: string; n?: number }) {
  return (
    <g transform={transform}>
      <g className={styles.float} style={order(n)}>
        <path d="M0-30H-52a30 30 0 0 0 0 60H0Z" fill={left} />
        <path d="M0-30H52a30 30 0 0 1 0 60H0Z" fill={right} />
        <path d="M-52 30H52a30 30 0 0 0 28-20H-80a30 30 0 0 0 28 20Z" fill="#0c4230" opacity="0.18" />
        <path d="M-54-17H44" stroke="#fff" strokeOpacity="0.55" strokeWidth="7" strokeLinecap="round" />
      </g>
    </g>
  );
}

/** Home: the sun or the moon for the time of day, over a sprout. */
export function DayArt({ hour }: { hour: number }) {
  const night = hour < 6 || hour >= 19;
  // The sun climbs until noon and sinks after it
  const height = night ? 74 : 60 + Math.abs(12.5 - hour) * 12;
  return (
    <Art label="day">
      {night ? (
        <g className={styles.drop}>
          <path d="M262 34a46 46 0 1 0 40 68 38 38 0 0 1-40-68Z" fill="#f3e9c6" />
          <g fill="#d4ede3">
            <circle cx="120" cy="52" r="3" />
            <circle cx="180" cy="26" r="2" />
            <circle cx="64" cy="98" r="2" />
            <circle cx="330" cy="40" r="2.5" />
          </g>
        </g>
      ) : (
        <g className={styles.drop}>
          <circle cx="262" cy={height} r="62" fill="#f6d58a" opacity="0.16" />
          <circle cx="262" cy={height} r="42" fill={hour >= 17 || hour < 8 ? "#f2b56b" : "#f6d58a"} />
        </g>
      )}
      <path d="M-20 280C40 190 130 176 214 214s120 30 190 8v58Z" fill="#0f6a4c" />
      <g className={styles.sway}>
        <path className={styles.stem} d="M170 300C164 250 196 214 184 150" pathLength={1} fill="none" stroke="#8fd6b4" strokeWidth="6" strokeLinecap="round" />
        <Leaf transform="translate(174 250) rotate(6) scale(1.1)" />
        <Leaf transform="translate(184 212) scale(-1.15 1.15)" n={1} />
        <Leaf transform="translate(186 178) rotate(-10)" n={2} />
        <Leaf transform="translate(184 152) scale(-0.9 0.9) rotate(-34)" n={3} />
      </g>
    </Art>
  );
}

/** Assistant: an open guideline book with a sprout growing out of it. */
export function BookArt() {
  return (
    <Art label="book">
      <Leaf transform="translate(60 268) rotate(-70) scale(1.3)" dark />
      <Leaf transform="translate(318 268) scale(-1.3 1.3) rotate(-66)" dark n={1} />
      <path className={styles.stem} d="M180 196C178 150 190 120 182 74" pathLength={1} fill="none" stroke="#8fd6b4" strokeWidth="6" strokeLinecap="round" />
      <Leaf transform="translate(181 150) rotate(-4)" n={1} />
      <Leaf transform="translate(185 122) scale(-1 1)" n={2} />
      <Leaf transform="translate(182 78) rotate(-62) scale(0.7)" n={3} />
      <path d="M180 200C146 172 96 168 48 180v78c48-12 98-8 132 14Z" fill="#f3faf6" />
      <path d="M180 200c34-28 84-32 132-20v78c-48-12-98-8-132 14Z" fill="#d4ede3" />
      <path d="M48 258c48-12 98-8 132 14 34-22 84-26 132-14v10c-48-10-98-6-132 12-34-18-84-22-132-12Z" fill="#8fd6b4" />
      <g stroke="#8fbfa8" strokeWidth="4" strokeLinecap="round">
        <path d="M72 200c28-4 56-2 82 10M72 218c28-4 56-2 82 10M72 236c20-3 40-2 60 5" fill="none" />
        <path d="M288 200c-28-4-56-2-82 10M288 218c-28-4-56-2-82 10M288 236c-20-3-40-2-60 5" fill="none" stroke="#74ab90" />
      </g>
    </Art>
  );
}

/** MediDex: a capsule, a tablet and a strip. */
export function MedicineArt() {
  return (
    <Art label="medicines">
      <Leaf transform="translate(318 274) scale(-1.5 1.5) rotate(-60)" dark />
      <g transform="translate(92 172) rotate(-16)">
        <g className={styles.float} style={order(2)}>
          <rect x="-66" y="-84" width="132" height="176" rx="14" fill="#d4ede3" />
          <path d="M-66 74h132v4a14 14 0 0 1-14 14H-52a14 14 0 0 1-14-14Z" fill="#a9d3bf" />
          {[-52, 0, 52].map((y) =>
            [-30, 30].map((x) => (
              <g key={`${x},${y}`}>
                <circle cx={x} cy={y} r="20" fill="#8fbfa8" />
                <circle cx={x} cy={y - 2} r="16" fill="#fff" />
                <path d={`M${x - 9} ${y - 2}h18`} stroke="#c8e6d8" strokeWidth="2.5" />
              </g>
            ))
          )}
        </g>
      </g>
      <Capsule transform="translate(236 104) rotate(-32) scale(1.15)" left="#f2a25c" right="#fdf1e4" />
      <g className={styles.float} style={order(1)}>
        <ellipse cx="248" cy="222" rx="46" ry="46" fill="#a9d3bf" />
        <ellipse cx="248" cy="215" rx="46" ry="44" fill="#f8fcfa" />
        <path d="M216 215h64" stroke="#c8e6d8" strokeWidth="5" strokeLinecap="round" />
      </g>
    </Art>
  );
}

/** Medicine safety: a shield between two capsules. */
export function ShieldArt() {
  return (
    <Art label="shield">
      <Leaf transform="translate(120 268) scale(-1.25 1.25) rotate(-38)" dark />
      <Leaf transform="translate(240 268) rotate(-38) scale(1.25)" dark n={1} />
      <path d="M180 44c30 22 62 30 92 32 0 90-26 146-92 178-66-32-92-88-92-178 30-2 62-10 92-32Z" fill="#8fd6b4" />
      <path d="M180 44c30 22 62 30 92 32 0 90-26 146-92 178Z" fill="#4fae84" />
      <path d="M180 66c24 16 48 23 72 26-2 70-24 112-72 138-48-26-70-68-72-138 24-3 48-10 72-26Z" fill="#145a40" />
      <path className={styles.tick} d="M146 150l26 26 46-52" pathLength={1} fill="none" stroke="#e8f5f0" strokeWidth="14" strokeLinecap="round" strokeLinejoin="round" />
      <Capsule transform="translate(66 212) rotate(24) scale(0.78)" left="#fdf1e4" right="#f2a25c" />
      <Capsule transform="translate(296 206) rotate(-28) scale(0.78)" left="#b79be0" right="#f3ebf9" n={1} />
    </Art>
  );
}

/** Health profile: a card with a heartbeat. */
export function ProfileArt() {
  return (
    <Art label="profile">
      <Leaf transform="translate(300 270) scale(-1.4 1.4) rotate(-64)" dark />
      <Leaf transform="translate(64 270) rotate(-58) scale(1.2)" dark n={1} />
      <g transform="rotate(-5 180 150)">
        <rect x="78" y="52" width="204" height="206" rx="22" fill="#a9d3bf" />
        <rect x="78" y="46" width="204" height="204" rx="22" fill="#f8fcfa" />
        <rect x="142" y="30" width="76" height="32" rx="12" fill="#4fae84" />
        <circle cx="122" cy="112" r="22" fill="#d4ede3" />
        <circle cx="122" cy="105" r="8" fill="#1a7c5b" />
        <path d="M108 124c2-12 26-12 28 0" fill="#1a7c5b" />
        <path d="M160 102h92M160 122h60" stroke="#c8e6d8" strokeWidth="8" strokeLinecap="round" />
        <path className={styles.pulseLine} d="M102 192h38l12-26 20 50 16-34 8 10h62" pathLength={1} fill="none" stroke="#dc5a4a" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    </Art>
  );
}

/** Health Locker: papers in a locked folder. */
export function LockerArt() {
  return (
    <Art label="locker">
      <Leaf transform="translate(66 270) rotate(-62) scale(1.2)" dark />
      <path d="M62 92a16 16 0 0 1 16-16h66l22 24h116a16 16 0 0 1 16 16v132H62Z" fill="#2f8f69" />
      <g className={styles.drop} style={order(0)}>
        <rect x="96" y="54" width="116" height="150" rx="8" fill="#e9f1fd" transform="rotate(-5 154 129)" />
        <path d="M116 88h70M118 106h56" stroke="#a9c5ef" strokeWidth="7" strokeLinecap="round" transform="rotate(-5 154 129)" />
      </g>
      <g className={styles.drop} style={order(1)}>
        <rect x="150" y="62" width="116" height="150" rx="8" fill="#fff" transform="rotate(6 208 137)" />
        <path d="M170 96h70M170 114h50" stroke="#c8e6d8" strokeWidth="7" strokeLinecap="round" transform="rotate(6 208 137)" />
      </g>
      <path d="M46 144a14 14 0 0 1 14-16h240a14 14 0 0 1 14 16l-14 100a18 18 0 0 1-18 16H78a18 18 0 0 1-18-16Z" fill="#8fd6b4" />
      <path d="M53 194h254l-7 50a18 18 0 0 1-18 16H78a18 18 0 0 1-18-16Z" fill="#6cc19a" />
      <path d="M162 186v-12a18 18 0 0 1 36 0v12" fill="none" stroke="#0c4230" strokeWidth="9" />
      <rect x="148" y="184" width="64" height="50" rx="12" fill="#145a40" />
      <path d="M180 202v14" stroke="#d4ede3" strokeWidth="8" strokeLinecap="round" />
    </Art>
  );
}

function Pin({ x, y, size, colour, shade, n }: { x: number; y: number; size: number; colour: string; shade: string; n: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${size})`}>
      <ellipse rx="20" ry="5" fill="#0a3728" />
      <g className={styles.drop} style={order(n)}>
        <path d="M0 0C-30-38-42-56-42-78a42 42 0 0 1 84 0C42-56 30-38 0 0Z" fill={colour} />
        <path d="M0 0V-120A42 42 0 0 1 42-78C42-56 30-38 0 0Z" fill={shade} />
        <circle cy="-78" r="24" fill="#fff" />
        <path d="M0-91v26M-13-78h26" stroke={shade} strokeWidth="8" strokeLinecap="round" />
      </g>
    </g>
  );
}

/** Find Care: pins on the hills. */
export function PinsArt() {
  return (
    <Art label="pins">
      <path d="M-20 280C20 176 104 150 176 196s130 26 210-14v98Z" fill="#0f6a4c" />
      <Pin x={74} y={186} size={0.72} colour="#8fd6b4" shade="#4fae84" n={1} />
      <path d="M-20 280c70-64 150-66 222-40s120 12 180-8v48Z" fill="#0b5a41" />
      <Pin x={290} y={214} size={0.86} colour="#9cc0f5" shade="#5f93e0" n={2} />
      <Pin x={182} y={244} size={1.35} colour="#f7b27a" shade="#e98a45" n={0} />
    </Art>
  );
}
