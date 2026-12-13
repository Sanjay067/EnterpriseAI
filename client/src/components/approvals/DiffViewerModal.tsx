import React from 'react';
import { PendingApprovalItem, UserProfile } from '../../types';
import { Button } from '../ui/Button';
import { HashBadge } from '../ui/HashBadge';

interface DiffViewerModalProps {
  selectedDiffItem: {
    version: PendingApprovalItem;
    base_version?: any;
    isLoading: boolean;
  } | null;
  onClose: () => void;
  selectedUser: UserProfile | null;
  approvalActionLoading: string | null;
  onDecision: (versionId: string, decision: 'approve' | 'reject') => Promise<void>;
}

export const DiffViewerModal: React.FC<DiffViewerModalProps> = ({
  selectedDiffItem,
  onClose,
  selectedUser,
  approvalActionLoading,
  onDecision,
}) => {
  if (!selectedDiffItem) return null;

  const { version, base_version, isLoading } = selectedDiffItem;
  const isAuthor = selectedUser?.user_id === version.author_id;

  const baseContent = base_version?.content || '';
  const newContent = version.content || version.content_snippet || '';

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-5xl rounded-xl border border-outline-variant bg-surface-container-lowest p-6 shadow-2xl flex flex-col gap-4 my-auto max-h-[90vh] overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between border-b border-outline-variant/60 pb-3">
          <div className="flex flex-col gap-1">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-secondary text-[20px]">difference</span>
              <h3 className="font-headline-md text-headline-md text-on-surface font-semibold">
                Ancestral Version Diff &amp; Lineage Inspection
              </h3>
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Target Document: <strong className="text-on-surface">{version.title}</strong> · Repository: <strong className="text-on-surface">{version.kb_name}</strong>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-outline hover:text-on-surface p-1 rounded-lg"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* Metadata Strip */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3 rounded-lg bg-surface-container-low border border-outline-variant/60 text-xs">
          <div>
            <span className="font-mono text-[10px] uppercase text-on-surface-variant block">Author</span>
            <span className="font-medium text-on-surface truncate block">{version.author_email}</span>
          </div>
          <div>
            <span className="font-mono text-[10px] uppercase text-on-surface-variant block">New Version</span>
            <span className="font-mono font-semibold text-secondary">v{version.version_no} (Proposed)</span>
          </div>
          <div>
            <span className="font-mono text-[10px] uppercase text-on-surface-variant block">Base Ancestor</span>
            <span className="font-mono text-on-surface">
              {base_version ? `v${base_version.version_no}` : 'Genesis (None)'}
            </span>
          </div>
          <div>
            <span className="font-mono text-[10px] uppercase text-on-surface-variant block">Digest</span>
            <HashBadge hash={version.content_hash} truncateLength={4} />
          </div>
        </div>

        {isAuthor && (
          <div className="p-3 rounded-lg bg-tertiary-container/30 border border-tertiary-container/50 text-on-tertiary-container flex items-center gap-2 text-xs">
            <span className="material-symbols-outlined text-[18px] text-tertiary">gavel</span>
            <span>
              <strong>Invariant I5 Protection:</strong> Self-approval is locked because you submitted this revision. Another authorized reviewer must sign off.
            </span>
          </div>
        )}

        {/* Diff Canvas */}
        {isLoading ? (
          <div className="p-12 text-center flex flex-col items-center justify-center gap-2 font-mono text-xs text-on-surface-variant">
            <span className="material-symbols-outlined animate-spin text-[24px]">progress_activity</span>
            <span>Retrieving ancestral lineage from database...</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 flex-1 overflow-y-auto max-h-[420px] p-1">
            {/* Base Ancestor Column */}
            <div className="flex flex-col rounded-lg border border-outline-variant bg-surface-container-low overflow-hidden">
              <div className="px-3 py-2 bg-surface-container border-b border-outline-variant font-mono text-xs flex items-center justify-between text-on-surface-variant">
                <span>PREVIOUS ACTIVE STATE ({base_version ? `v${base_version.version_no}` : 'INITIAL'})</span>
                {base_version && <HashBadge hash={base_version.content_hash} truncateLength={3} />}
              </div>
              <div className="p-4 font-mono text-xs text-on-surface-variant whitespace-pre-wrap leading-relaxed overflow-y-auto">
                {baseContent || <span className="italic text-outline">No prior version. This is the initial block creation.</span>}
              </div>
            </div>

            {/* Proposed Amendment Column */}
            <div className="flex flex-col rounded-lg border border-secondary/40 bg-surface-container-lowest overflow-hidden">
              <div className="px-3 py-2 bg-secondary-container/20 border-b border-secondary/30 font-mono text-xs flex items-center justify-between text-on-secondary-container font-medium">
                <span>PROPOSED REVISION (v{version.version_no})</span>
                <span className="text-secondary font-semibold">PENDING SIGN-OFF</span>
              </div>
              <div className="p-4 font-mono text-xs text-on-surface whitespace-pre-wrap leading-relaxed overflow-y-auto bg-secondary-container/5">
                {newContent}
              </div>
            </div>
          </div>
        )}

        {/* Modal Actions */}
        <div className="flex items-center justify-between pt-3 border-t border-outline-variant/60">
          <Button variant="outline" onClick={onClose}>
            Close Inspection
          </Button>

          <div className="flex items-center gap-2">
            <Button
              variant="destructive"
              icon="close"
              disabled={approvalActionLoading === version.version_id}
              onClick={() => onDecision(version.version_id, 'reject')}
            >
              Reject Amendment
            </Button>
            <Button
              variant="primary"
              icon="check"
              disabled={isAuthor || approvalActionLoading === version.version_id}
              onClick={() => onDecision(version.version_id, 'approve')}
            >
              Approve Amendment
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
