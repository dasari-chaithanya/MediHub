import React from "react";

/** A lotus, for Wellness. Drawn in the style of the lucide icons beside it. */
export default function LotusIcon(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>
      <path d="M12 19c-3.5-3.5-3.5-10 0-14 3.5 4 3.5 10.5 0 14Z" />
      <path d="M8.9 9.2C7.500 8.300 6.200 7.900 5 7.900c-.2 5 2 9.300 7 11.100 5-1.800 7.200-6.100 7-11.100-1.200 0-2.500.4-3.900 1.300" />
      <path d="M4.800 12.200c-1 .1-1.900.4-2.800 1 1.700 3.800 5.200 5.900 10 5.800 4.800.1 8.300-2 10-5.800-.9-.6-1.800-.9-2.800-1" />
    </svg>
  );
}
