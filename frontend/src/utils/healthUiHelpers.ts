export interface PainSeverityMeta {
  level: 'Mild' | 'Moderate' | 'Severe';
  description: string;
  badgeClass: string;
  barClass: string;
}

/** Map 0-10 pain score to high-contrast, descriptive elderly-friendly severity metadata. */
export function getPainSeverityMeta(score: number): PainSeverityMeta {
  if (score >= 7) {
    return {
      level: 'Severe',
      description: 'Strong discomfort — consider calling your doctor or caregiver',
      badgeClass: 'bg-[#FCE8E8] text-[#991B1B] border-[#F5B8B8]',
      barClass: 'bg-[#C53030]',
    };
  }
  if (score >= 4) {
    return {
      level: 'Moderate',
      description: 'Noticeable discomfort — keep track and take rest',
      badgeClass: 'bg-[#FFF2D9] text-[#92400E] border-[#F3D08A]',
      barClass: 'bg-[#B87A28]',
    };
  }
  return {
    level: 'Mild',
    description: score === 0 ? 'No pain reported' : 'Light discomfort — manageable',
    badgeClass: 'bg-[#E8F5EE] text-[#0F5132] border-[#A7DFC2]',
    barClass: 'bg-[#126545]',
  };
}

/** Convert "13:00" or "08:30 AM" into a clear 12-hour clock label like "1:00 PM". */
export function formatTime12h(timeValue?: string): string {
  if (!timeValue) return 'Scheduled';
  const trimmed = timeValue.trim();
  if (/am|pm/i.test(trimmed)) return trimmed;

  const match = trimmed.match(/^(\d{1,2}):(\d{2})/);
  if (!match) return trimmed;

  const hours24 = Number(match[1]);
  const minutes = match[2];
  if (Number.isNaN(hours24)) return trimmed;

  const period = hours24 >= 12 ? 'PM' : 'AM';
  const hours12 = hours24 % 12 || 12;
  return `${hours12}:${minutes} ${period}`;
}

/** Convert "with_meal" / "before_meal" codes into clear plain English. */
export function formatFoodInstruction(instruction?: string): string {
  switch (instruction) {
    case 'before_meal':
      return 'Before food';
    case 'with_meal':
      return 'With food';
    case 'after_meal':
      return 'After food';
    case 'empty_stomach':
      return 'On empty stomach';
    default:
      return (instruction || 'As directed').replace(/_/g, ' ');
  }
}

/** Format an ISO date/datetime safely into an easy-to-read date string. */
export function formatReadableDate(isoValue?: string, includeWeekday = false): string {
  if (!isoValue) return 'Recently';
  const parsed = new Date(isoValue);
  if (Number.isNaN(parsed.getTime())) return isoValue;
  return parsed.toLocaleDateString('en-US', {
    ...(includeWeekday ? { weekday: 'long' } : {}),
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

/** Format an ISO datetime string safely into a clear 12-hour time string. */
export function formatReadableTime(isoValue?: string): string {
  if (!isoValue) return '';
  const parsed = new Date(isoValue);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
  });
}

