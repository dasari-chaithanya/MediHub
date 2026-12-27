import React from "react";
import styles from "@/components/ui/motion.module.css";

const BACK = [-104, -76, -48, 48, 76, 104];
const FRONT = [-64, -34, 34, 64, 0];

/** A lotus that opens and closes with the breath. */
export default function Lotus({ isOpen, seconds }: { isOpen: boolean; seconds: number }) {
  const petal = (angle: number): React.CSSProperties => ({
    transform: isOpen ? `rotate(${angle}deg)` : `rotate(${angle * 0.24}deg) scale(0.8)`,
    transitionDuration: `${seconds}s`,
  });

  return (
    <svg viewBox="-200 -150 400 220" aria-hidden="true" className="mx-auto h-auto w-full max-w-md overflow-visible">
      <ellipse cy="34" rx="176" ry="26" fill="#0c4230" />
      <path d="M-150 30c30-30 100-34 150-12 50-22 120-18 150 12-40 22-100 26-150 16-50 10-110 6-150-16Z" fill="#2f8f69" />
      <path d="M0 18c50-22 120-18 150 12-40 22-100 26-150 16Z" fill="#247a58" />
      <g transform="translate(0 26)">
        {BACK.map((angle) => (
          <g key={angle} className={styles.petal} style={petal(angle)}>
            <path d="M0 0C-44-44-40-116 0-164 40-116 44-44 0 0Z" fill="#8c68c4" />
            <path d="M0 0V-164C40-116 44-44 0 0Z" fill="#7a55b4" />
          </g>
        ))}
        {FRONT.map((angle) => (
          <g key={angle} className={styles.petal} style={petal(angle)}>
            <path d="M0 0C-46-40-42-104 0-148 42-104 46-40 0 0Z" fill="#dccbf2" />
            <path d="M0 0V-148C42-104 46-40 0 0Z" fill="#c3a8e6" />
          </g>
        ))}
        <ellipse cy="-6" rx="30" ry="14" fill="#f6d58a" />
      </g>
    </svg>
  );
}
