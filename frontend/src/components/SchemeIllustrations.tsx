import React from "react";

export const UrimaiqLogo: React.FC<{ className?: string }> = ({ className = "w-9 h-9" }) => (
  <svg viewBox="0 0 40 40" fill="none" className={className} aria-hidden="true">
    <circle cx="20" cy="20" r="19" fill="#E8F7F3" stroke="#DFE8F2" strokeWidth="1.5" />
    <path
      d="M20 8c-2.5 3.2-4 6.1-4 8.8 0 2.5 1.8 4.4 4 4.4s4-1.9 4-4.4C24 14.1 22.5 11.2 20 8Z"
      fill="#159C8A"
    />
    <path
      d="M11 22.5c0 4.5 3.8 8 9 9.5-3.2-2.2-5.1-5.1-5.1-8.4 0-1.2.2-2.2.5-3.1-2.5.4-4.4 1-4.4 2Z"
      fill="#12345B"
    />
    <path
      d="M29 22.5c0 4.5-3.8 8-9 9.5 3.2-2.2 5.1-5.1 5.1-8.4 0-1.2-.2-2.2-.5-3.1 2.5.4 4.4 1 4.4 2Z"
      fill="#1768A5"
    />
  </svg>
);

export const SecretariatIllustration: React.FC<{ className?: string }> = ({ className = "" }) => (
  <svg viewBox="0 0 420 180" fill="none" className={className} aria-hidden="true">
    <path d="M20 165 H400" stroke="#B7D2EE" strokeWidth="2" strokeLinecap="round" />
    <rect x="65" y="105" width="290" height="60" rx="3" fill="#FFFFFF" fillOpacity="0.82" stroke="#BED6EE" />
    <rect x="135" y="72" width="150" height="93" rx="3" fill="#FFFFFF" fillOpacity="0.92" stroke="#AECBE8" />
    <path d="M185 72 Q210 35 235 72 Z" fill="#DCEEFF" stroke="#98BDE2" />
    <line x1="210" y1="24" x2="210" y2="48" stroke="#1768A5" strokeWidth="2" />
    <circle cx="210" cy="22" r="3" fill="#159C8A" />
    {[155, 175, 195, 225, 245, 265].map((x) => (
      <rect key={x} x={x} y="92" width="10" height="58" rx="1.5" fill="#E3EFFB" stroke="#B7D2EE" />
    ))}
    {[80, 100, 120, 300, 320, 340].map((x) => (
      <rect key={x} x={x} y="120" width="12" height="22" rx="1.5" fill="#DCEEFF" />
    ))}
    <rect x="196" y="128" width="28" height="37" rx="2" fill="#1768A5" fillOpacity="0.18" />
    <circle cx="48" cy="145" r="18" fill="#D2ECE5" />
    <circle cx="375" cy="145" r="20" fill="#D2ECE5" />
  </svg>
);

export const ClipboardIllustration: React.FC<{ className?: string }> = ({ className = "w-16 h-16" }) => (
  <svg viewBox="0 0 72 72" fill="none" className={className} aria-hidden="true">
    <rect x="14" y="12" width="40" height="50" rx="6" fill="#FFFFFF" stroke="#B8CEE5" strokeWidth="2" />
    <rect x="25" y="7" width="18" height="9" rx="3" fill="#1768A5" />
    <line x1="22" y1="26" x2="46" y2="26" stroke="#CBDCEE" strokeWidth="2.5" strokeLinecap="round" />
    <line x1="22" y1="36" x2="46" y2="36" stroke="#CBDCEE" strokeWidth="2.5" strokeLinecap="round" />
    <line x1="22" y1="46" x2="36" y2="46" stroke="#CBDCEE" strokeWidth="2.5" strokeLinecap="round" />
    <circle cx="52" cy="52" r="12" fill="#15966B" />
    <path d="M47 52.5l3.2 3.2 6.8-6.8" stroke="#FFFFFF" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export const ScaleIllustration: React.FC<{ className?: string }> = ({ className = "w-16 h-16" }) => (
  <svg viewBox="0 0 72 72" fill="none" className={className} aria-hidden="true">
    <line x1="36" y1="14" x2="36" y2="56" stroke="#1768A5" strokeWidth="2.5" strokeLinecap="round" />
    <line x1="22" y1="56" x2="50" y2="56" stroke="#12345B" strokeWidth="3" strokeLinecap="round" />
    <line x1="16" y1="24" x2="56" y2="24" stroke="#1768A5" strokeWidth="2.5" strokeLinecap="round" />
    <path d="M16 24l-7 16h14l-7-16Z" fill="#DCEEFF" stroke="#1768A5" strokeWidth="1.5" />
    <path d="M56 24l-7 16h14l-7-16Z" fill="#E8F7F3" stroke="#159C8A" strokeWidth="1.5" />
    <circle cx="36" cy="14" r="3" fill="#12345B" />
  </svg>
);
