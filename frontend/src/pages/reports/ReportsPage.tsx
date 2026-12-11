import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../../store';
import { useAuraStore } from '../../store/auraStore';
import { reportService } from '../../services/report.service';
import { healthService } from '../../services/health.service';
import { medicationService } from '../../services/medication.service';
import { MedicalReport, ExtractedLabValue, HealthCheckIn, Medication } from '../../types';
import { formatFoodInstruction, formatReadableDate } from '../../utils/healthUiHelpers';
import {
  FileText,
  UploadCloud,
  CheckCircle2,
  AlertTriangle,
  Bot,
  Trash2,
  FileCheck,
  Edit2,
  Save,
  Search,
  ExternalLink,
  Heart,
  Pill,
  Stethoscope,
  Droplet,
} from 'lucide-react';

export const ReportsPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, addToast } = useAppStore();

  const [reports, setReports] = useState<MedicalReport[]>([]);
  const [selectedReportId, setSelectedReportId] = useState<string | null>('rep_lipid_01');
  const [latestCheckIn, setLatestCheckIn] = useState<HealthCheckIn | null>(null);
  const [medications, setMedications] = useState<Medication[]>([]);
  const [loading, setLoading] = useState(true);

  // Upload state
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  // Editing OCR values state
  const [editingOcr, setEditingOcr] = useState(false);
  const [ocrText, setOcrText] = useState('');

  const loadReports = async () => {
    try {
      const [repRes, chkRes, medRes] = await Promise.allSettled([
        reportService.getReports(),
        healthService.getCheckIns(),
        medicationService.getMedications(),
      ]);

      if (repRes.status === 'fulfilled') {
        const data = repRes.value;
        setReports(data);
        if (data.length > 0) {
          setSelectedReportId(data[0].id);
          setOcrText(data[0].ocrRawText || '');
        }
      }
      if (chkRes.status === 'fulfilled' && Array.isArray(chkRes.value) && chkRes.value.length > 0) {
        const sortedChk = [...chkRes.value].sort(
          (a, b) => new Date(b.timestamp || b.date).getTime() - new Date(a.timestamp || a.date).getTime()
        );
        setLatestCheckIn(sortedChk[0]);
      }
      if (medRes.status === 'fulfilled' && Array.isArray(medRes.value)) {
        setMedications(medRes.value);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const selectedReport = reports.find((r) => r.id === selectedReportId) || reports[0];

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    const file = files[0];
    if (file.size > 10 * 1024 * 1024) {
      addToast({
        type: 'error',
        title: 'File Too Large',
        message: 'Maximum supported upload size is 10 MB.',
      });
      return;
    }

    setIsUploading(true);
    setUploadProgress(20);

    const interval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev >= 90) {
          clearInterval(interval);
          return 90;
        }
        return prev + 25;
      });
    }, 200);

    try {
      const newReport = await reportService.uploadReport(file, 'blood_test');
      clearInterval(interval);
      setUploadProgress(100);
      setReports((prev) => [newReport, ...prev]);
      setSelectedReportId(newReport.id);
      setOcrText(newReport.ocrRawText || '');
      addToast({
        type: 'success',
        title: 'Report Processed Successfully',
        message: `${file.name} uploaded and clinical OCR parameters extracted.`,
      });
    } catch {
      clearInterval(interval);
      addToast({
        type: 'error',
        title: 'Upload Failed',
        message: 'Could not process medical document.',
      });
    } finally {
      setTimeout(() => {
        setIsUploading(false);
        setUploadProgress(0);
      }, 500);
    }
  };

  const handleDeleteReport = async (reportId: string, title: string) => {
    if (!window.confirm(`Are you sure you want to delete "${title}"?`)) return;

    try {
      await reportService.deleteReport(reportId);
      const remaining = reports.filter((r) => r.id !== reportId);
      setReports(remaining);
      if (selectedReportId === reportId && remaining.length > 0) {
        setSelectedReportId(remaining[0].id);
        setOcrText(remaining[0].ocrRawText || '');
      }
      addToast({
        type: 'info',
        title: 'Report Deleted',
        message: `${title} removed from portal.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not delete report.',
      });
    }
  };

  const handleSaveOcrCorrection = async () => {
    if (!selectedReport) return;
    try {
      const updated = await reportService.updateReport(selectedReport.id, {
        ocrRawText: ocrText,
      });
      setReports((prev) => prev.map((r) => (r.id === selectedReport.id ? updated : r)));
      setEditingOcr(false);
      addToast({
        type: 'success',
        title: 'OCR Text Updated',
        message: 'Corrections stored for AI cross-referencing.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not save corrections.',
      });
    }
  };

  const handleAskAura = () => {
    if (!selectedReport) return;
    useAuraStore.getState().openAura(`Please explain my medical report: ${selectedReport.title}`);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="w-full max-w-[1520px] mx-auto pb-10 space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-primary">Lab Diagnostics</span>
            <span className="w-1.5 h-1.5 rounded-full bg-outline-variant" />
            <span className="text-xs text-secondary">ABDM Compliant Vault</span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface mt-1">AI Medical Report Analyzer</h1>
          <p className="text-sm text-secondary mt-0.5">
            Upload blood work, imaging scans, and discharge summaries for automated parameter extraction and Aura consultation.
          </p>
        </div>

        {/* Upload Trigger Button */}
        <label className="h-11 px-5 rounded-xl bg-primary hover:bg-primary-container text-white font-bold text-xs sm:text-sm flex items-center gap-2 shadow-xs transition-colors cursor-pointer shrink-0">
          <UploadCloud className="w-4 h-4" />
          <span>Upload Lab Report</span>
          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg"
            onChange={handleFileUpload}
            className="hidden"
          />
        </label>
      </div>

      {/* Upload Progress Bar if active */}
      {isUploading && (
        <div className="p-4 rounded-2xl bg-white border border-primary/30 shadow-sm space-y-2">
          <div className="flex justify-between text-xs font-semibold">
            <span>Uploading & Extracting Diagnostic Parameters...</span>
            <span className="text-primary">{uploadProgress}%</span>
          </div>
          <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-primary transition-all duration-300"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        </div>
      )}

      {/* 2-Column: Report List (4 cols) + Extracted Clinical Parameters & OCR (8 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Reports List */}
        <div className="lg:col-span-4 bg-white p-5 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all space-y-3">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <h2 className="font-bold text-base text-on-surface flex items-center gap-2">
              <FileText className="w-4 h-4 text-primary" />
              <span>Diagnostic Vault</span>
            </h2>
            <span className="text-xs text-secondary">{reports.length} files</span>
          </div>

          <div className="space-y-2">
            {reports.map((rep) => {
              const isSelected = rep.id === selectedReportId;

              return (
                <div
                  key={rep.id}
                  onClick={() => {
                    setSelectedReportId(rep.id);
                    setOcrText(rep.ocrRawText || '');
                    setEditingOcr(false);
                  }}
                  className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                    isSelected
                      ? 'border-primary bg-surface-container-low shadow-xs'
                      : 'border-slate-100 hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="font-bold text-xs sm:text-sm text-on-surface line-clamp-1">
                      {rep.title}
                    </span>
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#EBF4EF] text-[#3B8664] shrink-0">
                      Extracted
                    </span>
                  </div>

                  <p className="text-xs text-secondary mt-1">
                    {rep.date} • {rep.labName || 'Dr. Lal PathLabs'}
                  </p>

                  <div className="pt-2 mt-2 border-t border-slate-200/60 flex items-center justify-between text-[11px] text-secondary">
                    <span>{rep.fileName}</span>
                    <span>{rep.fileSize}</span>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="pt-3 border-t border-slate-100 text-[11px] text-secondary">
            Encrypted storage in accordance with ISO 27001 medical standards.
          </div>
        </div>

        {/* Right Column: Detailed Extraction & OCR */}
        {selectedReport ? (
          <div className="lg:col-span-8 space-y-5">
            {/* Report Header Card */}
            <div className="bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-primary">
                      {selectedReport.category.replace('_', ' ')}
                    </span>
                    <span className="text-xs text-secondary">• {selectedReport.date}</span>
                  </div>
                  <h2 className="text-xl font-bold text-on-surface mt-1">{selectedReport.title}</h2>
                  <p className="text-xs text-secondary mt-0.5">
                    Lab: {selectedReport.labName} • Reviewing Physician: {selectedReport.doctorName}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleAskAura}
                    className="h-10 px-4 rounded-xl bg-primary-container text-white font-bold text-xs flex items-center gap-1.5 hover:bg-primary shadow-xs transition-colors"
                  >
                    <Bot className="w-4 h-4" />
                    <span>Ask Aura About Report</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDeleteReport(selectedReport.id, selectedReport.title)}
                    className="p-2.5 rounded-xl border border-outline-variant/40 hover:bg-error-container/20 text-error transition-colors"
                    title="Delete report"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Summary Note */}
              <div className="p-4 rounded-xl bg-surface-container-low border border-outline-variant/30 text-xs text-on-surface leading-relaxed">
                <strong>Clinical AI Impression:</strong> {selectedReport.summaryNote}
              </div>

              {/* Extracted Parameters Table */}
              <div>
                <h3 className="font-bold text-sm text-on-surface mb-3 flex items-center gap-2">
                  <FileCheck className="w-4 h-4 text-primary" />
                  <span>Extracted Test Parameters &amp; Reference Ranges</span>
                </h3>

                <div className="overflow-x-auto rounded-xl border border-outline-variant/30">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-outline-variant/30 text-secondary uppercase font-bold tracking-wider">
                      <tr>
                        <th className="py-2.5 px-3">Test Name</th>
                        <th className="py-2.5 px-3">Recorded Value</th>
                        <th className="py-2.5 px-3">Reference Range</th>
                        <th className="py-2.5 px-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {selectedReport.extractedValues.map((val, idx) => {
                        const isHigh = val.status === 'high';
                        const isLow = val.status === 'low';

                        return (
                          <tr key={idx} className={isHigh || isLow ? 'bg-[#FFF8ED]/40' : ''}>
                            <td className="py-3 px-3 font-semibold text-on-surface">{val.name}</td>
                            <td className="py-3 px-3 font-bold text-on-surface">
                              {val.value} {val.unit}
                            </td>
                            <td className="py-3 px-3 text-secondary">{val.referenceRange}</td>
                            <td className="py-3 px-3">
                              {isHigh ? (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#FFF8ED] text-[#B87A28] border border-[#B87A28]/30">
                                  High
                                </span>
                              ) : isLow ? (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-error-container text-error">
                                  Low
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#EBF4EF] text-[#3B8664]">
                                  Normal
                                </span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Raw OCR Text & Editor */}
              <div className="pt-3 border-t border-slate-100">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-secondary uppercase tracking-wider">
                    Raw OCR Scanned Text
                  </span>
                  {!editingOcr ? (
                    <button
                      type="button"
                      onClick={() => setEditingOcr(true)}
                      className="text-xs text-primary font-bold hover:underline flex items-center gap-1"
                    >
                      <Edit2 className="w-3.5 h-3.5" />
                      <span>Correct OCR Errors</span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={handleSaveOcrCorrection}
                      className="text-xs text-tertiary font-bold hover:underline flex items-center gap-1"
                    >
                      <Save className="w-3.5 h-3.5" />
                      <span>Save Correction</span>
                    </button>
                  )}
                </div>

                {editingOcr ? (
                  <textarea
                    rows={6}
                    value={ocrText}
                    onChange={(e) => setOcrText(e.target.value)}
                    className="w-full p-3 rounded-xl bg-surface border border-outline-variant/40 font-mono text-xs focus:ring-2 focus:ring-primary"
                  />
                ) : (
                  <pre className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 font-mono text-xs text-slate-700 whitespace-pre-wrap max-h-48 overflow-y-auto">
                    {ocrText || selectedReport.ocrRawText}
                  </pre>
                )}
              </div>
            </div>
          </div>
        ) : (
          <div className="lg:col-span-8 bg-surface-container-lowest p-8 rounded-2xl border border-outline-variant/30 text-center text-secondary">
            No medical reports uploaded yet.
          </div>
        )}
      </div>

      {/* Relocated Detailed Medical Profile, Vitals & Medication Refill Reference */}
      <section className="bg-white p-6 rounded-2xl border-2 border-[#006269]/30 shadow-sm space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-100">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-primary">
              Clinical Reference Record
            </span>
            <h2 className="text-xl font-bold text-on-surface mt-0.5">
              Detailed Medical Information &amp; Latest Vitals
            </h2>
          </div>
          {latestCheckIn && (
            <span className="text-xs font-semibold text-secondary">
              Last vitals check-in: {formatReadableDate(latestCheckIn.timestamp || latestCheckIn.date)}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Primary Care Physician */}
          <div className="p-4 rounded-xl bg-[#EAF3FF] border border-[#B8D4F5] space-y-1.5">
            <div className="flex items-center gap-2 text-primary font-bold text-xs uppercase tracking-wider">
              <Stethoscope className="w-4 h-4" />
              <span>Primary Care Physician</span>
            </div>
            <p className="text-base font-bold text-on-surface">
              {user.primaryDoctor?.name || 'Dr. Example'}
            </p>
            <p className="text-xs text-secondary">
              {user.primaryDoctor?.specialty || 'Senior Geriatrician'}
            </p>
            <p className="text-xs text-on-surface font-medium">
              {user.primaryDoctor?.clinic || 'Example Clinic'} •{' '}
              {user.primaryDoctor?.phone || '+91 00000 00003'}
            </p>
          </div>

          {/* Latest Vitals */}
          <div className="p-4 rounded-xl bg-[#EAF3FF] border border-[#B8D4F5] space-y-1.5">
            <div className="flex items-center gap-2 text-primary font-bold text-xs uppercase tracking-wider">
              <Heart className="w-4 h-4 text-[#C53030]" />
              <span>Latest Recorded Vitals</span>
            </div>
            <p className="text-base font-bold text-on-surface">
              BP:{' '}
              {latestCheckIn?.systolicBP && latestCheckIn?.diastolicBP
                ? `${latestCheckIn.systolicBP}/${latestCheckIn.diastolicBP} mmHg`
                : 'Not recorded'}
            </p>
            <p className="text-xs text-on-surface font-medium flex items-center gap-1.5">
              <Droplet className="w-3.5 h-3.5 text-primary" />
              Blood Sugar:{' '}
              {latestCheckIn?.bloodSugar
                ? `${latestCheckIn.bloodSugar} mg/dL (${latestCheckIn.bloodSugarType || 'reading'})`
                : 'Not recorded'}
            </p>
            <p className="text-xs text-secondary">
              Blood Group: <strong>{user.bloodGroup || 'B+'}</strong> • Age {user.age}
            </p>
          </div>

          {/* Active Prescriptions & Stock Alerts */}
          <div className="p-4 rounded-xl bg-[#EAF3FF] border border-[#B8D4F5] space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-primary font-bold text-xs uppercase tracking-wider">
                <Pill className="w-4 h-4" />
                <span>Prescribed Medications ({medications.length})</span>
              </div>
              <button
                type="button"
                onClick={() => navigate('/medications')}
                className="text-xs font-bold text-primary hover:underline"
              >
                Manage
              </button>
            </div>

            {medications.length === 0 ? (
              <p className="text-xs text-secondary">No active prescriptions recorded.</p>
            ) : (
              <div className="space-y-1.5 max-h-28 overflow-y-auto pr-1">
                {medications.map((med) => {
                  const lowStock = med.currentStock <= med.refillThreshold;
                  return (
                    <div key={med.id} className="text-xs flex items-center justify-between gap-2 bg-white/80 px-2.5 py-1.5 rounded-lg">
                      <span className="font-semibold text-on-surface truncate">
                        {med.name} ({formatFoodInstruction(med.instructions)})
                      </span>
                      <span
                        className={`shrink-0 font-bold ${
                          lowStock ? 'text-[#991B1B]' : 'text-secondary'
                        }`}
                      >
                        {med.currentStock} left
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
};

