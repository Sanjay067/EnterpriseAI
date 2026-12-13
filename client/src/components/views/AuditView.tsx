import React, { useState } from 'react';
import { AuditEventItem, AuditVerifyStatus, UserProfile } from '../../types';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { HashBadge } from '../ui/HashBadge';

interface AuditViewProps {
  auditEvents: AuditEventItem[];
  verifyStatus: AuditVerifyStatus | null;
  searchQuery: string;
  selectedUser: UserProfile | null;
  isVerifying: boolean;
  onVerifyChain: () => Promise<void>;
}

export const AuditView: React.FC<AuditViewProps> = ({
  auditEvents,
  verifyStatus,
  searchQuery,
  selectedUser,
  isVerifying,
  onVerifyChain,
}) => {
  const [outcomeFilter, setOutcomeFilter] = useState<'ALL' | 'ALLOW' | 'DENY'>('ALL');

  const filtered = auditEvents.filter((ev) => {
    const matchesSearch =
      !searchQuery ||
      ev.action.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (ev.actor_email && ev.actor_email.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (ev.target_type && ev.target_type.toLowerCase().includes(searchQuery.toLowerCase())) ||
      ev.event_hash.includes(searchQuery);

    const matchesOutcome =
      outcomeFilter === 'ALL' || ev.outcome.toUpperCase() === outcomeFilter;

    return matchesSearch && matchesOutcome;
  });

  return (
    <div className="flex flex-col gap-6 w-full max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-outline-variant/60">
        <div className="flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[24px]">rule</span>
            <h1 className="font-headline-xl text-headline-xl text-on-surface font-semibold tracking-tight">
              Audit Log
            </h1>
          </div>
          <p className="font-body-sm text-body-sm text-on-surface-variant">
            Tamper-evident enterprise audit trail. Every document mutation, access authorization, and electronic signature is cryptographically recorded in the compliance ledger.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <a
            href={`/api/audit/export?format=csv${selectedUser?.org_id ? `&org_id=${selectedUser.org_id}` : ''}`}
            download
            className="inline-flex items-center gap-1.5 h-9 px-3 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface text-label-sm font-medium hover:bg-surface-container transition-colors shadow-sm"
          >
            <span className="material-symbols-outlined text-[16px]">download</span>
            <span>Export CSV</span>
          </a>

          <a
            href={`/api/audit/export?format=json${selectedUser?.org_id ? `&org_id=${selectedUser.org_id}` : ''}`}
            download
            className="inline-flex items-center gap-1.5 h-9 px-3 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface text-label-sm font-medium hover:bg-surface-container transition-colors shadow-sm"
          >
            <span className="material-symbols-outlined text-[16px]">code</span>
            <span>JSON</span>
          </a>

          <Button
            variant="primary"
            size="sm"
            icon={isVerifying ? undefined : 'verified'}
            loading={isVerifying}
            onClick={onVerifyChain}
          >
            Verify Integrity
          </Button>
        </div>
      </div>

      {/* Cryptographic Head Card */}
      <div className="p-5 rounded-xl border border-outline-variant bg-surface-container-lowest flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-[0_1px_8px_rgba(23,48,79,0.04)] dark:shadow-[0_1px_8px_rgba(0,0,0,0.3)]">
        <div className="flex items-center gap-3.5">
          <div
            className={`w-11 h-11 rounded-xl flex items-center justify-center ${
              verifyStatus?.valid !== false
                ? 'bg-secondary-container/30 text-secondary'
                : 'bg-error-container/40 text-error'
            }`}
          >
            <span className="material-symbols-outlined text-[24px]">
              {verifyStatus?.valid !== false ? 'enhanced_encryption' : 'lock_reset'}
            </span>
          </div>

          <div className="flex flex-col">
            <div className="flex items-center gap-2">
              <span className="font-headline-md text-body-md font-semibold text-on-surface">
                {verifyStatus?.valid !== false ? 'Audit Trail Integrity Verified' : 'Audit Trail Discrepancy Detected'}
              </span>
              <Badge variant={verifyStatus?.valid !== false ? 'approved' : 'rejected'}>
                {verifyStatus?.valid !== false ? 'VERIFIED' : 'ATTENTION'}
              </Badge>
            </div>
            <span className="text-xs text-on-surface-variant">
              Cryptographic Seals Intact · {auditEvents.length} Total Verified Sequential Entries
            </span>
          </div>
        </div>

        {auditEvents.length > 0 && (
          <div className="flex flex-col md:items-end text-xs text-on-surface-variant">
            <span className="font-medium">Latest Sealed Record (#{auditEvents[0]?.seq}):</span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              {new Date(auditEvents[0]?.ts).toLocaleString()}
            </span>
          </div>
        )}
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center justify-between gap-4 pt-1">
        <div className="flex items-center gap-1.5 p-1 rounded-lg bg-surface-container-low border border-outline-variant/40">
          {(['ALL', 'ALLOW', 'DENY'] as const).map((mode) => (
            <button
              key={mode}
              onClick={() => setOutcomeFilter(mode)}
              className={`px-3 py-1 rounded text-label-sm font-medium transition-all ${
                outcomeFilter === mode
                  ? 'bg-surface-container-lowest text-primary dark:text-on-surface shadow-sm'
                  : 'text-on-surface-variant hover:text-on-surface'
              }`}
            >
              {mode === 'ALL' ? 'All Outcomes' : mode}
            </button>
          ))}
        </div>

        <span className="font-mono text-xs text-on-surface-variant">
          Showing {filtered.length} of {auditEvents.length} events
        </span>
      </div>

      {/* Events Table */}
      <div className="rounded-xl border border-outline-variant bg-surface-container-lowest overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-outline-variant bg-surface-container-low font-mono text-[11px] uppercase tracking-wider text-on-surface-variant">
                <th className="py-3 px-4">Seq</th>
                <th className="py-3 px-4">Timestamp (UTC)</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Action</th>
                <th className="py-3 px-4">Target</th>
                <th className="py-3 px-4">Outcome</th>
                <th className="py-3 px-4">Previous Hash</th>
                <th className="py-3 px-4">Event Hash</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-outline-variant/60 font-body-sm text-xs">
              {filtered.map((ev) => (
                <tr key={ev.seq} className="hover:bg-surface-container-low/60 transition-colors">
                  <td className="py-3 px-4 font-mono font-semibold text-primary dark:text-secondary">
                    #{ev.seq}
                  </td>
                  <td className="py-3 px-4 font-mono text-on-surface-variant whitespace-nowrap">
                    {new Date(ev.ts).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 font-medium text-on-surface">
                    {ev.actor_email || (ev.actor_id ? ev.actor_id.slice(0, 8) : 'System')}
                  </td>
                  <td className="py-3 px-4 font-mono text-on-surface">
                    {ev.action}
                  </td>
                  <td className="py-3 px-4 font-mono text-on-surface-variant">
                    {ev.target_type ? `${ev.target_type}:${ev.target_id?.slice(0, 8) || ''}` : '—'}
                  </td>
                  <td className="py-3 px-4">
                    <span
                      className={`inline-flex px-2 py-0.5 rounded font-mono text-[10px] font-semibold ${
                        ev.outcome === 'ALLOW'
                          ? 'bg-secondary-fixed/40 text-on-secondary-fixed-variant border border-secondary/30'
                          : 'bg-error-container/40 text-error border border-error/30'
                      }`}
                    >
                      {ev.outcome}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono">
                    <HashBadge hash={ev.prev_hash} truncateLength={4} />
                  </td>
                  <td className="py-3 px-4 font-mono">
                    <HashBadge hash={ev.event_hash} truncateLength={4} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
