import React from 'react';
import { SmartwatchDeviceInfo } from '../../../types/smartwatch';
import {
  X,
  Sliders,
  Watch,
  Battery,
  Clock,
  ShieldAlert,
  Info,
  CheckCircle2,
  Power,
  RefreshCw,
} from 'lucide-react';

interface ManageDeviceModalProps {
  isOpen: boolean;
  device: SmartwatchDeviceInfo;
  onClose: () => void;
  onToggleConnection: (connected: boolean) => void;
}

export const ManageDeviceModal: React.FC<ManageDeviceModalProps> = ({
  isOpen,
  device,
  onClose,
  onToggleConnection,
}) => {
  if (!isOpen) return null;

  const isConnected = device.connectionStatus === 'connected_demo';

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="manage-device-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs"
    >
      <div className="relative w-full max-w-lg bg-white rounded-2xl border border-[#DCE4EC] shadow-2xl p-6 overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-[#DCE4EC]">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#EFF5FB] text-[#285F9C] flex items-center justify-center shrink-0">
              <Watch className="w-5 h-5" />
            </div>
            <div>
              <h3 id="manage-device-title" className="text-lg font-bold text-[#24364B]">
                Device Management
              </h3>
              <p className="text-xs text-[#526274]">
                Wearable hardware profiles and platform synchronization settings.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-[#526274] hover:bg-[#F7F9FC] transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#285F9C]"
            aria-label="Close dialog"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="py-4 space-y-4 max-h-[70vh] overflow-y-auto pr-1">
          {/* Device Profile Box */}
          <div className="p-4 rounded-xl bg-[#F7F9FC] border border-[#DCE4EC] space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#526274] uppercase tracking-wider">Device Name</span>
              <span className="text-sm font-bold text-[#24364B]">{device.name}</span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#526274] uppercase tracking-wider">Manufacturer</span>
              <span className="text-sm font-semibold text-[#24364B]">{device.manufacturer}</span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#526274] uppercase tracking-wider">Firmware</span>
              <span className="text-xs font-medium text-[#526274]">{device.firmwareVersion}</span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#526274] uppercase tracking-wider">Status</span>
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#3B8664]">
                <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-[#3B8664]' : 'bg-slate-400'}`} />
                {isConnected ? 'Demo Active (Simulated)' : 'Disconnected'}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#526274] uppercase tracking-wider">Battery</span>
              <span className="text-sm font-bold text-[#24364B]">{device.batteryLevel}%</span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#526274] uppercase tracking-wider">Last Sync</span>
              <span className="text-xs font-medium text-[#526274]">{device.lastSyncTime}</span>
            </div>
          </div>

          {/* Supported Health Streams */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-[#526274] mb-2">
              Supported Health Data Types
            </h4>
            <div className="flex flex-wrap gap-1.5">
              {[
                'Heart Rate (PPG)',
                'Blood Oxygen (SpO₂)',
                'Step Count & Cadence',
                'Sleep Stages & Duration',
                'Active Energy (Calories)',
                'Wrist Temperature',
              ].map((type) => (
                <span
                  key={type}
                  className="px-2.5 py-1 rounded-lg text-xs font-medium bg-[#EFF5FB] text-[#285F9C] border border-[#285F9C]/15"
                >
                  ✓ {type}
                </span>
              ))}
            </div>
          </div>

          {/* Planned Integration Notice */}
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-3">
            <Info className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
            <div className="text-xs text-amber-900 leading-relaxed">
              <strong>Future Integration:</strong> Live wearable hardware pairing via Apple HealthKit and Google Health Connect will be supported in future updates. Currently, this screen displays an interactive clinical simulation.
            </div>
          </div>

          {/* Simulation Toggle (Connected vs Disconnected) */}
          <div className="p-3.5 rounded-xl bg-[#F7F9FC] border border-[#DCE4EC] flex items-center justify-between">
            <div>
              <p className="text-xs font-bold text-[#24364B]">Simulation Connection State</p>
              <p className="text-[11px] text-[#526274]">
                Toggle to test how the screen renders when disconnected.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onToggleConnection(!isConnected)}
              className={`min-h-[38px] px-3.5 py-1.5 rounded-xl text-xs font-bold transition-colors flex items-center gap-1.5 ${
                isConnected
                  ? 'bg-red-50 text-red-700 border border-red-200 hover:bg-red-100'
                  : 'bg-[#285F9C] text-white hover:bg-[#1E4B7E]'
              }`}
            >
              <Power className="w-3.5 h-3.5" />
              <span>{isConnected ? 'Disconnect' : 'Connect Demo'}</span>
            </button>
          </div>
        </div>

        {/* Footer */}
        <div className="pt-4 border-t border-[#DCE4EC] flex items-center justify-end gap-2.5">
          <button
            type="button"
            onClick={onClose}
            className="min-h-[44px] px-5 py-2 rounded-xl bg-[#285F9C] hover:bg-[#1E4B7E] text-white font-semibold text-xs sm:text-sm transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#285F9C]"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};

