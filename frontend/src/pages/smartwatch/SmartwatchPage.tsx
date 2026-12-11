import React, { useEffect, useState } from 'react';
import { useAppStore } from '../../store';
import { smartwatchService } from '../../services/smartwatch.service';
import {
  SmartwatchDeviceInfo,
  TodayHealthMetrics,
  HeartRateAnalysisData,
  SleepAnalysisData,
  ActivityAnalysisData,
  WearableReadingRecord,
} from '../../types/smartwatch';

import { DeviceConnectionCard } from './components/DeviceConnectionCard';
import { TodayOverviewGrid } from './components/TodayOverviewGrid';
import { HeartRateAnalysisSection } from './components/HeartRateAnalysisSection';
import { SleepAnalysisSection } from './components/SleepAnalysisSection';
import { ActivityMonitoringSection } from './components/ActivityMonitoringSection';
import { RecentReadingsTable } from './components/RecentReadingsTable';
import { AuraInsightsSection } from './components/AuraInsightsSection';
import { ManageDeviceModal } from './components/ManageDeviceModal';

import {
  Watch,
  Activity,
  Sparkles,
  AlertCircle,
  Power,
  RotateCw,
} from 'lucide-react';

export const SmartwatchPage: React.FC = () => {
  const { addToast } = useAppStore();

  const [device, setDevice] = useState<SmartwatchDeviceInfo | null>(null);
  const [todayMetrics, setTodayMetrics] = useState<TodayHealthMetrics | null>(null);
  const [heartRateData, setHeartRateData] = useState<HeartRateAnalysisData | null>(null);
  const [sleepData, setSleepData] = useState<SleepAnalysisData | null>(null);
  const [activityData, setActivityData] = useState<ActivityAnalysisData | null>(null);
  const [readings, setReadings] = useState<WearableReadingRecord[]>([]);
  const [auraObservations, setAuraObservations] = useState<string[]>([]);

  const [hrTimeframe, setHrTimeframe] = useState<'today' | '7d' | '30d'>('today');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSyncing, setIsSyncing] = useState<boolean>(false);
  const [isManageModalOpen, setIsManageModalOpen] = useState<boolean>(false);

  // Load all smartwatch data
  const loadSmartwatchData = async () => {
    setIsLoading(true);
    try {
      const summary = await smartwatchService.getWellnessSummary();
      setDevice(summary.device);
      setTodayMetrics(summary.todayMetrics);
      setHeartRateData(summary.heartRate);
      setSleepData(summary.sleep);
      setActivityData(summary.activity);
      setReadings(summary.recentReadings);
      setAuraObservations(summary.auraObservations);
    } catch (err) {
      console.error('Failed to load smartwatch telemetry:', err);
      addToast({
        type: 'error',
        title: 'Telemetry Unavailable',
        message: 'Could not load smartwatch data streams. Please try again.',
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadSmartwatchData();
  }, []);

  // Handle Heart Rate timeframe change
  const handleTimeframeChange = async (timeframe: 'today' | '7d' | '30d') => {
    setHrTimeframe(timeframe);
    try {
      const hr = await smartwatchService.getHeartRateData(timeframe);
      setHeartRateData(hr);
    } catch (err) {
      console.error('Failed to load heart rate timeframe:', err);
    }
  };

  // Sync Now action
  const handleSyncNow = async () => {
    setIsSyncing(true);
    try {
      const result = await smartwatchService.syncDevice();
      addToast({
        type: 'info',
        title: result.title,
        message: result.message,
        duration: 5000,
      });
    } catch (err) {
      addToast({
        type: 'error',
        title: 'Sync Failed',
        message: 'Unable to communicate with synchronization service.',
      });
    } finally {
      setIsSyncing(false);
    }
  };

  // Toggle connection state for demo/testing
  const handleToggleConnection = async (connect: boolean) => {
    try {
      const updatedDevice = await smartwatchService.toggleConnectionStatus(connect);
      setDevice(updatedDevice);
      addToast({
        type: connect ? 'success' : 'info',
        title: connect ? 'Demonstration Device Connected' : 'Device Disconnected',
        message: connect
          ? 'Apple Watch Series 10 simulation data active.'
          : 'Smartwatch stream disconnected. Sensor telemetry paused.',
      });
    } catch (err) {
      console.error(err);
    }
  };

  if (isLoading || !device || !todayMetrics || !heartRateData || !sleepData || !activityData) {
    return (
      <div className="w-full max-w-[1520px] mx-auto pb-10 space-y-6 animate-pulse">
        <div className="h-28 bg-white rounded-2xl border border-[#DCE4EC]" />
        <div className="h-44 bg-white rounded-2xl border border-[#DCE4EC]" />
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-32 bg-white rounded-2xl border border-[#DCE4EC]" />
          ))}
        </div>
      </div>
    );
  }

  const isConnected = device.connectionStatus === 'connected_demo';

  return (
    <div className="w-full max-w-[1520px] mx-auto pb-12 space-y-6">
      {/* 1. Page Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-5 sm:p-6 rounded-2xl border border-[#DCE4EC] shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-[#285F9C]">
              Continuous Telemetry
            </span>
            <span className="w-1.5 h-1.5 rounded-full bg-[#DCE4EC]" />
            <span className="text-xs text-[#526274]">Senior Sathi Wearable Hub</span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-bold text-[#24364B] mt-1">
            Smartwatch Monitoring
          </h1>

          <p className="text-sm text-[#526274] mt-0.5">
            Monitor your daily wellness, activity and wearable health readings.
          </p>
        </div>

        {/* Status Pill Badge */}
        <div className="flex items-center gap-2.5 self-start sm:self-auto">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-[#EFF5FB] border border-[#285F9C]/20 text-xs font-semibold text-[#285F9C]">
            <Watch className="w-4 h-4 text-[#285F9C]" />
            <span>Apple Watch Series 10</span>
          </div>
        </div>
      </div>

      {/* 2. Device Connection Card */}
      <DeviceConnectionCard
        device={device}
        isSyncing={isSyncing}
        onSync={handleSyncNow}
        onManage={() => setIsManageModalOpen(true)}
      />

      {/* 3. Conditional Rendering Based on Connection Status */}
      {isConnected ? (
        <>
          {/* Today's Health Overview (6 Metric Cards) */}
          <TodayOverviewGrid metrics={todayMetrics} />

          {/* Heart Rate Analysis Section */}
          <HeartRateAnalysisSection
            data={heartRateData}
            timeframe={hrTimeframe}
            onTimeframeChange={handleTimeframeChange}
          />

          {/* Two-Column Grid: Sleep Analysis & Activity Monitoring */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Sleep Analysis Section */}
            <SleepAnalysisSection data={sleepData} />

            {/* Activity Monitoring Section */}
            <ActivityMonitoringSection data={activityData} />
          </div>

          {/* Recent Health Readings Telemetry Table */}
          <RecentReadingsTable readings={readings} />

          {/* Aura Wellness Insights Section */}
          <AuraInsightsSection observations={auraObservations} />
        </>
      ) : (
        /* Disconnected State View */
        <div className="bg-white rounded-2xl border border-[#DCE4EC] p-8 text-center shadow-xs space-y-4">
          <div className="w-14 h-14 rounded-2xl bg-slate-100 text-[#526274] flex items-center justify-center mx-auto">
            <Watch className="w-7 h-7" />
          </div>

          <div className="max-w-md mx-auto">
            <h3 className="text-lg font-bold text-[#24364B]">
              Smartwatch Is Currently Disconnected
            </h3>
            <p className="text-xs sm:text-sm text-[#526274] mt-1.5 leading-relaxed">
              No live telemetry stream is connected. You can reconnect the demonstration device or manage device options to explore simulated vitals.
            </p>
          </div>

          <div className="pt-2 flex items-center justify-center gap-3">
            <button
              type="button"
              onClick={() => handleToggleConnection(true)}
              className="min-h-[44px] px-5 py-2.5 rounded-xl bg-[#285F9C] hover:bg-[#1E4B7E] text-white font-semibold text-sm flex items-center gap-2 shadow-xs transition-colors"
            >
              <Power className="w-4 h-4" />
              <span>Connect Demonstration Device</span>
            </button>
          </div>
        </div>
      )}

      {/* Device Management Modal */}
      <ManageDeviceModal
        isOpen={isManageModalOpen}
        device={device}
        onClose={() => setIsManageModalOpen(false)}
        onToggleConnection={handleToggleConnection}
      />
    </div>
  );
};

export default SmartwatchPage;

