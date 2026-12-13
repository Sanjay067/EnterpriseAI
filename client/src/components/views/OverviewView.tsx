import React from 'react';
import { KBData, PendingApprovalItem, AuditEventItem, AuditVerifyStatus, UserProfile } from '../../types';
import { Button } from '../ui/Button';

interface OverviewViewProps {
  kbs: KBData[];
  selectedUser: UserProfile | null;
  totalEntries: number;
  approvals: PendingApprovalItem[];
  auditEvents: AuditEventItem[];
  verifyStatus: AuditVerifyStatus | null;
  searchQuery: string;
  onOpenCreateKB: () => void;
  onNavigateToAudit: () => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  kbs,
  selectedUser,
  totalEntries,
  approvals,
  auditEvents,
  verifyStatus,
  searchQuery,
  onOpenCreateKB,
  onNavigateToAudit,
}) => {
  const complianceControls = [
    { title: 'Organization Enclave', desc: 'Strict perimeter protection across workspace data', status: 'ENFORCED' },
    { title: 'Access Pre-Authorization', desc: 'Permissions verified prior to any document retrieval', status: 'ENFORCED' },
    { title: 'Tamper-Evident Ledger', desc: 'Cryptographically sealed audit trail on all actions', status: 'VALIDATED' },
    { title: 'Integrity Verification', desc: 'Real-time validation against unauthorized modification', status: 'ACTIVE' },
    { title: 'Segregation of Duties', desc: 'Independent four-eyes reviewer required for approvals', status: 'ENFORCED' },
    { title: 'Electronic Signatures', desc: 'Secure password re-authentication on operational release', status: 'ENFORCED' },
    { title: 'Document Version Lineage', desc: 'Complete historical tracking and revision diffs', status: 'ACTIVE' },
    { title: 'Repository Boundaries', desc: 'Default-deny scoping across departmental knowledge', status: 'ENFORCED' },
  ];

  return (
    <div className="flex flex-col gap-6 w-full max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-outline-variant/60">
        <div className="flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[24px]">dashboard</span>
            <h1 className="font-headline-xl text-headline-xl text-on-surface font-semibold tracking-tight">
              Workspace Overview
            </h1>
          </div>
          <p className="font-body-sm text-body-sm text-on-surface-variant">
            Compliance telemetry and knowledge operations for {selectedUser?.org_name || 'Novavita BioPharma Inc.'}
          </p>
        </div>

        <Button variant="primary" icon="add" onClick={onOpenCreateKB}>
          Create Repository
        </Button>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl border border-outline-variant bg-surface-container-lowest flex flex-col justify-between gap-3 shadow-sm">
          <div className="flex items-center justify-between text-on-surface-variant">
            <span className="text-xs uppercase font-medium">Repositories</span>
            <span className="material-symbols-outlined text-secondary text-[20px]">folder_special</span>
          </div>
          <div>
            <div className="font-headline-xl text-2xl sm:text-3xl font-bold text-on-surface leading-tight">
              {kbs.length}
            </div>
            <span className="text-xs text-on-surface-variant">Active Knowledge Bases</span>
          </div>
          <div className="pt-2 border-t border-outline-variant/40 flex items-center gap-1.5 text-xs text-teal-600 dark:text-teal-400 font-medium">
            <span className="w-1.5 h-1.5 rounded-full bg-teal-500"></span>
            <span>All Repositories Online</span>
          </div>
        </div>

        <div className="p-5 rounded-2xl border border-outline-variant bg-surface-container-lowest flex flex-col justify-between gap-3 shadow-sm">
          <div className="flex items-center justify-between text-on-surface-variant">
            <span className="text-xs uppercase font-medium">Total Knowledge Items</span>
            <span className="material-symbols-outlined text-secondary text-[20px]">layers</span>
          </div>
          <div>
            <div className="font-headline-xl text-2xl sm:text-3xl font-bold text-on-surface leading-tight">
              {totalEntries.toLocaleString()}
            </div>
            <span className="text-xs text-on-surface-variant">Documents, records &amp; logs</span>
          </div>
          <div className="pt-2 border-t border-outline-variant/40 text-xs text-on-surface-variant">
            Grounded across {kbs.length} repositories
          </div>
        </div>

        <div className="p-5 rounded-2xl border border-outline-variant bg-surface-container-lowest flex flex-col justify-between gap-3 shadow-sm">
          <div className="flex items-center justify-between text-on-surface-variant">
            <span className="text-xs uppercase font-medium">Pending Approvals</span>
            <span className="material-symbols-outlined text-amber-500 text-[20px]">verified</span>
          </div>
          <div>
            <div className="font-headline-xl text-2xl sm:text-3xl font-bold text-on-surface leading-tight">
              {approvals.length}
            </div>
            <span className="text-xs text-on-surface-variant">Awaiting reviewer sign-off</span>
          </div>
          <div className="pt-2 border-t border-outline-variant/40 text-xs">
            {approvals.length > 0 ? (
              <span className="text-amber-600 dark:text-amber-400 font-medium">Independent review needed</span>
            ) : (
              <span className="text-teal-600 dark:text-teal-400 font-medium">All queues up to date</span>
            )}
          </div>
        </div>

        <div className="p-5 rounded-2xl border border-outline-variant bg-surface-container-lowest flex flex-col justify-between gap-3 shadow-sm">
          <div className="flex items-center justify-between text-on-surface-variant">
            <span className="text-xs uppercase font-medium">Audit Trail</span>
            <span className="material-symbols-outlined text-secondary text-[20px]">enhanced_encryption</span>
          </div>
          <div>
            <div className="font-headline-xl text-2xl sm:text-3xl font-bold text-on-surface leading-tight">
              {auditEvents.length}
            </div>
            <span className="text-xs text-on-surface-variant">Sealed regulatory records</span>
          </div>
          <div className="pt-2 border-t border-outline-variant/40 flex items-center justify-between text-xs">
            <span className={verifyStatus?.valid !== false ? 'text-teal-600 dark:text-teal-400 font-medium' : 'text-error font-medium'}>
              {verifyStatus?.valid !== false ? 'Integrity Validated' : 'Verify Ledger'}
            </span>
            <button
              onClick={onNavigateToAudit}
              className="text-teal-600 dark:text-teal-400 hover:underline font-medium text-xs cursor-pointer"
            >
              View Log &rarr;
            </button>
          </div>
        </div>
      </div>

      {/* Governance & Compliance Controls (Abstracted, Business Friendly) */}
      <div className="rounded-2xl border border-outline-variant bg-surface-container-lowest p-5 flex flex-col gap-4 shadow-sm">
        <div className="flex items-center justify-between border-b border-outline-variant/40 pb-3">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[20px]">shield</span>
            <h2 className="font-headline-md text-base text-on-surface font-semibold">
              Governance &amp; Compliance Controls
            </h2>
          </div>
          <span className="text-xs text-teal-600 dark:text-teal-400 font-medium">
            Active Governance Controls
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {complianceControls.map((c, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded-xl border border-outline-variant/60 bg-surface-container-low flex flex-col gap-1 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-on-surface">{c.title}</span>
                <span className="text-[10px] px-2 py-0.5 rounded-full font-medium bg-teal-500/15 text-teal-700 dark:text-teal-300">
                  {c.status}
                </span>
              </div>
              <span className="text-on-surface-variant text-[11px] leading-relaxed mt-1">{c.desc}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Activity Stream */}
      <div className="rounded-2xl border border-outline-variant bg-surface-container-lowest p-5 flex flex-col gap-4 shadow-sm">
        <div className="flex items-center justify-between border-b border-outline-variant/40 pb-3">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[20px]">history</span>
            <h2 className="font-headline-md text-base text-on-surface font-semibold">
              Recent Activity &amp; Audit Events
            </h2>
          </div>
          <button
            onClick={onNavigateToAudit}
            className="text-xs text-secondary font-medium hover:underline flex items-center gap-1 cursor-pointer"
          >
            <span>View Full Audit Log</span>
            <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-outline-variant text-[11px] uppercase text-on-surface-variant font-medium">
                <th className="py-2.5 px-3">Event #</th>
                <th className="py-2.5 px-3">Action</th>
                <th className="py-2.5 px-3">Actor</th>
                <th className="py-2.5 px-3">Time</th>
                <th className="py-2.5 px-3 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-outline-variant/60 font-body-sm">
              {auditEvents
                .filter(
                  (ev) =>
                    !searchQuery ||
                    ev.action.toLowerCase().includes(searchQuery.toLowerCase()) ||
                    (ev.actor_email && ev.actor_email.toLowerCase().includes(searchQuery.toLowerCase()))
                )
                .slice(0, 5)
                .map((ev) => (
                <tr key={ev.seq} className="hover:bg-surface-container-low/60">
                  <td className="py-2.5 px-3 font-medium">#{ev.seq}</td>
                  <td className="py-2.5 px-3 text-on-surface font-medium">{ev.action}</td>
                  <td className="py-2.5 px-3 text-on-surface-variant">{ev.actor_email || 'System'}</td>
                  <td className="py-2.5 px-3 text-on-surface-variant">{new Date(ev.ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</td>
                  <td className="py-2.5 px-3 text-right">
                    <span
                      className={`inline-flex px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                        ev.outcome === 'ALLOW' ? 'bg-teal-500/15 text-teal-700 dark:text-teal-300' : 'bg-red-500/15 text-red-600'
                      }`}
                    >
                      {ev.outcome === 'ALLOW' ? 'Completed' : 'Blocked'}
                    </span>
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
