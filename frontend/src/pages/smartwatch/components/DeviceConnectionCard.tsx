import React from 'react';
import { SmartwatchDeviceInfo } from '../../../types/smartwatch';
import { SmartwatchIllustration } from './SmartwatchIllustration';
import {
  RefreshCw,
  Sliders,
  BatteryCharging,
  Clock,
  ShieldAlert,
  Radio,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';

interface DeviceConnectionCardProps {
  device: SmartwatchDeviceInfo;
  isSyncing: boolean;
  onSync: () => void;
  onManage: () => void;
}

export const DeviceConnectionCard: React.FC<DeviceConnectionCardProps> = ({
  device,
  isSyncing,
  onSync,
  onManage,
}) => {
  const isConnected = device.connectionStatus === 'connected_demo';

  return (
    <div className="w-full bg-white rounded-2xl border border-[#DCE4EC] p-5 sm:p-6 shadow-xs transition-all">
      <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
        {/* Left Side: Mockup Illustration + Meta */}
        <div className="flex flex-col sm:flex-row items-center sm:items-start lg:items-center gap-5 w-full lg:w-auto">
          <SmartwatchIllustration
            connected={isConnected}
            batteryLevel={device.batteryLevel}
            heartRate={76}
          />

          <div className="flex flex-col text-center sm:text-left">
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-[#285F9C]">
                Wearable Device
              </span>
              <span className="w-1.5 h-1.5 rounded-full bg-[#DCE4EC]" />
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#EFF5FB] text-[#285F9C]">
                Sample Device
              </span>
            </div>

            <h2 className="text-xl sm:text-2xl font-bold text-[#24364B] mt-1">
              {device.name}
            </h2>

            <p className="text-sm text-[#526274] mt-0.5">
              Manufacturer: <strong className="text-[#24364B]">{device.manufacturer}</strong> • {device.model}
            </p>

            {/* Quick Status Chips */}
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-3 mt-3 pt-3 border-t border-[#DCE4EC]/60">
              {/* Connection Status */}
              <div className="inline-flex items-center gap-1.5 text-xs font-medium">
                {isConnected ? (
                  <>
                    <span className="w-2 h-2 rounded-full bg-[#3B8664] animate-pulse" />
                    <span className="text-[#3B8664] font-semibold">Demo / Connected</span>
                  </>
                ) : (
                  <>
                    <span className="w-2 h-2 rounded-full bg-slate-400" />
                    <span className="text-[#526274] font-semibold">Not Connected</span>
                  </>
                )}
              </div>

              {/* Battery */}
              <div className="inline-flex items-center gap-1.5 text-xs text-[#526274]">
                <BatteryCharging className="w-4 h-4 text-[#3B8664]" />
                <span>
                  Battery: <strong className="text-[#24364B]">{device.batteryLevel}%</strong>
                </span>
              </div>

              {/* Last Sync */}
              <div className="inline-flex items-center gap-1.5 text-xs text-[#526274]">
                <Clock className="w-4 h-4 text-[#285F9C]" />
                <span>
                  Last Sync: <strong className="text-[#24364B]">{device.lastSyncTime}</strong>
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Side: Action Buttons */}
        <div className="flex flex-row sm:flex-col lg:flex-row items-center gap-3 w-full lg:w-auto shrink-0 justify-end">
          <button
            type="button"
            onClick={onSync}
            disabled={isSyncing}
            className="flex-1 sm:flex-none min-h-[44px] px-5 py-2.5 rounded-xl bg-[#285F9C] hover:bg-[#1E4B7E] text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-xs transition-colors disabled:opacity-60 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#285F9C]"
            aria-label="Synchronize Smartwatch Data"
          >
            <RefreshCw className={`w-4 h-4 ${isSyncing ? 'animate-spin' : ''}`} />
            <span>{isSyncing ? 'Checking...' : 'Sync Now'}</span>
          </button>

          <button
            type="button"
            onClick={onManage}
            className="flex-1 sm:flex-none min-h-[44px] px-5 py-2.5 rounded-xl bg-white hover:bg-[#F7F9FC] border border-[#DCE4EC] text-[#24364B] font-semibold text-sm flex items-center justify-center gap-2 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#285F9C]"
            aria-label="Manage Smartwatch Device"
          >
            <Sliders className="w-4 h-4 text-[#526274]" />
            <span>Manage Device</span>
          </button>
        </div>
      </div>

      {/* Demonstration Notice Strip */}
      <div className="mt-4 pt-3.5 border-t border-[#DCE4EC] flex items-center justify-between flex-wrap gap-2 text-xs text-[#526274]">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-[#285F9C]" />
          <span>
            <strong>Demonstration Mode:</strong> Showing simulated wearable data. No physical Bluetooth pairing is active.
          </span>
        </div>
        <span className="text-[11px] text-[#526274] bg-[#F7F9FC] px-2 py-0.5 rounded border border-[#DCE4EC]">
          Apple HealthKit Ready
        </span>
      </div>
    </div>
  );
};

