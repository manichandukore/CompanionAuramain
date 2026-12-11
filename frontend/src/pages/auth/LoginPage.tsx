import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { authService } from '../../services/auth.service';
import { useAppStore } from '../../store';
import {
  Lock,
  Mail,
  Eye,
  EyeOff,
  UserCheck,
  ShieldCheck,
  HeartHandshake,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { setUser, addToast } = useAppStore();

  const isRegisterInitial = location.pathname === '/register';
  const isForgotInitial = location.pathname === '/forgot-password';

  const [mode, setMode] = useState<'login' | 'register' | 'forgot'>(
    isForgotInitial ? 'forgot' : isRegisterInitial ? 'register' : 'login'
  );

  // Form states
  const [identifier, setIdentifier] = useState('senior@example.com');
  const [password, setPassword] = useState('Demo-Only-Change-Me!');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);

  // Register fields
  const [name, setName] = useState('Demo User');
  const [phone, setPhone] = useState('+91 00000 00000');
  const [age, setAge] = useState<number>(68);
  const [city, setCity] = useState('New Delhi');
  const [caregiverName, setCaregiverName] = useState('Caregiver Example');
  const [caregiverPhone, setCaregiverPhone] = useState('+91 00000 00001');

  const [isLoading, setIsLoading] = useState(false);
  const [forgotSubmitted, setForgotSubmitted] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      if (mode === 'login') {
        const { user } = await authService.login({ identifier, password, rememberMe });
        setUser(user);
        addToast({
          type: 'success',
          title: `Welcome back, ${user.name.split(' ')[0]}`,
          message: 'Secure portal access authenticated.',
        });
        navigate('/dashboard');
      } else if (mode === 'register') {
        const { user } = await authService.register({
          name,
          email: identifier,
          phone,
          age,
          gender: 'Female',
          city,
          password,
          caregiverName,
          caregiverPhone,
        });
        setUser(user);
        addToast({
          type: 'success',
          title: 'Account created successfully',
          message: 'Welcome to Senior Sathi Elder Care.',
        });
        navigate('/dashboard');
      } else if (mode === 'forgot') {
        await authService.requestPasswordReset(identifier);
        setForgotSubmitted(true);
        addToast({
          type: 'info',
          title: 'Reset instructions dispatched',
          message: 'Please check your registered SMS / email.',
        });
      }
    } catch {
      addToast({
        type: 'error',
        title: 'Authentication Failed',
        message: 'Please check your credentials and try again.',
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-surface flex items-center justify-center p-4 sm:p-6 lg:p-8">
      <div className="w-full max-w-5xl mx-auto rounded-2xl overflow-hidden shadow-xl bg-surface-container-lowest border border-outline-variant/30">
        <div className="grid grid-cols-1 md:grid-cols-12 min-h-[640px]">
          {/* Left Editorial & Trust Brand Column */}
          <section
            aria-label="Brand Overview and Patient Assurance"
            className="md:col-span-5 bg-surface-container-low p-6 sm:p-10 flex flex-col justify-between"
          >
            <div className="space-y-8">
              {/* Brand Anchor */}
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-xl bg-primary-container text-white flex items-center justify-center font-bold text-xl shadow-xs">
                    SS
                  </div>
                  <div>
                    <span className="font-headline-sm text-headline-sm text-on-surface tracking-tight block font-bold">
                      Senior Sathi
                    </span>
                    <span className="font-label-sm text-[12px] text-secondary uppercase tracking-widest block font-medium">
                      Wellness Platform
                    </span>
                  </div>
                </div>
                <div className="h-1 w-12 bg-primary-container rounded-full" />
              </div>

              {/* Editorial Lead */}
              <div className="space-y-2">
                <h1 className="font-headline-lg text-2xl sm:text-3xl font-bold text-on-surface leading-tight">
                  Thoughtful, dignified wellness tracking designed for every stage of life.
                </h1>
                <p className="font-body-md text-secondary leading-relaxed text-sm sm:text-base">
                  A calm, structured clinical companion balancing elder autonomy with continuous family reassurance.
                </p>
              </div>

              {/* Trust Pillars */}
              <ul className="space-y-4 text-left" role="list">
                <li className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-lg bg-surface-container flex items-center justify-center shrink-0 text-primary mt-0.5">
                    <HeartHandshake className="w-4 h-4" />
                  </div>
                  <div>
                    <h2 className="font-body-semibold text-sm font-semibold text-on-surface">
                      Caregiver Collaboration
                    </h2>
                    <p className="font-label-md text-xs text-secondary mt-0.5 leading-normal">
                      Keep adult children and family informed in real time with selective sharing permissions.
                    </p>
                  </div>
                </li>

                <li className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-lg bg-surface-container flex items-center justify-center shrink-0 text-primary mt-0.5">
                    <UserCheck className="w-4 h-4" />
                  </div>
                  <div>
                    <h2 className="font-body-semibold text-sm font-semibold text-on-surface">
                      Non-Diagnostic Wellness AI
                    </h2>
                    <p className="font-label-md text-xs text-secondary mt-0.5 leading-normal">
                      Daily check-in logs and symptom trends curated for effortless clinical review with your doctor.
                    </p>
                  </div>
                </li>

                <li className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-lg bg-surface-container flex items-center justify-center shrink-0 text-primary mt-0.5">
                    <ShieldCheck className="w-4 h-4" />
                  </div>
                  <div>
                    <h2 className="font-body-semibold text-sm font-semibold text-on-surface">
                      Strict Privacy & ABDM Alignment
                    </h2>
                    <p className="font-label-md text-xs text-secondary mt-0.5 leading-normal">
                      Private health records encrypted with HIPAA/ABDM clinical privacy standards.
                    </p>
                  </div>
                </li>
              </ul>
            </div>

            {/* Senior Quote Card */}
            <div className="mt-8 p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/30 shadow-xs">
              <blockquote className="font-body-md text-xs sm:text-sm text-on-surface italic">
                “Senior Sathi gives my son complete peace of mind across cities while preserving my daily independence.”
              </blockquote>
              <footer className="mt-2 text-xs text-secondary font-semibold">
                — Demo User S., 68, New Delhi
              </footer>
            </div>
          </section>

          {/* Right Form Column */}
          <section
            aria-label="Authentication Panel"
            className="md:col-span-7 bg-surface-container-lowest p-6 sm:p-10 flex flex-col justify-between"
          >
            <div className="max-w-md w-full mx-auto space-y-6">
              {/* Header Badge */}
              <div className="space-y-2">
                <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-surface-container text-primary font-label-sm text-xs font-semibold">
                  <Lock className="w-3.5 h-3.5" />
                  <span>Protected Portal Access</span>
                </div>
                <h2 className="font-headline-lg text-2xl sm:text-3xl font-bold text-on-surface">
                  {mode === 'login'
                    ? 'Welcome back'
                    : mode === 'register'
                    ? 'Create Senior Account'
                    : 'Reset Access'}
                </h2>
                <p className="font-body-md text-sm text-secondary">
                  {mode === 'login'
                    ? 'Sign in to access your personal wellness space or managed elder account.'
                    : mode === 'register'
                    ? 'Register to start tracking daily wellness, medications, and caregiver sync.'
                    : 'Enter your email or phone to receive a secure login code.'}
                </p>
              </div>

              {/* Mode Switcher Tabs */}
              <div className="flex rounded-xl bg-surface-container p-1 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => {
                    setMode('login');
                    setForgotSubmitted(false);
                  }}
                  className={`flex-1 py-2 rounded-lg transition-all ${
                    mode === 'login' ? 'bg-white text-primary shadow-xs font-bold' : 'text-secondary hover:text-on-surface'
                  }`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMode('register');
                    setForgotSubmitted(false);
                  }}
                  className={`flex-1 py-2 rounded-lg transition-all ${
                    mode === 'register' ? 'bg-white text-primary shadow-xs font-bold' : 'text-secondary hover:text-on-surface'
                  }`}
                >
                  New Account
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMode('forgot');
                    setForgotSubmitted(false);
                  }}
                  className={`flex-1 py-2 rounded-lg transition-all ${
                    mode === 'forgot' ? 'bg-white text-primary shadow-xs font-bold' : 'text-secondary hover:text-on-surface'
                  }`}
                >
                  Help Access
                </button>
              </div>

              {/* Form Body */}
              {mode === 'forgot' && forgotSubmitted ? (
                <div className="p-6 rounded-xl bg-[#EBF4EF] border border-[#3B8664]/30 text-[#126545] space-y-3">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5 text-[#3B8664]" />
                    <h3 className="font-bold text-sm">Reset Verification Sent</h3>
                  </div>
                  <p className="text-xs leading-relaxed">
                    We sent a 6-digit access code to <strong>{identifier}</strong>. You can use it to regain access without losing historical health records.
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setMode('login');
                      setForgotSubmitted(false);
                    }}
                    className="w-full mt-3 min-h-[44px] rounded-lg bg-primary text-white font-semibold text-xs hover:bg-primary-container"
                  >
                    Back to Sign In
                  </button>
                </div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-4">
                  {mode === 'register' && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs font-semibold text-on-surface mb-1">Full Name</label>
                        <input
                          type="text"
                          required
                          value={name}
                          onChange={(e) => setName(e.target.value)}
                          className="w-full h-11 px-3 rounded-lg bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                          placeholder="e.g. Demo User"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-on-surface mb-1">Age & City</label>
                        <div className="flex gap-2">
                          <input
                            type="number"
                            required
                            value={age}
                            onChange={(e) => setAge(Number(e.target.value))}
                            className="w-20 h-11 px-3 rounded-lg bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                            placeholder="68"
                          />
                          <input
                            type="text"
                            required
                            value={city}
                            onChange={(e) => setCity(e.target.value)}
                            className="flex-1 h-11 px-3 rounded-lg bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                            placeholder="New Delhi"
                          />
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Identifier */}
                  <div>
                    <label className="block text-xs font-semibold text-on-surface mb-1">
                      Email address or Mobile number
                    </label>
                    <div className="relative">
                      <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-outline" />
                      <input
                        type="text"
                        required
                        value={identifier}
                        onChange={(e) => setIdentifier(e.target.value)}
                        className="w-full h-12 pl-10 pr-4 rounded-lg bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                        placeholder="e.g. senior@example.com or 00000 00000"
                      />
                    </div>
                  </div>

                  {/* Password if login or register */}
                  {mode !== 'forgot' && (
                    <div>
                      <div className="flex items-center justify-between mb-1">
                        <label className="block text-xs font-semibold text-on-surface">Password</label>
                        {mode === 'login' && (
                          <button
                            type="button"
                            onClick={() => setMode('forgot')}
                            className="text-xs text-primary font-semibold hover:underline"
                          >
                            Forgot?
                          </button>
                        )}
                      </div>
                      <div className="relative">
                        <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-outline" />
                        <input
                          type={showPassword ? 'text' : 'password'}
                          required
                          value={password}
                          onChange={(e) => setPassword(e.target.value)}
                          className="w-full h-12 pl-10 pr-11 rounded-lg bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                          placeholder="Enter your password"
                        />
                        <button
                          type="button"
                          onClick={() => setShowPassword(!showPassword)}
                          className="absolute right-3.5 top-1/2 -translate-y-1/2 text-outline hover:text-on-surface"
                          aria-label={showPassword ? 'Hide password' : 'Show password'}
                        >
                          {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                        </button>
                      </div>
                    </div>
                  )}

                  {mode === 'register' && (
                    <div className="p-3 bg-surface-container-low rounded-xl border border-outline-variant/20 space-y-2">
                      <span className="text-[11px] font-bold text-secondary uppercase tracking-wider block">
                        Family / Caregiver Connection
                      </span>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        <input
                          type="text"
                          value={caregiverName}
                          onChange={(e) => setCaregiverName(e.target.value)}
                          placeholder="Caregiver Name (e.g. Caregiver)"
                          className="h-10 px-3 rounded-lg bg-white border border-outline-variant/30 text-xs"
                        />
                        <input
                          type="text"
                          value={caregiverPhone}
                          onChange={(e) => setCaregiverPhone(e.target.value)}
                          placeholder="Caregiver Phone"
                          className="h-10 px-3 rounded-lg bg-white border border-outline-variant/30 text-xs"
                        />
                      </div>
                    </div>
                  )}

                  {mode === 'login' && (
                    <div className="flex items-center justify-between text-xs pt-1">
                      <label className="flex items-center gap-2 cursor-pointer text-secondary">
                        <input
                          type="checkbox"
                          checked={rememberMe}
                          onChange={(e) => setRememberMe(e.target.checked)}
                          className="w-4 h-4 rounded text-primary focus:ring-primary"
                        />
                        <span>Remember this device</span>
                      </label>
                      <span className="text-secondary">Demo Mode: Preset Credentials</span>
                    </div>
                  )}

                  {/* Submit Button */}
                  <button
                    type="submit"
                    disabled={isLoading}
                    className="w-full min-h-[48px] rounded-xl bg-primary hover:bg-primary-container text-white font-semibold text-sm transition-all flex items-center justify-center gap-2 shadow-sm mt-3"
                  >
                    <span>
                      {isLoading
                        ? 'Authenticating...'
                        : mode === 'login'
                        ? 'Sign In to Portal'
                        : mode === 'register'
                        ? 'Complete Registration'
                        : 'Send Reset Link'}
                    </span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </form>
              )}

              {/* Development Mode Notice */}
              <div className="p-3 rounded-xl bg-surface-container border border-outline-variant/30 text-center">
                <span className="text-[11px] text-secondary font-medium block">
                  Senior Sathi v2.4 • Client Demo Architecture
                </span>
                <span className="text-[10px] text-outline block mt-0.5">
                  Preloaded with Demo User profile & verified clinical health records.
                </span>
              </div>
            </div>

            <div className="text-center text-xs text-secondary mt-6">
              Need assistance? Call Care Coordinator Helpline: <strong>1800-SENIOR-CARE</strong>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};

