import React, { useState } from 'react';
import { Symptom } from '../../types';

interface BodyMapSvgProps {
  view: 'anterior' | 'posterior';
  selectedRegionId: string | null;
  onSelectRegion: (regionId: string, regionName: string, side?: 'left' | 'right' | 'midline') => void;
  symptoms: Symptom[];
}

interface AnatomicalRegionDef {
  id: string;
  name: string;
  side?: 'left' | 'right' | 'midline';
  view: 'anterior' | 'posterior' | 'both';
  path: string;
  pinCoord?: { x: number; y: number };
}

export const ANATOMICAL_REGIONS: AnatomicalRegionDef[] = [
  // Anterior (Front)
  {
    id: 'head',
    name: 'Head & Cranium',
    side: 'midline',
    view: 'both',
    path: 'M170,16 C186,16 197,28 197,46 C197,63 186,75 170,75 C154,75 143,63 143,46 C143,28 154,16 170,16 Z',
    pinCoord: { x: 170, y: 46 },
  },
  {
    id: 'neck',
    name: 'Cervical Neck',
    side: 'midline',
    view: 'both',
    path: 'M161,75 L179,75 L184,93 L156,93 Z',
    pinCoord: { x: 170, y: 84 },
  },
  {
    id: 'shoulder-r',
    name: 'Right Shoulder',
    side: 'right',
    view: 'both',
    path: 'M156,93 L126,99 C119,101 113,107 109,117 L122,126 L143,104 Z',
    pinCoord: { x: 122, y: 114 },
  },
  {
    id: 'shoulder-l',
    name: 'Left Shoulder',
    side: 'left',
    view: 'both',
    path: 'M184,93 L214,99 C221,101 227,107 231,117 L218,126 L197,104 Z',
    pinCoord: { x: 222, y: 114 },
  },
  {
    id: 'chest',
    name: 'Chest / Thoracic Anterior',
    side: 'midline',
    view: 'anterior',
    path: 'M143,104 L197,104 L204,146 L136,146 Z',
    pinCoord: { x: 170, y: 125 },
  },
  {
    id: 'abdomen',
    name: 'Abdomen',
    side: 'midline',
    view: 'anterior',
    path: 'M136,146 L204,146 L201,195 L139,195 Z',
    pinCoord: { x: 170, y: 170 },
  },
  {
    id: 'pelvis',
    name: 'Pelvis & Hips Anterior',
    side: 'midline',
    view: 'anterior',
    path: 'M139,195 L201,195 L211,232 L170,237 L129,232 Z',
    pinCoord: { x: 170, y: 215 },
  },
  {
    id: 'arm-upper-r',
    name: 'Right Upper Arm',
    side: 'right',
    view: 'both',
    path: 'M109,117 L97,163 L110,166 L122,126 Z',
  },
  {
    id: 'elbow-r',
    name: 'Right Elbow',
    side: 'right',
    view: 'both',
    path: 'M97,163 L91,185 L106,187 L110,166 Z',
  },
  {
    id: 'forearm-r',
    name: 'Right Forearm',
    side: 'right',
    view: 'both',
    path: 'M91,185 L79,238 L93,240 L106,187 Z',
  },
  {
    id: 'hand-r',
    name: 'Right Wrist & Hand',
    side: 'right',
    view: 'both',
    path: 'M79,238 C75,255 72,272 74,277 C77,280 84,277 88,266 L93,240 Z',
  },
  {
    id: 'arm-upper-l',
    name: 'Left Upper Arm',
    side: 'left',
    view: 'both',
    path: 'M231,117 L243,163 L230,166 L218,126 Z',
  },
  {
    id: 'elbow-l',
    name: 'Left Elbow',
    side: 'left',
    view: 'both',
    path: 'M243,163 L249,185 L234,187 L230,166 Z',
  },
  {
    id: 'forearm-l',
    name: 'Left Forearm',
    side: 'left',
    view: 'both',
    path: 'M249,185 L261,238 L247,240 L234,187 Z',
  },
  {
    id: 'hand-l',
    name: 'Left Wrist & Hand',
    side: 'left',
    view: 'both',
    path: 'M261,238 C265,255 268,272 266,277 C263,280 256,277 252,266 L247,240 Z',
  },
  {
    id: 'thigh-r',
    name: 'Right Thigh',
    side: 'right',
    view: 'both',
    path: 'M129,232 L170,237 L163,334 L124,334 Z',
  },
  {
    id: 'thigh-l',
    name: 'Left Thigh',
    side: 'left',
    view: 'both',
    path: 'M170,237 L211,232 L216,334 L177,334 Z',
  },
  {
    id: 'knee-r',
    name: 'Right Knee',
    side: 'right',
    view: 'both',
    path: 'M124,334 L163,334 C163,354 161,372 161,372 L125,372 C125,372 124,354 124,334 Z',
    pinCoord: { x: 143, y: 353 },
  },
  {
    id: 'knee-l',
    name: 'Left Knee',
    side: 'left',
    view: 'both',
    path: 'M177,334 L216,334 C216,354 215,372 215,372 L179,372 C179,372 177,354 177,334 Z',
    pinCoord: { x: 196, y: 353 },
  },
  {
    id: 'shin-r',
    name: 'Right Shin / Lower Leg',
    side: 'right',
    view: 'both',
    path: 'M125,372 L161,372 L156,464 L131,464 Z',
  },
  {
    id: 'shin-l',
    name: 'Left Shin / Lower Leg',
    side: 'left',
    view: 'both',
    path: 'M179,372 L215,372 L209,464 L184,464 Z',
  },
  {
    id: 'foot-r',
    name: 'Right Ankle & Foot',
    side: 'right',
    view: 'both',
    path: 'M131,464 L156,464 L157,486 C157,495 142,497 122,497 C116,497 116,488 123,485 L131,464 Z',
  },
  {
    id: 'foot-l',
    name: 'Left Ankle & Foot',
    side: 'left',
    view: 'both',
    path: 'M184,464 L209,464 L217,485 C224,488 224,497 218,497 C198,497 183,495 183,486 L184,464 Z',
  },

  // Posterior (Back) specifics
  {
    id: 'thoracic',
    name: 'Upper Back / Thoracic Spine',
    side: 'midline',
    view: 'posterior',
    path: 'M143,104 L197,104 L204,152 L136,152 Z',
    pinCoord: { x: 170, y: 128 },
  },
  {
    id: 'lumbar',
    name: 'Lower Back / Lumbar Spine',
    side: 'midline',
    view: 'posterior',
    path: 'M136,152 L204,152 L202,198 L138,198 Z',
    pinCoord: { x: 170, y: 175 },
  },
  {
    id: 'glutes',
    name: 'Gluteal Region / Sacrum',
    side: 'midline',
    view: 'posterior',
    path: 'M138,198 L202,198 L212,238 L170,242 L128,238 Z',
    pinCoord: { x: 170, y: 220 },
  },
];

