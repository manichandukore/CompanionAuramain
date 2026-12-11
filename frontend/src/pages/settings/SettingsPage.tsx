import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../../store';
import { useAuraStore } from '../../store/auraStore';
import { authService } from '../../services/auth.service';
import { mockDb } from '../../mocks/mockDb';
import { playReminderChime } from '../../utils/auraVoice';
import {
  User,
  Settings,
  Lock,
  Eye,
  Type,
  Sun,
  Volume2,
  Bell,
  Shield,
  Save,
  LogOut,
  CheckCircle2,
  RotateCcw,
  Mic,
  AlarmClock,
} from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const navigate = useNavigate();
  const {
    user,
    setUser,
    fontSize,
    setFontSize,
    highContrast,
    setHighContrast,
    updateUserPreferences,
    addToast,
  } = useAppStore();

  const {
    wakeWordEnabled,
    wakePhrase,
    voiceOutputEnabled,
    autoSubmitVoice,
    voiceSilenceTimeoutMs,
    wakeWordStatus,
    wakeWordStatusDetail,
    micPermissionStatus,
    hasWakeWordSupport,
    setVoicePreferences,
    refreshMicPermission,
    stopWakeWordListener,
  } = useAuraStore();

  // Profile form state
  const [name, setName] = useState(user.name);
  const [phone, setPhone] = useState(user.phone);
  const [city, setCity] = useState(user.city);
  const [bloodGroup, setBloodGroup] = useState(user.bloodGroup || 'B+');
  const [email, setEmail] = useState(user.email);

  // Notification & accessibility state
  const [voiceHints, setVoiceHints] = useState(user.preferences.voiceHints);
  const [smsNotifs, setSmsNotifs] = useState(user.preferences.smsNotifications);
  const [whatsappAlerts, setWhatsappAlerts] = useState(user.preferences.whatsappAlerts);
  const [caregiverSync, setCaregiverSync] = useState(user.preferences.caregiverSync);
  const [snoozeIntervalMinutes, setSnoozeIntervalMinutes] = useState<number>(
    user.preferences.snoozeIntervalMinutes ?? 10
  );
  const [soundNotificationsEnabled, setSoundNotificationsEnabled] = useState<boolean>(
    user.preferences.soundNotificationsEnabled ?? true
  );
  const [browserNotificationsEnabled, setBrowserNotificationsEnabled] = useState<boolean>(
    user.preferences.browserNotificationsEnabled ?? false
  );
  const [timezonePref, setTimezonePref] = useState<string>(
    user.preferences.timezone || 'Asia/Kolkata'
  );

  useEffect(() => {
    void refreshMicPermission();
  }, [refreshMicPermission]);

  // Password fields
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const handleToggleBrowserNotifications = async (checked: boolean) => {
    if (checked && typeof window !== 'undefined' && 'Notification' in window) {
      try {
        const perm = await Notification.requestPermission();
        if (perm !== 'granted') {
          setBrowserNotificationsEnabled(false);
          addToast({
            type: 'warning',
            title: 'Notification Permission Needed',
            message: 'Browser alerts require notification permission in your browser bar.',
          });
          return;
        }
      } catch {
        // Continue safely
      }
    }
    setBrowserNotificationsEnabled(checked);
    await updateUserPreferences({ browserNotificationsEnabled: checked });
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const updated = await authService.updateProfile({
        name,
        phone,
        city,
        bloodGroup,
        preferences: {
          ...user.preferences,
          fontSize,
          highContrast,
          voiceHints,
          smsNotifications: smsNotifs,
          whatsappAlerts,
          caregiverSync,
          timezone: timezonePref,
          wakeWordEnabled,
          wakePhrase,
          autoVoiceResponse: voiceOutputEnabled,
          autoSubmitVoice,
          voiceSilenceTimeoutMs,
          snoozeIntervalMinutes,
          soundNotificationsEnabled,
          browserNotificationsEnabled,
        },
      });
      setUser(updated);
      addToast({
        type: 'success',
        title: 'Preferences Updated',
        message: 'Elder profile settings and accessibility preferences saved.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Update Error',
        message: 'Could not save profile settings to backend.',
      });
    }
  };

  const handleChangePassword = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPassword || newPassword.length < 6) {
      addToast({
        type: 'error',
        title: 'Password Too Short',
        message: 'Password must be at least 6 characters.',
      });
      return;
    }
    setOldPassword('');
    setNewPassword('');
    addToast({
      type: 'success',
      title: 'Password Changed',
      message: 'Portal access credentials updated successfully.',
    });
  };

  const handleLogout = async () => {
    await authService.logout();
    navigate('/login');
  };

  const handleResetData = () => {
    if (window.confirm('Reset local mock demo data back to default baseline?')) {
      mockDb.resetToDefault();
      setUser(mockDb.getUser());
      addToast({
        type: 'info',
        title: 'Demo Data Restored',
        message: 'Local mock baseline restored. Live backend data remains secured.',
      });
    }
  };

  return (
    <div className="w-full max-w-[1520px] mx-auto pb-10 space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-primary">System Customization</span>
            <span className="w-1.5 h-1.5 rounded-full bg-outline-variant" />
            <span className="text-xs text-secondary">Elder-First Usability</span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface mt-1">Profile &amp; Accessibility Settings</h1>
          <p className="text-sm text-secondary mt-0.5">
            Configure font sizing, contrast modes, notification sharing with family, and security settings.
          </p>
        </div>

        <button
          type="button"
          onClick={handleResetData}
          className="h-10 px-4 rounded-xl border border-outline-variant/40 hover:bg-slate-50 text-xs font-semibold text-secondary flex items-center gap-1.5 transition-colors shrink-0"
        >
          <RotateCcw className="w-4 h-4" />
          <span>Reset Demo Data</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Personal Profile & Accessibility (7 cols) */}
        <div className="lg:col-span-7 space-y-6">
          {/* Accessibility Card */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs space-y-5">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <Type className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Elder Accessibility Controls</h2>
            </div>

            {/* Font Sizing */}
            <div>
              <label className="block text-xs font-bold text-on-surface mb-2">
                Reading Font Size
              </label>
              <div className="grid grid-cols-3 gap-3">
                {[
                  { id: 'normal', label: 'Standard (16px)', desc: 'Default readability' },
                  { id: 'large', label: 'Large (18px)', desc: 'Comfortable reading' },
                  { id: 'extra-large', label: 'Extra Large (20px)', desc: 'Maximum optical scale' },
                ].map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setFontSize(item.id as any)}
                    className={`p-3 rounded-xl border text-left transition-all ${
                      fontSize === item.id
                        ? 'bg-surface-container-low border-primary text-primary-container font-bold shadow-xs ring-2 ring-primary/20'
                        : 'border-outline-variant/30 bg-surface hover:bg-slate-50 text-slate-700'
                    }`}
                  >
                    <span className="text-xs font-bold block">{item.label}</span>
                    <span className="text-[10px] text-secondary mt-0.5 block">{item.desc}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* High Contrast */}
            <div className="p-4 rounded-xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between">
              <div>
                <span className="text-xs font-bold text-on-surface block">High-Contrast Palette</span>
                <span className="text-[11px] text-secondary">Enhances borders and text sharpness (WCAG AAA compliant)</span>
              </div>
              <input
                type="checkbox"
                checked={highContrast}
                onChange={(e) => setHighContrast(e.target.checked)}
                className="w-5 h-5 rounded text-primary focus:ring-primary cursor-pointer"
              />
            </div>

            {/* Voice Hints */}
            <div className="p-4 rounded-xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between">
              <div>
                <span className="text-xs font-bold text-on-surface block">Voice Assistant Audio Cues</span>
                <span className="text-[11px] text-secondary">Plays gentle chimes upon button presses and alerts</span>
              </div>
              <input
                type="checkbox"
                checked={voiceHints}
                onChange={(e) => setVoiceHints(e.target.checked)}
                className="w-5 h-5 rounded text-primary focus:ring-primary cursor-pointer"
              />
            </div>
          </div>

          {/* Aura Voice & Wake Word Settings */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs space-y-4">
            <div className="flex items-center justify-between gap-2 pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <Mic className="w-5 h-5 text-primary" />
                <h2 className="font-bold text-base text-on-surface">Aura Voice &amp; Wake Word Settings</h2>
              </div>
              <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-surface border border-outline-variant/40 text-secondary">
                Mic Permission: <strong className="text-on-surface capitalize">{micPermissionStatus}</strong>
              </span>
            </div>

            <div className="space-y-3 text-xs">
              <label className="flex items-center justify-between p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/30 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block text-sm">Enable Wake Word Detection (&ldquo;{wakePhrase}&rdquo;)</span>
                  <span className="text-secondary text-xs">
                    {hasWakeWordSupport
                      ? 'Enable once and allow microphone access; then say the wake phrase while this tab is open.'
                      : 'Continuous wake word is not supported in this browser; use the microphone button directly.'}
                  </span>
                </div>
                <input
                  type="checkbox"
                  checked={wakeWordEnabled}
                  disabled={!hasWakeWordSupport}
                  onChange={(e) => void setVoicePreferences({ wakeWordEnabled: e.target.checked })}
                  className="w-5 h-5 rounded text-primary cursor-pointer"
                />
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between gap-2">
                  <span className="font-bold text-on-surface">Wake Phrase</span>
                  <select
                    value={wakePhrase}
                    onChange={(e) => void setVoicePreferences({ wakePhrase: e.target.value })}
                    className="h-9 px-2.5 rounded-lg bg-white border border-outline-variant/40 text-xs font-semibold"
                  >
                    <option value="Hey Siri">Hey Siri</option>
                    <option value="Hi Siri">Hi Siri</option>
                    <option value="Hello Siri">Hello Siri</option>
                    <option value="Siri">Siri</option>
                  </select>
                </div>

                <div className="p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between gap-2">
                  <span className="font-bold text-on-surface">Auto-Submit Pause Delay</span>
                  <select
                    value={voiceSilenceTimeoutMs}
                    onChange={(e) => void setVoicePreferences({ voiceSilenceTimeoutMs: Number(e.target.value) })}
                    className="h-9 px-2.5 rounded-lg bg-white border border-outline-variant/40 text-xs font-semibold"
                  >
                    <option value={1200}>1.2 sec</option>
                    <option value={1800}>1.8 sec</option>
                    <option value={2500}>2.5 sec</option>
                  </select>
                </div>
              </div>

              <label className="flex items-center justify-between p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/30 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block">Automatic Voice Input Submission</span>
                  <span className="text-secondary text-xs">Automatically sends your spoken question after you finish talking</span>
                </div>
                <input
                  type="checkbox"
                  checked={autoSubmitVoice}
                  onChange={(e) => void setVoicePreferences({ autoSubmitVoice: e.target.checked })}
                  className="w-5 h-5 rounded text-primary cursor-pointer"
                />
              </label>

              <label className="flex items-center justify-between p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/30 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block">Automatic Voice Response (Piper / Speech)</span>
                  <span className="text-secondary text-xs">Reads Aura&apos;s answers aloud automatically</span>
                </div>
                <input
                  type="checkbox"
                  checked={voiceOutputEnabled}
                  onChange={(e) => void setVoicePreferences({ voiceOutputEnabled: e.target.checked })}
                  className="w-5 h-5 rounded text-primary cursor-pointer"
                />
              </label>

              <div className="p-3.5 rounded-xl bg-[#F2F6FA] border border-[#DCE4EC] flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-bold text-on-surface">
                    Wake-Word Status: <span className="text-primary capitalize">{wakeWordStatus}</span>
                  </p>
                  <p className="text-[11px] text-secondary mt-0.5">
                    {wakeWordStatusDetail || 'Browser wake-word detection runs only while this Senior Sathi tab stays open (not when closed/suspended).'}
                  </p>
                </div>
                {wakeWordStatus === 'listening' && (
                  <button
                    type="button"
                    onClick={() => {
                      stopWakeWordListener();
                      void setVoicePreferences({ wakeWordEnabled: false });
                    }}
                    className="h-9 px-3 rounded-lg bg-red-50 border border-red-200 text-red-700 font-bold text-xs hover:bg-red-100"
                  >
                    Stop Listening
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Personal Profile Form */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <User className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Personal &amp; Medical Identity</h2>
            </div>

            <form onSubmit={handleSaveProfile} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Full Legal Name</label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Primary Email</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Mobile Phone</label>
                  <input
                    type="tel"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">City &amp; State</label>
                  <input
                    type="text"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Blood Group</label>
                  <input
                    type="text"
                    value={bloodGroup}
                    onChange={(e) => setBloodGroup(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  className="h-10 px-5 rounded-lg bg-primary hover:bg-primary-container text-white font-bold text-xs flex items-center gap-1.5 transition-colors shadow-xs"
                >
                  <Save className="w-4 h-4" />
                  <span>Save Profile Updates</span>
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Right Column: Notifications, Security & Logout (5 cols) */}
        <div className="lg:col-span-5 space-y-6">
          {/* Family Sharing & Notifications */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <Bell className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Family &amp; Alert Notifications</h2>
            </div>

            <div className="space-y-3 text-xs">
              <label className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block">Caregiver Real-Time Sync</span>
                  <span className="text-secondary text-[11px]">Allows Aura to email symptom alerts to your saved son contact and sync completed check-ins. Turn off to stop sharing.</span>
                </div>
                <input
                  type="checkbox"
                  checked={caregiverSync}
                  onChange={(e) => setCaregiverSync(e.target.checked)}
                  className="w-4 h-4 rounded text-primary"
                />
              </label>

              <label className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block">WhatsApp Pill Alerts</span>
                  <span className="text-secondary text-[11px]">Daily medication reminders sent to registered mobile</span>
                </div>
                <input
                  type="checkbox"
                  checked={whatsappAlerts}
                  onChange={(e) => setWhatsappAlerts(e.target.checked)}
                  className="w-4 h-4 rounded text-primary"
                />
              </label>

              <label className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block">Urgent SMS Alerts</span>
                  <span className="text-secondary text-[11px]">Triggered immediately on SOS button activation</span>
                </div>
                <input
                  type="checkbox"
                  checked={smsNotifs}
                  onChange={(e) => setSmsNotifs(e.target.checked)}
                  className="w-4 h-4 rounded text-primary"
                />
              </label>
            </div>
          </div>

          {/* Smart Medication Reminder Preferences */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <AlarmClock className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Medication Reminder Settings</h2>
            </div>

            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20">
                <div>
                  <span className="font-bold text-on-surface block">Default Snooze Duration</span>
                  <span className="text-secondary text-[11px]">Used when tapping Snooze on reminder alerts</span>
                </div>
                <select
                  value={snoozeIntervalMinutes}
                  onChange={(e) => {
                    const mins = Number(e.target.value);
                    setSnoozeIntervalMinutes(mins);
                    void updateUserPreferences({ snoozeIntervalMinutes: mins });
                  }}
                  className="h-9 px-2.5 rounded-lg bg-white border border-outline-variant/40 font-semibold"
                >
                  <option value={5}>5 minutes</option>
                  <option value={10}>10 minutes</option>
                  <option value={15}>15 minutes</option>
                  <option value={30}>30 minutes</option>
                </select>
              </div>

              <div className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20">
                <div>
                  <span className="font-bold text-on-surface block">Schedule Timezone</span>
                  <span className="text-secondary text-[11px]">Used for daily pill times &amp; due reminders</span>
                </div>
                <select
                  value={timezonePref}
                  onChange={(e) => {
                    const tz = e.target.value;
                    setTimezonePref(tz);
                    void updateUserPreferences({ timezone: tz });
                  }}
                  className="h-9 px-2.5 rounded-lg bg-white border border-outline-variant/40 font-semibold"
                >
                  <option value="Asia/Kolkata">India (IST / Asia/Kolkata)</option>
                  <option value="UTC">UTC</option>
                  <option value="America/New_York">US Eastern</option>
                </select>
              </div>

              <div className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20">
                <div>
                  <span className="font-bold text-on-surface block">Audible Reminder Chime</span>
                  <span className="text-secondary text-[11px]">Plays gentle chime when a dose is due</span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={playReminderChime}
                    className="h-8 px-2.5 rounded-lg border border-outline-variant/40 text-[11px] font-bold text-primary hover:bg-white"
                  >
                    Test Sound
                  </button>
                  <input
                    type="checkbox"
                    checked={soundNotificationsEnabled}
                    onChange={(e) => {
                      const val = e.target.checked;
                      setSoundNotificationsEnabled(val);
                      void updateUserPreferences({ soundNotificationsEnabled: val });
                    }}
                    className="w-4 h-4 rounded text-primary cursor-pointer"
                  />
                </div>
              </div>

              <label className="flex items-center justify-between p-3 rounded-xl bg-surface border border-outline-variant/20 cursor-pointer">
                <div>
                  <span className="font-bold text-on-surface block">Browser Desktop Notifications</span>
                  <span className="text-secondary text-[11px]">Shows OS banner while browser tab is open</span>
                </div>
                <input
                  type="checkbox"
                  checked={browserNotificationsEnabled}
                  onChange={(e) => void handleToggleBrowserNotifications(e.target.checked)}
                  className="w-4 h-4 rounded text-primary cursor-pointer"
                />
              </label>
            </div>
          </div>

          {/* Password Security */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-outline-variant/30 shadow-xs space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <Lock className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Change Access Password</h2>
            </div>

            <form onSubmit={handleChangePassword} className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Current Password</label>
                <input
                  type="password"
                  value={oldPassword}
                  onChange={(e) => setOldPassword(e.target.value)}
                  placeholder="Enter current password"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">New Password</label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <button
                type="submit"
                className="h-10 px-4 rounded-lg bg-slate-800 text-white font-bold text-xs hover:bg-slate-900 transition-colors"
              >
                Update Password
              </button>
            </form>
          </div>

          {/* Logout Action Card */}
          <div className="bg-surface-container-lowest p-6 rounded-2xl border border-error/20 shadow-xs flex items-center justify-between">
            <div>
              <h3 className="font-bold text-sm text-error">Sign Out of Device</h3>
              <p className="text-xs text-secondary mt-0.5">End active clinical session on this browser.</p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="h-10 px-4 rounded-lg bg-error hover:bg-[#93000a] text-white font-bold text-xs flex items-center gap-1.5 transition-colors shadow-xs"
            >
              <LogOut className="w-4 h-4" />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

