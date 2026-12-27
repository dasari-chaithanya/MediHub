import React from "react";

/** Ayuva's sprout: two open leaves and a bud. */
export default function AyuvaLogo(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" {...props}>
      <path d="M24 45V26" stroke="#145a40" strokeWidth="3" strokeLinecap="round" />
      <path d="M24 34C10 35 4 27 4 16c12 0 20 6 20 18Z" fill="#1a7c5b" />
      <path d="M24 34C20 26 13 20 4 16c0 11 6 19 20 18Z" fill="#145a40" />
      <path d="M24 34c14 1 20-7 20-18-12 0-20 6-20 18Z" fill="#5fc498" />
      <path d="M24 34c4-8 11-14 20-18 0 11-6 19-20 18Z" fill="#2f9c72" />
      <path d="M24 25c-6-6-6-14 0-21 6 7 6 15 0 21Z" fill="#8fd6b4" />
      <path d="M24 25V4c6 7 6 15 0 21Z" fill="#5fc498" />
    </svg>
  );
}
