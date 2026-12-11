/**
 * Senior Sathi - Smartwatch & Wearable Health Data Types
 * Package: Advanced Healthcare Standard
 * Extensible for future Apple Health, Google Health Connect, and WearOS integrations.
 */

export type SmartwatchConnectionStatus = 'connected_demo' | 'disconnected' | 'syncing' | 'error';

export type WearableMeasurementType =
  | 'heart_rate'
  | 'blood_oxygen'
  | 'steps'
  | 'sleep'
  | 'calories'
  | 'active_minutes'
  | 'body_temperature';

export interface SmartwatchDeviceInfo {
  id: string;
  name: string;
  model: string;
  manufacturer: string;
  connectionStatus: SmartwatchConnectionStatus;
  batteryLevel: number; // 0 - 100
  lastSyncTime: string; // ISO date string or formatted label
  firmwareVersion: string;
  isDemoDevice: boolean;
  supportedMetrics: WearableMeasurementType[];
}

export interface TodayHealthMetrics {
  heartRate: {
    current: number;
    resting: number;
    unit: string;
    trend: 'stable' | 'elevated' | 'optimal';
    trendLabel: string;
  };
  bloodOxygen: {
    current: number; // percentage, e.g. 98
    unit: string;
    status: 'optimal' | 'normal' | 'low';
    statusLabel: string;
  };
  steps: {
    current: number;
    goal: number;
    percentage: number;
    distanceKm: number;
  };
  sleep: {
    totalMinutes: number; // e.g. 445 = 7h 25m
    formattedDuration: string; // "7h 25m"
    quality: 'restful' | 'fair' | 'interrupted';
    qualityScore: number; // e.g. 88
  };
  calories: {
    burnedKcal: number;
    goalKcal: number;
  };
  activeMinutes: {
    current: number;
    goal: number;
  };
}

export interface HeartRatePoint {
  time: string;
  bpm: number;
  resting: number;
  category?: 'resting' | 'active' | 'walking' | 'sleep';
}

export interface HeartRateAnalysisData {
  timeframe: 'today' | '7d' | '30d';
  averageBpm: number;
  restingBpm: number;
  highestBpm: number;
  highestTime: string;
  lowestBpm: number;
  lowestTime: string;
  dataPoints: HeartRatePoint[];
}

export interface SleepStageSegment {
  stage: 'deep' | 'light' | 'rem' | 'awake';
  durationMinutes: number;
  percentage: number;
  color: string;
  label: string;
}

export interface DailySleepRecord {
  day: string;
  date: string;
  hours: number;
  deepHours: number;
  quality: number;
}

export interface SleepAnalysisData {
  totalDuration: string;
  totalMinutes: number;
  deepSleepMinutes: number;
  lightSleepMinutes: number;
  remSleepMinutes: number;
  awakeMinutes: number;
  stages: SleepStageSegment[];
  weeklyTrend: DailySleepRecord[];
}

export interface DailyActivityRecord {
  day: string;
  date: string;
  steps: number;
  goal: number;
  activeMinutes: number;
  distanceKm: number;
  calories: number;
}

export interface ActivityAnalysisData {
  dailySteps: number;
  stepGoal: number;
  distanceKm: number;
  activeMinutes: number;
  caloriesBurned: number;
  weeklyTrend: DailyActivityRecord[];
  encouragementMessage: string;
}

export interface WearableReadingRecord {
  id: string;
  type: WearableMeasurementType;
  typeName: string;
  value: string;
  numericValue: number;
  unit: string;
  recordedAt: string;
  timestamp: string;
  sourceDevice: string;
  status: 'optimal' | 'normal' | 'monitoring' | 'goal_met';
  statusLabel: string;
  statusColor: 'green' | 'blue' | 'amber' | 'slate';
}

export interface SmartwatchWellnessSummary {
  device: SmartwatchDeviceInfo;
  todayMetrics: TodayHealthMetrics;
  heartRate: HeartRateAnalysisData;
  sleep: SleepAnalysisData;
  activity: ActivityAnalysisData;
  recentReadings: WearableReadingRecord[];
  auraObservations: string[];
}

