/**
 * Senior Sathi - Smartwatch Demonstration Data
 * Clearly separated sample data for wearable monitoring preview.
 * This data is strictly simulated and never inserted into user clinical medical records.
 */

import {
  SmartwatchDeviceInfo,
  TodayHealthMetrics,
  HeartRateAnalysisData,
  SleepAnalysisData,
  ActivityAnalysisData,
  WearableReadingRecord,
  SmartwatchWellnessSummary,
} from '../types/smartwatch';

export const DEMO_SMARTWATCH_DEVICE: SmartwatchDeviceInfo = {
  id: 'device_apple_watch_s10_demo',
  name: 'Apple Watch Series 10 (demonstration device)',
  model: 'Series 10 (46mm, Aluminum)',
  manufacturer: 'Apple Inc.',
  connectionStatus: 'connected_demo',
  batteryLevel: 84,
  lastSyncTime: 'Today, 10:45 AM',
  firmwareVersion: 'watchOS 11.2 (Simulated)',
  isDemoDevice: true,
  supportedMetrics: [
    'heart_rate',
    'blood_oxygen',
    'steps',
    'sleep',
    'calories',
    'active_minutes',
    'body_temperature',
  ],
};

export const DEMO_TODAY_METRICS: TodayHealthMetrics = {
  heartRate: {
    current: 76,
    resting: 68,
    unit: 'BPM',
    trend: 'stable',
    trendLabel: 'Normal resting baseline',
  },
  bloodOxygen: {
    current: 98,
    unit: '%',
    status: 'optimal',
    statusLabel: 'Optimal (95–100%)',
  },
  steps: {
    current: 6245,
    goal: 8000,
    percentage: 78,
    distanceKm: 4.3,
  },
  sleep: {
    totalMinutes: 445,
    formattedDuration: '7h 25m',
    quality: 'restful',
    qualityScore: 88,
  },
  calories: {
    burnedKcal: 320,
    goalKcal: 450,
  },
  activeMinutes: {
    current: 45,
    goal: 60,
  },
};

export const DEMO_HEART_RATE_TODAY: HeartRateAnalysisData = {
  timeframe: 'today',
  averageBpm: 74,
  restingBpm: 68,
  highestBpm: 92,
  highestTime: '08:45 AM (Morning Walk)',
  lowestBpm: 58,
  lowestTime: '04:15 AM (Deep Sleep)',
  dataPoints: [
    { time: '12 AM', bpm: 60, resting: 60, category: 'sleep' },
    { time: '2 AM', bpm: 59, resting: 59, category: 'sleep' },
    { time: '4 AM', bpm: 58, resting: 58, category: 'sleep' },
    { time: '6 AM', bpm: 64, resting: 64, category: 'resting' },
    { time: '8 AM', bpm: 88, resting: 68, category: 'active' },
    { time: '9 AM', bpm: 92, resting: 68, category: 'walking' },
    { time: '10 AM', bpm: 76, resting: 68, category: 'resting' },
    { time: '11 AM', bpm: 74, resting: 68, category: 'resting' },
    { time: '12 PM', bpm: 75, resting: 68, category: 'resting' },
    { time: '1 PM', bpm: 78, resting: 68, category: 'resting' },
    { time: '2 PM', bpm: 72, resting: 68, category: 'resting' },
    { time: '3 PM', bpm: 76, resting: 68, category: 'resting' },
    { time: '4 PM', bpm: 80, resting: 68, category: 'active' },
    { time: '5 PM', bpm: 77, resting: 68, category: 'resting' },
    { time: '6 PM', bpm: 73, resting: 68, category: 'resting' },
  ],
};

export const DEMO_HEART_RATE_7D: HeartRateAnalysisData = {
  timeframe: '7d',
  averageBpm: 73,
  restingBpm: 67,
  highestBpm: 96,
  highestTime: 'Thursday, 09:10 AM',
  lowestBpm: 56,
  lowestTime: 'Tuesday, 03:50 AM',
  dataPoints: [
    { time: 'Mon', bpm: 72, resting: 67, category: 'resting' },
    { time: 'Tue', bpm: 75, resting: 68, category: 'resting' },
    { time: 'Wed', bpm: 71, resting: 66, category: 'resting' },
    { time: 'Thu', bpm: 78, resting: 69, category: 'resting' },
    { time: 'Fri', bpm: 74, resting: 68, category: 'resting' },
    { time: 'Sat', bpm: 70, resting: 66, category: 'resting' },
    { time: 'Sun', bpm: 73, resting: 67, category: 'resting' },
  ],
};

