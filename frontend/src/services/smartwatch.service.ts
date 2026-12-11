/**
 * Senior Sathi - Smartwatch & Wearables Service
 * Clean service abstraction separating real clinical endpoints from wearable simulation data.
 * Ready for future backend integration with Apple HealthKit, Google Health Connect, and WearOS.
 */

import {
  SmartwatchDeviceInfo,
  SmartwatchWellnessSummary,
  HeartRateAnalysisData,
  SleepAnalysisData,
  ActivityAnalysisData,
  WearableReadingRecord,
} from '../types/smartwatch';
import {
  DEMO_SMARTWATCH_DEVICE,
  DEMO_SMARTWATCH_SUMMARY,
  DEMO_HEART_RATE_TODAY,
  DEMO_HEART_RATE_7D,
  DEMO_HEART_RATE_30D,
  DEMO_SLEEP_DATA,
  DEMO_ACTIVITY_DATA,
  DEMO_READINGS_TABLE,
} from '../mocks/smartwatchData';
import { mockDelay } from './api';

// In-memory or local demo connection state so the user can test Connected vs Disconnected
let currentConnectionStatus: SmartwatchDeviceInfo['connectionStatus'] = 'connected_demo';

export const smartwatchService = {
  /**
   * Fetches current wearable device metadata and connection status.
   */
  async getDeviceInfo(): Promise<SmartwatchDeviceInfo> {
    return mockDelay({
      ...DEMO_SMARTWATCH_DEVICE,
      connectionStatus: currentConnectionStatus,
    }, 150);
  },

  /**
   * Fetches full summary for Today's Wearable Dashboard.
   */
  async getWellnessSummary(): Promise<SmartwatchWellnessSummary> {
    return mockDelay({
      ...DEMO_SMARTWATCH_SUMMARY,
      device: {
        ...DEMO_SMARTWATCH_DEVICE,
        connectionStatus: currentConnectionStatus,
      },
    }, 250);
  },

  /**
   * Fetches heart rate series for specified timeframe.
   */
  async getHeartRateData(timeframe: 'today' | '7d' | '30d'): Promise<HeartRateAnalysisData> {
    if (timeframe === '7d') return mockDelay(DEMO_HEART_RATE_7D, 150);
    if (timeframe === '30d') return mockDelay(DEMO_HEART_RATE_30D, 150);
    return mockDelay(DEMO_HEART_RATE_TODAY, 150);
  },

  /**
   * Fetches sleep stage analysis & weekly trend.
   */
  async getSleepData(): Promise<SleepAnalysisData> {
    return mockDelay(DEMO_SLEEP_DATA, 150);
  },

  /**
   * Fetches activity metrics & weekly steps trend.
   */
  async getActivityData(): Promise<ActivityAnalysisData> {
    return mockDelay(DEMO_ACTIVITY_DATA, 150);
  },

  /**
   * Fetches recent recorded wearable readings with optional filtering.
   */
  async getRecentReadings(
    filterType?: string,
    filterDate?: string
  ): Promise<WearableReadingRecord[]> {
    let readings = [...DEMO_READINGS_TABLE];

    if (filterType && filterType !== 'all') {
      readings = readings.filter((r) => r.type === filterType);
    }

    if (filterDate && filterDate !== 'all') {
      if (filterDate === 'today') {
        readings = readings.filter((r) => r.recordedAt.startsWith('Today'));
      } else if (filterDate === 'yesterday') {
        readings = readings.filter((r) => r.recordedAt.startsWith('Yesterday'));
      }
    }

    return mockDelay(readings, 150);
  },

  /**
   * Sync Now action:
   * Explicitly signals whether live hardware sync is configured.
   * Does NOT fabricate fake sync success.
   */
  async syncDevice(): Promise<{
    success: boolean;
    isConfigured: boolean;
    title: string;
    message: string;
    syncedAt?: string;
  }> {
    await mockDelay(null, 500);

    // Live wearable hardware synchronization is planned for future platform releases.
    return {
      success: false,
      isConfigured: false,
      title: 'Wearable Sync Not Configured',
      message:
        'Live hardware synchronization with Apple Health / Google Health Connect is scheduled for a future update. Displaying simulated sample data.',
      syncedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
  },

  /**
   * Toggles demonstration connection status so developers and reviewers can
   * inspect both connected and disconnected/empty states.
   */
  async toggleConnectionStatus(connect: boolean): Promise<SmartwatchDeviceInfo> {
    currentConnectionStatus = connect ? 'connected_demo' : 'disconnected';
    return mockDelay({
      ...DEMO_SMARTWATCH_DEVICE,
      connectionStatus: currentConnectionStatus,
    }, 200);
  },
};

