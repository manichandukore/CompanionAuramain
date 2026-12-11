import React from 'react';

interface SmartwatchIllustrationProps {
  connected?: boolean;
  batteryLevel?: number;
  heartRate?: number;
}

export const SmartwatchIllustration: React.FC<SmartwatchIllustrationProps> = ({
  connected = true,
  batteryLevel = 84,
  heartRate = 76,
}) => {
  return (
    <div className="relative w-28 h-36 sm:w-32 sm:h-40 flex items-center justify-center shrink-0 select-none">
      <svg
        viewBox="0 0 120 160"
        className="w-full h-full drop-shadow-md"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        {/* Watch Strap (Top & Bottom) */}
        <path
          d="M38 12 C38 4 82 4 82 12 L82 32 L38 32 Z"
          fill="#334155"
        />
        <path
          d="M38 128 L82 128 L82 148 C82 156 38 156 38 148 Z"
          fill="#334155"
        />

        {/* Strap Texture Lines */}
        <line x1="48" y1="18" x2="72" y2="18" stroke="#475569" strokeWidth="2" strokeLinecap="round" />
        <line x1="48" y1="142" x2="72" y2="142" stroke="#475569" strokeWidth="2" strokeLinecap="round" />

        {/* Watch Case (Aluminum Rounded Rect) */}
        <rect
          x="20"
          y="28"
          width="80"
          height="104"
          rx="22"
          fill="#E2E8F0"
          stroke="#94A3B8"
          strokeWidth="2.5"
        />

        {/* Digital Crown (Button on the right) */}
        <rect x="99" y="48" width="5" height="18" rx="2.5" fill="#64748B" />
        {/* Side Button */}
        <rect x="99" y="74" width="4" height="24" rx="2" fill="#94A3B8" />

        {/* Inner Screen Bezel */}
        <rect
          x="25"
          y="33"
          width="70"
          height="94"
          rx="17"
          fill="#0F172A"
        />

        {/* Screen Display Content */}
        {connected ? (
          <>
            {/* Top Bar: Time and Battery */}
            <text x="34" y="48" fill="#94A3B8" fontSize="8" fontFamily="system-ui" fontWeight="600">
              10:45
            </text>
            <rect x="76" y="42" width="12" height="6" rx="1.5" stroke="#94A3B8" strokeWidth="1" fill="none" />
            <rect x="78" y="44" width="7" height="2" rx="0.5" fill="#3B8664" />

            {/* Heart Rate Metric Display */}
            <g transform="translate(32, 60)">
              {/* Pulse Icon */}
              <path
                d="M4 12 L8 12 L11 5 L15 19 L19 9 L22 14 L26 14"
                stroke="#EF4444"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                fill="none"
              />
              <text x="32" y="15" fill="#FFFFFF" fontSize="16" fontFamily="system-ui" fontWeight="bold">
                {heartRate}
              </text>
              <text x="32" y="24" fill="#94A3B8" fontSize="7" fontFamily="system-ui">
                BPM
              </text>
            </g>

            {/* Steps Progress Mini-Arc */}
            <g transform="translate(34, 98)">
              <rect x="0" y="0" width="52" height="4" rx="2" fill="#334155" />
              <rect x="0" y="0" width="40" height="4" rx="2" fill="#285F9C" />
              <text x="0" y="14" fill="#38BDF8" fontSize="7.5" fontFamily="system-ui" fontWeight="600">
                6,245 steps
              </text>
            </g>
          </>
        ) : (
          <>
            {/* Disconnected screen state */}
            <circle cx="60" cy="74" r="14" fill="#334155" />
            <path
              d="M53 74 L67 74"
              stroke="#94A3B8"
              strokeWidth="2.5"
              strokeLinecap="round"
            />
            <text x="60" y="104" fill="#94A3B8" fontSize="8" textAnchor="middle" fontFamily="system-ui">
              Not Paired
            </text>
          </>
        )}
      </svg>

      {/* Online indicator dot */}
      <span
        className={`absolute bottom-2 right-2 w-3.5 h-3.5 rounded-full border-2 border-white shadow-xs ${
          connected ? 'bg-[#3B8664]' : 'bg-slate-400'
        }`}
        title={connected ? 'Demo Device Connected' : 'Disconnected'}
      />
    </div>
  );
};