export const BodyMapSvg: React.FC<BodyMapSvgProps> = ({
  view,
  selectedRegionId,
  onSelectRegion,
  symptoms,
}) => {
  const [hoveredRegion, setHoveredRegion] = useState<{ id: string; name: string } | null>(null);

  // Map symptom statuses to regions
  const getRegionStatus = (regionId: string) => {
    const active = symptoms.filter((s) => s.regionId === regionId);
    if (active.some((s) => s.status === 'attention')) return 'attention';
    if (active.some((s) => s.status === 'monitoring')) return 'monitoring';
    if (active.some((s) => s.status === 'resolved')) return 'resolved';
    return null;
  };

  const activeRegions = ANATOMICAL_REGIONS.filter(
    (r) => r.view === 'both' || r.view === view
  );

  return (
    <div className="relative w-full h-[560px] sm:h-[620px] flex items-center justify-center select-none">
      {/* Floating Tooltip */}
      {hoveredRegion && (
        <div className="absolute top-4 bg-[#1E293B] text-white text-[18px] font-bold px-4 py-2 rounded-xl shadow-lg pointer-events-none z-30">
          {hoveredRegion.name}
        </div>
      )}

      {/* Anatomical Silhouette SVG */}
      <svg
        viewBox="0 0 340 550"
        className="w-full h-full max-w-[390px] drop-shadow-xs"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        role="region"
        aria-label={`Interactive Anatomical Model - ${view === 'anterior' ? 'Front' : 'Back'} View`}
      >
        <defs>
          <filter id="glow-orange" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#F59E0B" floodOpacity="0.4" />
          </filter>
          <filter id="glow-red" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#EF4444" floodOpacity="0.4" />
          </filter>
          <filter id="glow-green" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#10B981" floodOpacity="0.4" />
          </filter>
        </defs>

        {/* Anatomical Regions */}
        {activeRegions.map((region) => {
          const isSelected = selectedRegionId === region.id;
          const status = getRegionStatus(region.id);

          let fillColor = '#F1F5F9';
          let strokeColor = '#94A3B8';
          let strokeWidth = 1.3;

          if (status === 'attention') {
            fillColor = '#FEE2E2';
            strokeColor = '#EF4444';
            strokeWidth = 1.8;
          } else if (status === 'monitoring') {
            fillColor = '#FEF3C7';
            strokeColor = '#D97706';
            strokeWidth = 2.0;
          } else if (status === 'resolved') {
            fillColor = '#D1FAE5';
            strokeColor = '#10B981';
            strokeWidth = 1.5;
          }

          if (isSelected) {
            strokeColor = '#006269';
            strokeWidth = 3;
            if (!status) fillColor = '#E0F2FE';
          }

          return (
            <path
              key={region.id}
              d={region.path}
              id={`region-${region.id}`}
              fill={fillColor}
              stroke={strokeColor}
              strokeWidth={strokeWidth}
              className="cursor-pointer transition-colors duration-150 focus:outline-none hover:opacity-85"
              tabIndex={0}
              role="button"
              aria-label={`${region.name}${status ? ` - Status: ${status}` : ''}`}
              aria-pressed={isSelected}
              onMouseEnter={() => setHoveredRegion({ id: region.id, name: region.name })}
              onMouseLeave={() => setHoveredRegion(null)}
              onClick={() => onSelectRegion(region.id, region.name, region.side)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  onSelectRegion(region.id, region.name, region.side);
                }
              }}
            />
          );
        })}

        {/* Dynamic Pins for Regions with Symptoms */}
        {activeRegions.map((region) => {
          if (!region.pinCoord) return null;
          const status = getRegionStatus(region.id);
          if (!status) return null;

          const activeSymptom = symptoms.find((s) => s.regionId === region.id && s.status === status);
          const score = activeSymptom?.painScore ?? 5;

          return (
            <g
              key={`pin-${region.id}`}
              transform={`translate(${region.pinCoord.x}, ${region.pinCoord.y})`}
              className="cursor-pointer"
              onClick={() => onSelectRegion(region.id, region.name, region.side)}
            >
              {status === 'monitoring' && (
                <>
                  <circle cx="0" cy="0" r="15" fill="#F59E0B" fillOpacity="0.22" />
                  <circle cx="0" cy="0" r="11" fill="#D97706" stroke="#FFFFFF" strokeWidth="2" filter="url(#glow-orange)" />
                  <text x="0" y="4" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="700">
                    {score}
                  </text>
                </>
              )}

              {status === 'attention' && (
                <>
                  <circle cx="0" cy="0" r="15" fill="#EF4444" fillOpacity="0.22" />
                  <circle cx="0" cy="0" r="11" fill="#DC2626" stroke="#FFFFFF" strokeWidth="2" filter="url(#glow-red)" />
                  <text x="0" y="4" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="700">
                    !
                  </text>
                </>
              )}

              {status === 'resolved' && (
                <>
                  <circle cx="0" cy="0" r="10" fill="#10B981" stroke="#FFFFFF" strokeWidth="1.5" filter="url(#glow-green)" />
                  <path d="M-3,-0.5 L-1,1.5 L3.5,-2.5" fill="none" stroke="#FFFFFF" strokeWidth="1.8" strokeLinecap="round" />
                </>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
};

