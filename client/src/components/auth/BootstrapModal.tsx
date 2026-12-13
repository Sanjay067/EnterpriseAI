import React from 'react';
import { ShieldCheck, AlertTriangle, RefreshCw, Lock } from 'lucide-react';
import { ToastItem } from '../../types';
import { ToastContainer } from '../common/ToastContainer';

interface BootstrapModalProps {
  bootOrgName: string;
  setBootOrgName: (val: string) => void;
  bootAdminEmail: string;
  setBootAdminEmail: (val: string) => void;
  bootAdminPassword: string;
  setBootAdminPassword: (val: string) => void;
  bootLoading: boolean;
  bootError: string | null;
  onBootstrap: (e: React.FormEvent) => void;
  toasts: ToastItem[];
}

export const BootstrapModal: React.FC<BootstrapModalProps> = ({
  bootOrgName,
  setBootOrgName,
  bootAdminEmail,
  setBootAdminEmail,
  bootAdminPassword,
  setBootAdminPassword,
  bootLoading,
  bootError,
  onBootstrap,
  toasts,
}) => {
  return (
    <div className="auth-backdrop">
      <div className="auth-card" style={{ maxWidth: '520px' }}>
        <div className="auth-header">
          <div className="auth-logo">
            <div className="auth-logo__mark">KB</div>
            <div className="auth-logo__txt">GovRAG</div>
          </div>
          <div className="auth-subtitle">
            Enterprise First-Run Setup &amp; Governance Enclave Initialization
          </div>
        </div>

        <div
          style={{
            background: 'var(--surface-2)',
            border: '1px solid var(--border)',
            borderRadius: '10px',
            padding: '14px',
            marginBottom: '20px',
            fontSize: '12.5px',
            color: 'var(--text-dim)',
            lineHeight: 1.5,
          }}
        >
          <div
            style={{
              fontWeight: 600,
              color: 'var(--text)',
              marginBottom: '4px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <ShieldCheck size={16} color="var(--primary)" />
            <span>Day-0 Enclave Bootstrap</span>
          </div>
          Initialize your regulated workspace. This provisions your primary organization, deploys the
          3-plane storage architecture, and cryptographically mints your master administrator role key.
        </div>

        {bootError && (
          <div className="auth-error-box" style={{ marginBottom: '16px' }}>
            <AlertTriangle size={15} />
            <span>{bootError}</span>
          </div>
        )}

        <form className="auth-form" onSubmit={onBootstrap}>
          <div className="auth-field">
            <label>Enterprise Organization Name</label>
            <input
              type="text"
              className="auth-input"
              placeholder="e.g. Novis Biotherapeutics or Astraea Financial"
              value={bootOrgName}
              onChange={e => setBootOrgName(e.target.value)}
              required
            />
          </div>

          <div className="auth-field">
            <label>Chief Governance / Root Administrator Email</label>
            <input
              type="email"
              className="auth-input"
              placeholder="admin@organization.com"
              value={bootAdminEmail}
              onChange={e => setBootAdminEmail(e.target.value)}
              required
            />
          </div>

          <div className="auth-field">
            <label>Administrator Master Password</label>
            <input
              type="password"
              className="auth-input"
              placeholder="••••••••"
              value={bootAdminPassword}
              onChange={e => setBootAdminPassword(e.target.value)}
              required
            />
          </div>

          <button
            type="submit"
            className="auth-btn-primary"
            disabled={bootLoading}
            style={{ marginTop: '10px' }}
          >
            {bootLoading ? <RefreshCw size={16} className="spin" /> : <ShieldCheck size={16} />}
            {bootLoading ? 'Deploying Enclave…' : 'Deploy Enterprise Enclave & Initialize Console'}
          </button>
        </form>

        <div className="auth-badge-zt">
          <Lock size={14} color="var(--primary)" />
          <span>Cryptographic SHA-256 Ledger &amp; 3-Plane Memory Ready</span>
        </div>
      </div>

      <ToastContainer toasts={toasts} />
    </div>
  );
};
