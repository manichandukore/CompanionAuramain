import React, { useState } from 'react';
import { WearableReadingRecord, WearableMeasurementType } from '../../../types/smartwatch';
import {
  ListFilter,
  Calendar,
  Heart,
  Droplets,
  Footprints,
  Moon,
  Thermometer,
  Flame,
  CheckCircle2,
  Watch,
} from 'lucide-react';

interface RecentReadingsTableProps {
  readings: WearableReadingRecord[];
}

export const RecentReadingsTable: React.FC<RecentReadingsTableProps> = ({ readings }) => {
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [dateFilter, setDateFilter] = useState<string>('all');

  // Filter readings locally
  const filteredReadings = readings.filter((r) => {
    const matchesType = typeFilter === 'all' || r.type === typeFilter;
    const matchesDate =
      dateFilter === 'all' ||
      (dateFilter === 'today' && r.recordedAt.startsWith('Today')) ||
      (dateFilter === 'yesterday' && r.recordedAt.startsWith('Yesterday'));
    return matchesType && matchesDate;
  });

  const getMetricIcon = (type: WearableMeasurementType) => {
    switch (type) {
      case 'heart_rate':
        return <Heart className="w-4 h-4 text-red-500" />;
      case 'blood_oxygen':
        return <Droplets className="w-4 h-4 text-sky-500" />;
      case 'steps':
        return <Footprints className="w-4 h-4 text-[#285F9C]" />;
      case 'sleep':
        return <Moon className="w-4 h-4 text-indigo-500" />;
      case 'body_temperature':
        return <Thermometer className="w-4 h-4 text-emerald-600" />;
      case 'calories':
        return <Flame className="w-4 h-4 text-amber-500" />;
      default:
        return <Watch className="w-4 h-4 text-[#526274]" />;
    }
  };

  const getStatusBadge = (status: WearableReadingRecord['status'], label: string) => {
    switch (status) {
      case 'optimal':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
            {label}
          </span>
        );
      case 'normal':
      case 'goal_met':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-[#285F9C] border border-blue-200">
            <span className="w-1.5 h-1.5 rounded-full bg-[#285F9C]" />
            {label}
          </span>
        );
      case 'monitoring':
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
            <span className="w-1.5 h-1.5 rounded-full bg-slate-500" />
            {label}
          </span>
        );
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-[#DCE4EC] p-5 sm:p-6 shadow-xs">
      {/* Header with Title & Interactive Filters */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-[#DCE4EC]">
        <div>
          <h3 className="text-lg font-bold text-[#24364B]">Recent Health Readings</h3>
          <p className="text-xs text-[#526274]">
            Granular timestamped telemetry synchronized from your Apple Watch Series 10.
          </p>
        </div>

        {/* Filter Controls */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Measurement Type Filter */}
          <div className="flex items-center gap-1.5 bg-[#F7F9FC] border border-[#DCE4EC] px-3 py-1.5 rounded-xl text-xs">
            <ListFilter className="w-3.5 h-3.5 text-[#526274]" />
            <label htmlFor="filter-measurement-type" className="sr-only">Filter by measurement type</label>
            <select
              id="filter-measurement-type"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-transparent text-xs font-semibold text-[#24364B] focus:outline-none cursor-pointer"
            >
              <option value="all">All Measurements</option>
              <option value="heart_rate">Heart Rate</option>
              <option value="blood_oxygen">Blood Oxygen (SpO₂)</option>
              <option value="steps">Step Count</option>
              <option value="sleep">Sleep Duration</option>
              <option value="body_temperature">Wrist Temperature</option>
              <option value="calories">Calories</option>
            </select>
          </div>

          {/* Date Filter */}
          <div className="flex items-center gap-1.5 bg-[#F7F9FC] border border-[#DCE4EC] px-3 py-1.5 rounded-xl text-xs">
            <Calendar className="w-3.5 h-3.5 text-[#526274]" />
            <label htmlFor="filter-date-period" className="sr-only">Filter by date</label>
            <select
              id="filter-date-period"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              className="bg-transparent text-xs font-semibold text-[#24364B] focus:outline-none cursor-pointer"
            >
              <option value="all">All Dates</option>
              <option value="today">Today</option>
              <option value="yesterday">Yesterday</option>
            </select>
          </div>
        </div>
      </div>

      {/* Table Container */}
      <div className="overflow-x-auto mt-4 -mx-5 sm:mx-0">
        <div className="inline-block min-w-full align-middle px-5 sm:px-0">
          <table className="min-w-full divide-y divide-[#DCE4EC] text-left text-sm" aria-label="Smartwatch telemetry table">
            <thead>
              <tr className="bg-[#F7F9FC] text-xs font-bold uppercase tracking-wider text-[#526274]">
                <th scope="col" className="py-3 px-4 rounded-l-lg">
                  Measurement
                </th>
                <th scope="col" className="py-3 px-4">
                  Recorded Value
                </th>
                <th scope="col" className="py-3 px-4">
                  Date &amp; Time
                </th>
                <th scope="col" className="py-3 px-4">
                  Source Device
                </th>
                <th scope="col" className="py-3 px-4 rounded-r-lg">
                  Data Status
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DCE4EC]/60 bg-white">
              {filteredReadings.length > 0 ? (
                filteredReadings.map((reading) => (
                  <tr
                    key={reading.id}
                    className="hover:bg-[#F7F9FC]/70 transition-colors"
                  >
                    {/* Measurement with Icon */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <div className="flex items-center gap-2.5">
                        <div className="w-7 h-7 rounded-lg bg-[#EFF5FB] flex items-center justify-center shrink-0">
                          {getMetricIcon(reading.type)}
                        </div>
                        <span className="font-semibold text-[#24364B]">
                          {reading.typeName}
                        </span>
                      </div>
                    </td>

                    {/* Recorded Value */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className="font-bold text-[#24364B] text-base">
                        {reading.value}
                      </span>
                    </td>

                    {/* Date and Time */}
                    <td className="py-3.5 px-4 whitespace-nowrap text-xs text-[#526274]">
                      {reading.recordedAt}
                    </td>

                    {/* Source Device */}
                    <td className="py-3.5 px-4 whitespace-nowrap text-xs text-[#526274]">
                      <div className="flex items-center gap-1.5">
                        <Watch className="w-3.5 h-3.5 text-[#285F9C]" />
                        <span>{reading.sourceDevice}</span>
                      </div>
                    </td>

                    {/* Status Pill */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      {getStatusBadge(reading.status, reading.statusLabel)}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-xs text-[#526274]">
                    No health readings match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Table Footer */}
      <div className="mt-3 pt-3 border-t border-[#DCE4EC] flex items-center justify-between text-xs text-[#526274]">
        <span>Showing {filteredReadings.length} recorded reading entries</span>
        <span className="text-[11px] text-[#285F9C]">Wrist temperature active on supported hardware</span>
      </div>
    </div>
  );
};

