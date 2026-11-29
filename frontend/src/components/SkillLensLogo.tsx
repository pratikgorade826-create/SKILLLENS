import React from "react";

interface SkillLensLogoProps {
  size?: number;
  showText?: boolean;
  compact?: boolean;
}

export function SkillLensLogo({ size = 36, showText = true, compact = false }: SkillLensLogoProps) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect width="40" height="40" rx="10" fill="#172338" stroke="#3B82F6" strokeOpacity="0.45" strokeWidth="1.5" />
        {/* Outer Eye Contour */}
        <path
          d="M7 20C10.5 13.5 15 10.5 20 10.5C25 10.5 29.5 13.5 33 20C29.5 26.5 25 29.5 20 29.5C15 29.5 10.5 26.5 7 20Z"
          stroke="#3B82F6"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Target / Scanning Ring */}
        <circle cx="20" cy="20" r="6" stroke="#22D3EE" strokeWidth="1.75" strokeDasharray="3 2" />
        {/* Precision Lens Core */}
        <circle cx="20" cy="20" r="2.6" fill="#22D3EE" />
        {/* Scanning Crosshair Ticks */}
        <path d="M20 7V10.5M20 29.5V33M5.5 20H8.5M31.5 20H34.5" stroke="#3B82F6" strokeWidth="1.5" strokeLinecap="round" />
      </svg>

      {showText && (
        <div className="leading-none">
          <div className="font-bold text-white tracking-tight text-base">
            Skill<span className="text-[#22D3EE]">Lens</span>
          </div>
          {!compact && (
            <div className="text-[10px] text-slate-400 tracking-wide mt-0.5">
              Career Intelligence
            </div>
          )}
        </div>
      )}
    </div>
  );
}