export const DEMO_HEART_RATE_30D: HeartRateAnalysisData = {
  timeframe: '30d',
  averageBpm: 73,
  restingBpm: 67,
  highestBpm: 99,
  highestTime: 'Week 2, Wednesday',
  lowestBpm: 55,
  lowestTime: 'Week 1, Friday',
  dataPoints: [
    { time: 'Wk 1', bpm: 74, resting: 68, category: 'resting' },
    { time: 'Wk 2', bpm: 72, resting: 67, category: 'resting' },
    { time: 'Wk 3', bpm: 73, resting: 67, category: 'resting' },
    { time: 'Wk 4', bpm: 74, resting: 68, category: 'resting' },
  ],
};

export const DEMO_SLEEP_DATA: SleepAnalysisData = {
  totalDuration: '7h 25m',
  totalMinutes: 445,
  deepSleepMinutes: 105, // 1h 45m
  lightSleepMinutes: 250, // 4h 10m
  remSleepMinutes: 75, // 1h 15m
  awakeMinutes: 15, // 15m
  stages: [
    { stage: 'deep', durationMinutes: 105, percentage: 24, color: '#1E40AF', label: 'Deep Sleep (1h 45m)' },
    { stage: 'light', durationMinutes: 250, percentage: 56, color: '#3B82F6', label: 'Light Sleep (4h 10m)' },
    { stage: 'rem', durationMinutes: 75, percentage: 17, color: '#8B5CF6', label: 'REM Sleep (1h 15m)' },
    { stage: 'awake', durationMinutes: 15, percentage: 3, color: '#F59E0B', label: 'Awake (15m)' },
  ],
  weeklyTrend: [
    { day: 'Mon', date: 'Nov 04', hours: 7.2, deepHours: 1.8, quality: 86 },
    { day: 'Tue', date: 'Nov 05', hours: 6.8, deepHours: 1.5, quality: 80 },
    { day: 'Wed', date: 'Nov 06', hours: 7.5, deepHours: 2.0, quality: 90 },
    { day: 'Thu', date: 'Nov 07', hours: 6.5, deepHours: 1.3, quality: 78 },
    { day: 'Fri', date: 'Nov 08', hours: 7.8, deepHours: 2.1, quality: 92 },
    { day: 'Sat', date: 'Nov 09', hours: 8.0, deepHours: 2.2, quality: 94 },
    { day: 'Sun', date: 'Nov 10', hours: 7.4, deepHours: 1.75, quality: 88 },
  ],
};

export const DEMO_ACTIVITY_DATA: ActivityAnalysisData = {
  dailySteps: 6245,
  stepGoal: 8000,
  distanceKm: 4.3,
  activeMinutes: 45,
  caloriesBurned: 320,
  encouragementMessage: "You're making good progress towards your daily movement goal.",
  weeklyTrend: [
    { day: 'Mon', date: 'Nov 04', steps: 6100, goal: 8000, activeMinutes: 40, distanceKm: 4.1, calories: 310 },
    { day: 'Tue', date: 'Nov 05', steps: 7200, goal: 8000, activeMinutes: 52, distanceKm: 4.8, calories: 360 },
    { day: 'Wed', date: 'Nov 06', steps: 5800, goal: 8000, activeMinutes: 38, distanceKm: 3.9, calories: 290 },
    { day: 'Thu', date: 'Nov 07', steps: 8350, goal: 8000, activeMinutes: 65, distanceKm: 5.6, calories: 410 },
    { day: 'Fri', date: 'Nov 08', steps: 6800, goal: 8000, activeMinutes: 48, distanceKm: 4.5, calories: 340 },
    { day: 'Sat', date: 'Nov 09', steps: 7500, goal: 8000, activeMinutes: 55, distanceKm: 5.0, calories: 375 },
    { day: 'Sun', date: 'Nov 10', steps: 6245, goal: 8000, activeMinutes: 45, distanceKm: 4.3, calories: 320 },
  ],
};

