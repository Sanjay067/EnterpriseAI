import React from 'react';
import { PendingApprovalItem, UserProfile } from '../../types';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { HashBadge } from '../ui/HashBadge';

interface ApprovalsViewProps {
  approvals: PendingApprovalItem[];
  searchQuery: string;
  selectedUser: UserProfile | null;
  approvalActionLoading: string | null;
  approvalError: string | null;
  onOpenSubmitDoc: () => void;
  onOpenEsignModal: (appr: PendingApprovalItem) => void;
  onOpenDiff: (appr: PendingApprovalItem) => void;
  onDecision: (versionId: string, decision: 'approve' | 'reject') => Promise<void>;
}

export const ApprovalsView: React.FC<ApprovalsViewProps> = ({
  approvals,
  searchQuery,
  selectedUser,
  approvalActionLoading,
  approvalError,
  onOpenSubmitDoc,
  onOpenEsignModal,
  onOpenDiff,
  onDecision,
}) => {
  const filtered = approvals.filter(
    (a) =>
      !searchQuery ||
      a.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.kb_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.author_email.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex flex-col gap-6 w-full max-w-6xl mx-auto pb-12">
      {/* View Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-outline-variant/60">
        <div className="flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[24px]">verified</span>
            <h1 className="font-headline-xl text-headline-xl text-on-surface font-semibold tracking-tight">
              Ingestion Approval Review
            </h1>
          </div>
          <p className="font-body-sm text-body-sm text-on-surface-variant">
            Review document proposals requiring independent four-eyes review and verified electronic sign-off.
          </p>
        </div>

        <Button variant="primary" icon="upload_file" onClick={onOpenSubmitDoc}>
          Submit New Version
        </Button>
      </div>

      {approvalError && (
        <div className="flex items-center gap-2.5 p-3.5 rounded-xl bg-error-container/40 border border-error/30 text-error">
          <span className="material-symbols-outlined text-[20px] flex-shrink-0">error</span>
          <div className="font-body-sm text-body-sm font-medium">{approvalError}</div>
        </div>
      )}

      {filtered.length === 0 ? (
        <div className="p-12 rounded-xl border border-dashed border-outline-variant text-center flex flex-col items-center justify-center gap-3 bg-surface-container-low">
          <div className="w-12 h-12 rounded-full bg-secondary-container/40 flex items-center justify-center text-secondary">
            <span className="material-symbols-outlined text-[26px]">task_alt</span>
          </div>
          <h3 className="font-headline-md text-headline-md text-on-surface font-semibold">
            All Approval Queues Clear
          </h3>
          <p className="font-body-sm text-body-sm text-on-surface-variant max-w-md">
            No document versions are currently awaiting review. All documents are approved and active in the workspace.
          </p>
          <Button variant="outline" size="sm" icon="add" onClick={onOpenSubmitDoc}>
            Create Document Proposal
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          {filtered.map((item) => {
            const isAuthor = selectedUser?.user_id === item.author_id;

            return (
              <div
                key={item.version_id}
                className="rounded-xl border border-outline-variant bg-surface-container-lowest p-6 flex flex-col gap-5 shadow-[0_1px_8px_rgba(23,48,79,0.04)] dark:shadow-[0_1px_8px_rgba(0,0,0,0.3)] transition-all"
              >
                {/* Protocol Context Bar */}
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-outline-variant/50">
                  <div className="flex items-center gap-3">
                    <span className="font-headline-md text-[17px] text-on-surface font-semibold">
                      {item.title}
                    </span>
                    <Badge variant="pending">v{item.version_no} Amendment</Badge>
                    <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-surface-container text-on-surface-variant border border-outline-variant/60">
                      KB: {item.kb_name}
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-on-surface-variant">Content Hash:</span>
                    <HashBadge hash={item.content_hash} truncateLength={6} />
                  </div>
                </div>

                {/* Separation of Duties (Four-Eyes Principle) Notification */}
                {isAuthor ? (
                  <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-800 dark:text-amber-200 flex items-center gap-2.5">
                    <span className="material-symbols-outlined text-[18px] text-amber-600 dark:text-amber-400">gavel</span>
                    <div className="font-body-sm text-xs">
                      <strong className="font-semibold">Independent Review Required:</strong> You authored this amendment ({item.author_email}). Under compliance policy (Separation of Duties), changes must be independently reviewed and signed off by another qualified team member.
                    </div>
                  </div>
                ) : (
                  <div className="p-3.5 rounded-xl bg-teal-500/10 border border-teal-500/30 text-teal-800 dark:text-teal-200 flex items-center gap-2.5">
                    <span className="material-symbols-outlined text-[18px] text-teal-600 dark:text-teal-400">verified_user</span>
                    <div className="font-body-sm text-xs">
                      <strong className="font-semibold">Reviewer Clearance:</strong> You are authorized to review and apply your electronic signature to release this amendment.
                    </div>
                  </div>
                )}

                {/* Content Snippet */}
                <div className="flex flex-col gap-1.5">
                  <div className="flex items-center justify-between text-label-sm text-on-surface-variant font-mono">
                    <span>PROPOSED REVISION PREVIEW</span>
                    <span>AUTHOR: {item.author_email}</span>
                  </div>
                  <div className="p-4 rounded-lg bg-surface-container-low border border-outline-variant/60 font-mono text-xs text-on-surface whitespace-pre-wrap leading-relaxed max-h-40 overflow-y-auto">
                    {item.content_snippet}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
                  <Button
                    variant="outline"
                    icon="difference"
                    onClick={() => onOpenDiff(item)}
                  >
                    Compare Document Versions
                  </Button>

                  <div className="flex items-center gap-2">
                    <Button
                      variant="destructive"
                      icon="close"
                      disabled={approvalActionLoading === item.version_id}
                      onClick={() => onDecision(item.version_id, 'reject')}
                    >
                      Reject Submission
                    </Button>

                    <Button
                      variant="primary"
                      icon="draw"
                      disabled={isAuthor || approvalActionLoading === item.version_id}
                      onClick={() => onOpenEsignModal(item)}
                    >
                      Sign with Electronic Signature
                    </Button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
