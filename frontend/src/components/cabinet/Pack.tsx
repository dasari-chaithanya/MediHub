import React from "react";
import type { MedicineKind } from "@/types/medicine";

/** A drawing of how a kind of medicine comes. It stands on the bottom edge. */
export default function Pack({ kind, className }: { kind: MedicineKind; className?: string }) {
  return (
    <svg viewBox="0 0 90 100" aria-hidden="true" className={className}>
      {PACKS[kind]}
    </svg>
  );
}

const Label = ({ x, y, width, colour }: { x: number; y: number; width: number; colour: string }) => (
  <>
    <rect x={x} y={y} width={width} height="5" rx="2.5" fill={colour} />
    <rect x={x} y={y + 9} width={width * 0.6} height="4" rx="2" fill={colour} opacity="0.5" />
  </>
);

const strip = (colour: string, isCapsule: boolean) => (
  <>
    {/* The box behind the strip */}
    <path d="M32 26h48v74H32Z" fill={isCapsule ? "#a9c8f2" : "#8fd6b4"} />
    <path d="M32 26h48v14H32Z" fill={isCapsule ? "#3f7fd6" : "#1a7c5b"} />
    <Label x={60} y={48} width={14} colour="#ffffff" />
    <rect x="10" y="36" width="42" height="64" rx="6" fill="#e6edea" stroke="#b5c4bc" strokeWidth="1.5" />
    {[48, 68, 88].map((y) =>
      [21, 41].map((x) =>
        isCapsule ? (
          <g key={`${x}${y}`}>
            <rect x={x - 4.5} y={y - 8} width="9" height="16" rx="4.5" fill={colour} />
            <path d={`M${x - 4.5} ${y}h9v3.5a4.5 4.5 0 0 1-9 0Z`} fill="#ffffff" opacity="0.8" />
          </g>
        ) : (
          <circle key={`${x}${y}`} cx={x} cy={y} r="7" fill={colour} stroke="#ffffff" strokeWidth="2" />
        )
      )
    )}
  </>
);

const PACKS: Record<MedicineKind, React.ReactNode> = {
  tablet: strip("#5fc498", false),
  capsule: strip("#3f7fd6", true),
  liquid: (
    <>
      <rect x="32" y="8" width="26" height="16" rx="3" fill="#f4f7f6" stroke="#c8d8d0" strokeWidth="1.5" />
      <path d="M36 24h18v8c0 5 14 7 14 17v45a6 6 0 0 1-6 6H28a6 6 0 0 1-6-6V49c0-10 14-12 14-17Z" fill="#8a5bb8" />
      <path d="M22 56h46v30H22Z" fill="#f8f4fc" />
      <Label x={29} y={63} width={32} colour="#8a5bb8" />
    </>
  ),
  drops: (
    <>
      <path d="M41 22h8l3 14H38Z" fill="#ffffff" stroke="#a9c8f2" strokeWidth="1.5" />
      <rect x="33" y="36" width="24" height="12" rx="2" fill="#3f7fd6" />
      <path d="M30 48h30v46a6 6 0 0 1-6 6H36a6 6 0 0 1-6-6Z" fill="#cfe0f8" />
      <path d="M30 60h30v24H30Z" fill="#ffffff" />
      <Label x={35} y={66} width={20} colour="#3f7fd6" />
    </>
  ),
  skin: (
    <>
      <path d="M24 12h42l-6 70H30Z" fill="#d9c5ec" />
      <path d="M22 8h46v7H22Z" fill="#b48ad6" />
      <rect x="31" y="82" width="28" height="18" rx="3" fill="#8a5bb8" />
      <path d="M27 32h36l-2 28H29Z" fill="#ffffff" />
      <Label x={33} y={39} width={24} colour="#8a5bb8" />
    </>
  ),
  inhaler: (
    <>
      <rect x="34" y="8" width="26" height="40" rx="6" fill="#d7dfdb" />
      <path d="M28 30h38v52h12v18H28Z" fill="#f29a55" />
      <path d="M66 82h12v18H66Z" fill="#c2570c" />
      <rect x="33" y="42" width="28" height="24" rx="2" fill="#ffffff" />
      <Label x={37} y={48} width={20} colour="#f29a55" />
    </>
  ),
  injection: (
    <>
      <rect x="31" y="22" width="28" height="10" rx="2" fill="#f29a55" />
      <path d="M35 32h20v8c0 4 9 5 9 12v42a6 6 0 0 1-6 6H32a6 6 0 0 1-6-6V52c0-7 9-8 9-12Z" fill="#e4edf0" stroke="#bccdd2" strokeWidth="1.5" />
      <path d="M26 60h38v26H26Z" fill="#ffffff" />
      <Label x={32} y={67} width={26} colour="#f29a55" />
    </>
  ),
  other: (
    <>
      <path d="M18 28h54v72H18Z" fill="#cfe0f8" />
      <path d="M18 28h54v16H18Z" fill="#3f7fd6" />
      <path d="M45 56v24M33 68h24" stroke="#3f7fd6" strokeWidth="8" strokeLinecap="round" />
    </>
  ),
};