export const DEMO_READINGS_TABLE: WearableReadingRecord[] = [
  {
    id: 'rd_001',
    type: 'heart_rate',
    typeName: 'Heart Rate',
    value: '76 BPM',
    numericValue: 76,
    unit: 'BPM',
    recordedAt: 'Today, 10:45 AM',
    timestamp: '2026-11-10T10:45:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'optimal',
    statusLabel: 'Normal Resting',
    statusColor: 'green',
  },
  {
    id: 'rd_002',
    type: 'blood_oxygen',
    typeName: 'Blood Oxygen',
    value: '98%',
    numericValue: 98,
    unit: '%',
    recordedAt: 'Today, 10:30 AM',
    timestamp: '2026-11-10T10:30:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'optimal',
    statusLabel: 'Optimal SpO₂',
    statusColor: 'green',
  },
  {
    id: 'rd_003',
    type: 'steps',
    typeName: 'Step Count',
    value: '6,245 steps',
    numericValue: 6245,
    unit: 'steps',
    recordedAt: 'Today, 10:45 AM',
    timestamp: '2026-11-10T10:45:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'normal',
    statusLabel: '78% of Goal',
    statusColor: 'blue',
  },
  {
    id: 'rd_004',
    type: 'sleep',
    typeName: 'Sleep Duration',
    value: '7h 25m',
    numericValue: 445,
    unit: 'mins',
    recordedAt: 'Today, 06:30 AM',
    timestamp: '2026-11-10T06:30:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'optimal',
    statusLabel: 'Restful Sleep',
    statusColor: 'green',
  },
  {
    id: 'rd_005',
    type: 'body_temperature',
    typeName: 'Wrist Temperature',
    value: '36.6 °C',
    numericValue: 36.6,
    unit: '°C',
    recordedAt: 'Today, 06:15 AM',
    timestamp: '2026-11-10T06:15:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'optimal',
    statusLabel: 'Baseline Stable',
    statusColor: 'green',
  },
  {
    id: 'rd_006',
    type: 'heart_rate',
    typeName: 'Heart Rate',
    value: '92 BPM',
    numericValue: 92,
    unit: 'BPM',
    recordedAt: 'Today, 08:45 AM',
    timestamp: '2026-11-10T08:45:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'normal',
    statusLabel: 'Active Exertion',
    statusColor: 'blue',
  },
  {
    id: 'rd_007',
    type: 'calories',
    typeName: 'Active Calories',
    value: '320 kcal',
    numericValue: 320,
    unit: 'kcal',
    recordedAt: 'Today, 10:45 AM',
    timestamp: '2026-11-10T10:45:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'normal',
    statusLabel: 'On Track',
    statusColor: 'blue',
  },
  {
    id: 'rd_008',
    type: 'blood_oxygen',
    typeName: 'Blood Oxygen',
    value: '97%',
    numericValue: 97,
    unit: '%',
    recordedAt: 'Yesterday, 10:00 PM',
    timestamp: '2026-11-09T22:00:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'optimal',
    statusLabel: 'Optimal SpO₂',
    statusColor: 'green',
  },
  {
    id: 'rd_009',
    type: 'sleep',
    typeName: 'Sleep Duration',
    value: '8h 00m',
    numericValue: 480,
    unit: 'mins',
    recordedAt: 'Yesterday, 06:45 AM',
    timestamp: '2026-11-09T06:45:00Z',
    sourceDevice: 'Apple Watch Series 10',
    status: 'optimal',
    statusLabel: 'Full Recovery',
    statusColor: 'green',
  },
];

export const DEMO_AURA_OBSERVATIONS = [
  'Your activity level has been consistent this week.',
  'Your sleep duration was slightly lower yesterday.',
  'Your resting heart-rate trend is available for review.',
];

export const DEMO_SMARTWATCH_SUMMARY: SmartwatchWellnessSummary = {
  device: DEMO_SMARTWATCH_DEVICE,
  todayMetrics: DEMO_TODAY_METRICS,
  heartRate: DEMO_HEART_RATE_TODAY,
  sleep: DEMO_SLEEP_DATA,
  activity: DEMO_ACTIVITY_DATA,
  recentReadings: DEMO_READINGS_TABLE,
  auraObservations: DEMO_AURA_OBSERVATIONS,
};

