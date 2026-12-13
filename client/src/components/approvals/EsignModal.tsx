import React from 'react';
import { PendingApprovalItem } from '../../types';
import { Button } from '../ui/Button';
import { HashBadge } from '../ui/HashBadge';

interface EsignModalProps {
  isOpen: boolean;
  onClose: () => void;
  esignTarget: PendingApprovalItem | null;
  esignMeaning: string;
  setEsignMeaning: (val: string) => void;
  esignComment: string;
  setEsignComment: (val: string) => void;
  esignPassword: string;
  setEsignPassword: (val: string) => void;
  esignLoading: boolean;
  esignError: string | null;
  onExecuteEsign: (e: React.FormEvent) => Promise<void>;
}

export const EsignModal: React.FC<EsignModalProps> = ({
  isOpen,
  onClose,
  esignTarget,
  esignMeaning,
  setEsignMeaning,
  esignComment,
  setEsignComment,
  esignPassword,
  setEsignPassword,
  esignLoading,
  esignError,
  onExecuteEsign,
}) => {
  if (!isOpen || !esignTarget) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-2xl border border-outline-variant bg-surface-container-lowest p-6 sm:p-8 shadow-2xl relative my-auto transition-all"
        onClick={(e) => e.stopPropagation()}
      >
        <form onSubmit={onExecuteEsign} className="flex flex-col gap-6">
          {/* Modal Header */}
          <div className="flex items-start justify-between border-b border-outline-variant/60 pb-4">
            <div className="flex flex-col gap-2">
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container border border-secondary/30 font-mono text-[11px] font-semibold w-fit">
                <span className="material-symbols-outlined text-[15px] text-secondary">shield</span>
                <span>Enterprise Electronic Signature &amp; Release</span>
              </div>
              <h3 className="font-headline-md text-xl sm:text-2xl text-on-surface font-bold tracking-tight">
                Sign &amp; Authorize Operational Release
              </h3>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="text-outline hover:text-on-surface p-1.5 rounded-lg hover:bg-surface-container transition-colors"
              title="Close modal"
            >
              <span className="material-symbols-outlined text-[20px]">close</span>
            </button>
          </div>

          {/* Target Document Context Box (Clean Stacked Layout: Title on top, Repo & Hash below) */}
          <div className="p-4 sm:p-5 rounded-xl border border-outline-variant bg-surface-container-low flex flex-col gap-3.5 shadow-sm">
            <div className="flex flex-col gap-1">
              <span className="text-[10px] font-mono uppercase tracking-wider text-on-surface-variant font-semibold">
                Target Document
              </span>
              <div className="font-semibold text-sm sm:text-base text-on-surface leading-snug break-words">
                {esignTarget.title}{' '}
                <span className="font-mono text-xs font-normal text-secondary dark:text-teal-400">
                  (v{esignTarget.version_no})
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-3 border-t border-outline-variant/60">
              <div className="flex flex-col gap-0.5">
                <span className="text-[10px] font-mono uppercase tracking-wider text-on-surface-variant font-medium">
                  Target Repository
                </span>
                <span className="font-medium text-on-surface text-xs truncate">
                  {esignTarget.kb_name}
                </span>
              </div>

              <div className="flex flex-col gap-0.5">
                <span className="text-[10px] font-mono uppercase tracking-wider text-on-surface-variant font-medium">
                  Cryptographic Content Digest
                </span>
                <div className="flex items-center pt-0.5">
                  <HashBadge hash={esignTarget.content_hash} truncateLength={8} />
                </div>
              </div>
            </div>
          </div>

          {/* Statutory Meaning Dropdown */}
          <div className="flex flex-col gap-2">
            <label className="font-label-md text-xs font-semibold text-on-surface">
              Signature Intent &amp; Approval Authority
            </label>
            <div className="relative">
              <select
                value={esignMeaning}
                onChange={(e) => setEsignMeaning(e.target.value)}
                className="w-full h-11 px-3.5 pr-9 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs focus:outline-none focus:border-secondary cursor-pointer appearance-none shadow-sm transition-colors"
              >
                <option value="I have reviewed and approve this operational amendment for organizational release.">
                  I have reviewed and approve this operational amendment for organizational release.
                </option>
                <option value="I verify the factual accuracy, policy compliance, and methodology in this document.">
                  I verify the factual accuracy, policy compliance, and methodology in this document.
                </option>
                <option value="I authorize publishing this document to the active organization knowledge base.">
                  I authorize publishing this document to the active organization knowledge base.
                </option>
                <option value="I confirm that this version supersedes previous iterations without policy conflict.">
                  I confirm that this version supersedes previous iterations without policy conflict.
                </option>
              </select>
              <span className="material-symbols-outlined absolute right-3 top-3 text-[18px] text-outline pointer-events-none">
                expand_more
              </span>
            </div>
          </div>

          {/* Reviewer Justification Comments */}
          <div className="flex flex-col gap-2">
            <label className="font-label-md text-xs font-semibold text-on-surface">
              Reviewer Justification Comments
            </label>
            <textarea
              rows={3}
              value={esignComment}
              onChange={(e) => setEsignComment(e.target.value)}
              placeholder="State rationale, protocol deviation review, or CAPA reconciliation..."
              className="w-full p-3.5 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs placeholder:text-outline focus:outline-none focus:border-secondary shadow-sm transition-colors resize-none leading-relaxed"
            />
          </div>

          {/* Re-authenticate Password */}
          <div className="flex flex-col gap-2">
            <label className="font-label-md text-xs font-semibold text-on-surface">
              Confirm Identity Password
            </label>
            <div className="relative flex items-center">
              <span className="material-symbols-outlined absolute left-3.5 text-outline text-[18px] pointer-events-none">
                lock
              </span>
              <input
                type="password"
                required
                value={esignPassword}
                onChange={(e) => setEsignPassword(e.target.value)}
                placeholder="Enter your login password to execute e-signature"
                className="w-full h-11 pl-10 pr-4 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs focus:outline-none focus:border-secondary shadow-sm transition-colors"
              />
            </div>
          </div>

          {esignError && (
            <div className="flex items-center gap-2 p-3.5 rounded-xl bg-error-container/40 border border-error/30 text-error text-xs font-medium">
              <span className="material-symbols-outlined text-[16px] flex-shrink-0">error</span>
              <span>{esignError}</span>
            </div>
          )}

          {/* Footer Actions */}
          <div className="flex items-center justify-end gap-3 pt-4 border-t border-outline-variant/60">
            <Button variant="outline" type="button" onClick={onClose} disabled={esignLoading}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" loading={esignLoading}>
              Commit Electronic Signature
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
