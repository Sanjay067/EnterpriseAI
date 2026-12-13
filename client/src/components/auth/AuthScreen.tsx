import React, { useState, useEffect } from 'react';
import { ToastItem } from '../../types';
import { ToastContainer } from '../common/ToastContainer';
import { useTheme } from '../../theme/ThemeContext';

interface AuthScreenProps {
  authOrgs: Array<{ org_id: string; name: string }>;
  authRoles: Array<{ role_id: string; name: string }>;
  onOrgChange: (orgId: string) => void;
  authError: string | null;
  setAuthError: (err: string | null) => void;
  authLoading: boolean;
  onLogin: (credentials: { email: string; password: string; role_key?: string }) => void;
  onSignup: (data: {
    org_id?: string;
    org_name?: string;
    role_id?: string;
    email: string;
    password: string;
    role_key?: string;
    is_admin?: boolean;
  }) => void;
  toasts: ToastItem[];
}

export const AuthScreen: React.FC<AuthScreenProps> = ({
  authOrgs,
  authRoles,
  onOrgChange,
  authError,
  setAuthError,
  authLoading,
  onLogin,
  onSignup,
  toasts,
}) => {
  const { resolvedTheme, toggleTheme } = useTheme();
  const [authTab, setAuthTab] = useState<'login' | 'signup'>('login');
  const [showPassword, setShowPassword] = useState(false);

  // Login Form State
  const [loginEmail, setLoginEmail] = useState('admin@novavita.bio');
  const [loginPassword, setLoginPassword] = useState('password');
  const [loginRoleKey, setLoginRoleKey] = useState('');

  // Signup State
  const [signupOrgId, setSignupOrgId] = useState('');
  const [signupRoleId, setSignupRoleId] = useState('');
  const [signupEmail, setSignupEmail] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [signupRoleKey, setSignupRoleKey] = useState('');

  useEffect(() => {
    if (authOrgs.length > 0 && !signupOrgId) {
      setSignupOrgId(authOrgs[0].org_id);
      onOrgChange(authOrgs[0].org_id);
    }
  }, [authOrgs, signupOrgId, onOrgChange]);

  useEffect(() => {
    if (authRoles.length > 0) {
      const exists = authRoles.some((r) => r.role_id === signupRoleId);
      if (!exists) {
        setSignupRoleId(authRoles[0].role_id);
      }
    }
  }, [authRoles, signupRoleId]);

  const handleLoginSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    onLogin({
      email: loginEmail,
      password: loginPassword,
      role_key: loginRoleKey.trim() || undefined,
    });
  };

  const handleSignupSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    onSignup({
      org_id: signupOrgId,
      role_id: signupRoleId,
      email: signupEmail,
      password: signupPassword,
      role_key: signupRoleKey.trim() || undefined,
      is_admin: false,
    });
  };

  return (
    <div className="bg-surface font-body-md text-on-surface min-h-screen antialiased flex items-center justify-center p-4 md:p-8">
      <ToastContainer toasts={toasts} />

      <main className="w-full max-w-5xl bg-surface-container-lowest border border-outline-variant rounded-2xl shadow-[0_4px_24px_rgba(23,48,79,0.08)] dark:shadow-[0_4px_24px_rgba(0,0,0,0.5)] overflow-hidden">
        <div className="w-full min-h-[640px] flex flex-col md:flex-row">
          {/* Left Column: GxP Enclave Context (High Contrast Corporate Enclave) */}
          <div className="w-full md:w-5/12 bg-[#17304f] dark:bg-[#0b111e] text-white p-8 md:p-10 flex flex-col justify-between relative border-b md:border-b-0 md:border-r border-white/10 dark:border-[#1e293b]">
            <div className="flex flex-col gap-7">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-teal-500/20 border border-teal-500/40 flex items-center justify-center text-teal-400 shadow-sm">
                    <span className="material-symbols-outlined text-[24px]">lock</span>
                  </div>
                  <div>
                    <h2 className="font-headline-lg text-lg sm:text-xl text-white tracking-tight font-bold leading-tight">
                      Governed Memory
                    </h2>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={toggleTheme}
                  title={resolvedTheme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
                  className="w-8 h-8 rounded-lg bg-white/10 hover:bg-white/20 flex items-center justify-center text-white transition-colors cursor-pointer"
                >
                  <span className="material-symbols-outlined text-[17px]">
                    {resolvedTheme === 'dark' ? 'light_mode' : 'dark_mode'}
                  </span>
                </button>
              </div>

              <div className="flex flex-col gap-3">
                <p className="font-headline-md text-base sm:text-lg text-slate-100 leading-snug font-semibold">
                  Every answer comes only from knowledge you are allowed to see.
                </p>
                <p className="font-body-sm text-xs text-slate-300 leading-relaxed">
                  Enterprise-grade governed memory and multi-agent retrieval. Strict role boundaries, verified evidence citations, and tamper-evident auditability for your organization.
                </p>
              </div>

              <div className="flex flex-wrap gap-2.5 pt-1">
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-800/80 border border-slate-700/80 text-slate-200 text-xs font-medium">
                  <span className="material-symbols-outlined text-[15px] text-teal-400">shield</span>
                  Enterprise Compliance
                </span>
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-800/80 border border-slate-700/80 text-slate-200 text-xs font-medium">
                  <span className="material-symbols-outlined text-[15px] text-teal-400">verified</span>
                  Evidence-Grounded AI
                </span>
              </div>
            </div>

            <div className="pt-6 flex flex-col gap-2.5 border-t border-white/10 mt-8">
              <div className="text-xs text-slate-400">
                Organization: <span className="text-teal-300 font-semibold">Novavita BioPharma Inc.</span>
              </div>
            </div>
          </div>

          {/* Right Column: Authentication Form */}
          <div className="w-full md:w-7/12 bg-surface-container-lowest p-8 md:p-12 flex flex-col justify-between">
            <div className="w-full max-w-md mx-auto my-auto flex flex-col gap-5">
              <div className="flex items-center justify-between border-b border-outline-variant/60 pb-3">
                <div>
                  <h1 className="font-headline-xl text-xl sm:text-2xl text-on-surface font-bold tracking-tight">
                    {authTab === 'login' ? 'Sign in to your account' : 'Join Organization'}
                  </h1>
                  <p className="font-body-sm text-xs text-on-surface-variant mt-1">
                    {authTab === 'login'
                      ? 'Authenticate using your corporate Single Sign-On or account credentials.'
                      : 'Request access to join an active organization workspace.'}
                  </p>
                </div>
              </div>

              {/* Tab Selector */}
              <div className="flex rounded-xl bg-surface-container-low p-1 border border-outline-variant/50">
                <button
                  type="button"
                  onClick={() => {
                    setAuthTab('login');
                    setAuthError(null);
                  }}
                  className={`flex-1 py-2 rounded-lg text-xs font-medium transition-all ${authTab === 'login'
                    ? 'bg-secondary text-white dark:bg-teal-500 dark:text-slate-950 font-semibold shadow-sm'
                    : 'text-on-surface-variant hover:text-on-surface'
                    }`}
                >
                  Corporate Sign In
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setAuthTab('signup');
                    setAuthError(null);
                  }}
                  className={`flex-1 py-2 rounded-lg text-xs font-medium transition-all ${authTab === 'signup'
                    ? 'bg-secondary text-white dark:bg-teal-500 dark:text-slate-950 font-semibold shadow-sm'
                    : 'text-on-surface-variant hover:text-on-surface'
                    }`}
                >
                  Join Organization
                </button>
              </div>

              {/* Login Form */}
              {authTab === 'login' ? (
                <form onSubmit={handleLoginSubmit} className="flex flex-col gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label className="font-label-md text-xs font-semibold text-on-surface" htmlFor="login-email">
                      Work Email Address
                    </label>
                    <div className="relative flex items-center">
                      <span className="material-symbols-outlined absolute left-3.5 text-outline text-[18px] pointer-events-none">
                        mail
                      </span>
                      <input
                        id="login-email"
                        type="email"
                        required
                        value={loginEmail}
                        onChange={(e) => setLoginEmail(e.target.value)}
                        placeholder="user@novavita.bio"
                        className="w-full h-11 pl-10 pr-3.5 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs focus:outline-none focus:border-secondary transition-colors shadow-sm"
                      />
                    </div>
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <div className="flex items-center justify-between">
                      <label className="font-label-md text-xs font-semibold text-on-surface" htmlFor="login-password">
                        Account Password
                      </label>
                    </div>
                    <div className="relative flex items-center">
                      <span className="material-symbols-outlined absolute left-3.5 text-outline text-[18px] pointer-events-none">
                        lock
                      </span>
                      <input
                        id="login-password"
                        type={showPassword ? 'text' : 'password'}
                        required
                        value={loginPassword}
                        onChange={(e) => setLoginPassword(e.target.value)}
                        placeholder="••••••••••••"
                        className="w-full h-11 pl-10 pr-10 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs focus:outline-none focus:border-secondary transition-colors shadow-sm"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 text-outline hover:text-on-surface transition-colors cursor-pointer"
                      >
                        <span className="material-symbols-outlined text-[18px]">
                          {showPassword ? 'visibility_off' : 'visibility'}
                        </span>
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <div className="flex items-center justify-between">
                      <label className="font-label-md text-xs font-semibold text-on-surface" htmlFor="login-role-key">
                        Role Access Key <span className="text-outline font-normal">(Optional)</span>
                      </label>
                    </div>
                    <div className="relative flex items-center">
                      <span className="material-symbols-outlined absolute left-3.5 text-outline text-[18px] pointer-events-none">
                        key
                      </span>
                      <input
                        id="login-role-key"
                        type="text"
                        value={loginRoleKey}
                        onChange={(e) => setLoginRoleKey(e.target.value)}
                        placeholder="e.g. NOVA-QUALITY-DIR-0091"
                        className="w-full h-11 pl-10 pr-3.5 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-mono text-xs focus:outline-none focus:border-secondary transition-colors shadow-sm"
                      />
                    </div>
                  </div>

                  {authError && (
                    <div className="flex items-center gap-2 p-3 rounded-xl bg-error-container/40 border border-error/30 text-error text-xs">
                      <span className="material-symbols-outlined text-[18px] flex-shrink-0">error</span>
                      <span className="font-medium">{authError}</span>
                    </div>
                  )}

                  <div className="flex flex-col gap-2.5 pt-2">
                    <button
                      type="submit"
                      disabled={authLoading}
                      className="w-full h-11 rounded-xl bg-secondary hover:bg-secondary/90 dark:bg-teal-500 dark:hover:bg-teal-400 text-white dark:text-slate-950 font-semibold text-xs transition-all flex items-center justify-center gap-2 shadow-sm active:opacity-90 disabled:opacity-50 cursor-pointer"
                    >
                      {authLoading ? (
                        <>
                          <span className="material-symbols-outlined animate-spin text-[18px]">progress_activity</span>
                          <span>Verifying Credentials...</span>
                        </>
                      ) : (
                        <>
                          <span>Sign In</span>
                          <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
                        </>
                      )}
                    </button>

                    <button
                      type="button"
                      onClick={() => {
                        setLoginEmail('admin@novavita.bio');
                        setLoginPassword('password');
                        setLoginRoleKey('');
                      }}
                      className="w-full h-10 rounded-xl border border-outline-variant bg-surface-container-low hover:bg-surface-container text-on-surface text-xs font-medium font-mono transition-colors flex items-center justify-center gap-2 shadow-sm"
                    >
                      <span className="material-symbols-outlined text-[16px] text-secondary">badge</span>
                      <span>Demo Quick-Fill: BioPharma Admin</span>
                    </button>
                  </div>
                </form>
              ) : (
                /* Registration Form */
                <form onSubmit={handleSignupSubmit} className="flex flex-col gap-4">
                  {authOrgs.length > 0 && (
                    <div className="flex flex-col gap-1.5">
                      <label className="font-label-md text-xs font-semibold text-on-surface">Target Organization</label>
                      <select
                        value={signupOrgId}
                        onChange={(e) => {
                          setSignupOrgId(e.target.value);
                          onOrgChange(e.target.value);
                        }}
                        className="w-full h-11 px-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary shadow-sm"
                      >
                        {authOrgs.map((org) => (
                          <option key={org.org_id} value={org.org_id}>
                            {org.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}

                  <div className="flex flex-col gap-1.5">
                    <label className="font-label-md text-xs font-semibold text-on-surface">Work Email Address</label>
                    <input
                      type="email"
                      required
                      value={signupEmail}
                      onChange={(e) => setSignupEmail(e.target.value)}
                      placeholder="scientist@novavita.bio"
                      className="w-full h-11 px-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary shadow-sm"
                    />
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <label className="font-label-md text-xs font-semibold text-on-surface">Password</label>
                    <input
                      type="password"
                      required
                      value={signupPassword}
                      onChange={(e) => setSignupPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="w-full h-11 px-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary shadow-sm"
                    />
                  </div>

                  {authRoles.length > 0 && (
                    <div className="flex flex-col gap-1.5">
                      <label className="font-label-md text-xs font-semibold text-on-surface">Initial Requested Role</label>
                      <select
                        value={signupRoleId}
                        onChange={(e) => setSignupRoleId(e.target.value)}
                        className="w-full h-11 px-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary shadow-sm"
                      >
                        {authRoles.map((r) => (
                          <option key={r.role_id} value={r.role_id}>
                            {r.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}

                  <div className="flex flex-col gap-1.5">
                    <label className="font-label-md text-xs font-semibold text-on-surface">
                      Role Access Key <span className="text-outline font-normal">(Provided by Administrator)</span>
                    </label>
                    <input
                      type="text"
                      value={signupRoleKey}
                      onChange={(e) => setSignupRoleKey(e.target.value)}
                      placeholder="e.g. NOVA-REGULATORY-SEC-1088"
                      className="w-full h-11 px-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-mono text-xs focus:outline-none focus:border-secondary shadow-sm"
                    />
                  </div>

                  {authError && (
                    <div className="flex items-center gap-2 p-3 rounded-xl bg-error-container/40 border border-error/30 text-error text-xs font-medium">
                      <span className="material-symbols-outlined text-[18px]">error</span>
                      <span>{authError}</span>
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={authLoading}
                    className="w-full h-11 rounded-xl bg-secondary hover:bg-secondary/90 dark:bg-teal-500 dark:hover:bg-teal-400 text-white dark:text-slate-950 font-semibold text-xs transition-all flex items-center justify-center gap-2 shadow-sm cursor-pointer mt-2"
                  >
                    <span>Request Access</span>
                    <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
                  </button>
                </form>
              )}

              {/* Compliance Ledger Notice */}
              <div className="p-3.5 rounded-xl bg-surface-container-low flex items-start gap-3 border border-outline-variant/40 mt-1">
                <span className="material-symbols-outlined text-[18px] text-secondary mt-0.5 flex-shrink-0">
                  security
                </span>
                <p className="text-xs text-on-surface-variant leading-relaxed">
                  Secure Enterprise Workspace: All access sessions, knowledge retrievals, and document approvals are cryptographically logged in the organization audit ledger.
                </p>
              </div>
            </div>

            {/* Sub-footer */}
            <div className="mt-8 pt-4 border-t border-outline-variant/40 flex items-center justify-between text-xs text-on-surface-variant">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-secondary flex-shrink-0 animate-pulse"></span>
                <span>Novavita BioPharma Workspace</span>
              </div>
              <span className="text-outline">Enterprise Release</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};
