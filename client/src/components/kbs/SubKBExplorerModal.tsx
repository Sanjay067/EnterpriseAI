import React from 'react';
import { KBData, ExplorerData } from '../../types';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { HashBadge } from '../ui/HashBadge';

interface SubKBExplorerModalProps {
  selectedExplorerKb: KBData | null;
  onClose: () => void;
  explorerTab: 'docs' | 'records' | 'logs';
  setExplorerTab: (tab: 'docs' | 'records' | 'logs') => void;
  explorerData: ExplorerData | null;
  isExplorerLoading: boolean;
  isAdmin?: boolean;
  onRevertVersion?: (versionId: string, versionNo: number, title: string) => Promise<void>;
}

export const SubKBExplorerModal: React.FC<SubKBExplorerModalProps> = ({
  selectedExplorerKb,
  onClose,
  explorerTab,
  setExplorerTab,
  explorerData,
  isExplorerLoading,
  isAdmin,
  onRevertVersion,
}) => {
  if (!selectedExplorerKb) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-5xl rounded-2xl border border-outline-variant bg-surface-container-lowest p-6 shadow-2xl flex flex-col gap-4 my-auto max-h-[90vh] overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between border-b border-outline-variant/60 pb-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-500/15 flex items-center justify-center text-teal-600 dark:text-teal-400">
              <span className="material-symbols-outlined text-[24px]">folder</span>
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-headline-md text-lg sm:text-xl text-on-surface font-semibold">
                  {selectedExplorerKb.name}
                </h3>
                <Badge variant="approved">Active Repository</Badge>
              </div>
              <p className="font-body-sm text-xs text-on-surface-variant mt-0.5">
                {selectedExplorerKb.description || 'Enterprise governed knowledge repository.'}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="text-outline hover:text-on-surface p-1 rounded-lg"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* Content Type Tabs */}
        <div className="flex items-center gap-2 border-b border-outline-variant/60">
          <button
            type="button"
            onClick={() => setExplorerTab('docs')}
            className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium transition-all border-b-2 -mb-px ${
              explorerTab === 'docs'
                ? 'border-secondary text-secondary font-semibold'
                : 'border-transparent text-on-surface-variant hover:text-on-surface'
            }`}
          >
            <span className="material-symbols-outlined text-[18px]">description</span>
            <span>Documents &amp; Procedures</span>
            <span className="px-2 py-0.5 rounded-full text-[10px] bg-surface-container font-semibold">
              {explorerData?.documents?.length || 0}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setExplorerTab('records')}
            className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium transition-all border-b-2 -mb-px ${
              explorerTab === 'records'
                ? 'border-secondary text-secondary font-semibold'
                : 'border-transparent text-on-surface-variant hover:text-on-surface'
            }`}
          >
            <span className="material-symbols-outlined text-[18px]">table_rows</span>
            <span>Structured Records</span>
            <span className="px-2 py-0.5 rounded-full text-[10px] bg-surface-container font-semibold">
              {explorerData?.records?.length || 0}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setExplorerTab('logs')}
            className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium transition-all border-b-2 -mb-px ${
              explorerTab === 'logs'
                ? 'border-secondary text-secondary font-semibold'
                : 'border-transparent text-on-surface-variant hover:text-on-surface'
            }`}
          >
            <span className="material-symbols-outlined text-[18px]">history</span>
            <span>Audit History</span>
            <span className="px-2 py-0.5 rounded-full text-[10px] bg-surface-container font-semibold">
              {explorerData?.logs?.length || 0}
            </span>
          </button>
        </div>

        {/* Tab Canvas */}
        <div className="flex-1 overflow-y-auto max-h-[460px]">
          {isExplorerLoading ? (
            <div className="p-12 text-center flex flex-col items-center justify-center gap-2 text-xs text-on-surface-variant">
              <span className="material-symbols-outlined animate-spin text-[24px]">progress_activity</span>
              <span>Loading repository items...</span>
            </div>
          ) : (
            <>
              {/* TAB 1: DOCUMENTS */}
              {explorerTab === 'docs' && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-outline-variant bg-surface-container-low text-[11px] uppercase text-on-surface-variant font-medium">
                        <th className="py-2.5 px-3">Document Title</th>
                        <th className="py-2.5 px-3">Category</th>
                        <th className="py-2.5 px-3">Version</th>
                        <th className="py-2.5 px-3">Author</th>
                        <th className="py-2.5 px-3">Verification Digest</th>
                        <th className="py-2.5 px-3">Created</th>
                        <th className="py-2.5 px-3 text-right">Status / Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant/60 font-body-sm">
                      {explorerData?.documents?.map((d: any) => (
                        <tr key={d.version_id} className="hover:bg-surface-container-low/60">
                          <td className="py-3 px-3 font-semibold text-on-surface">{d.title}</td>
                          <td className="py-3 px-3">
                            <span className="text-[11px] px-2 py-0.5 rounded-full bg-surface-container border border-outline-variant/60 text-on-surface-variant">
                              {d.block_type || d.type}
                            </span>
                          </td>
                          <td className="py-3 px-3 font-medium text-secondary">
                            v{d.version_no}
                          </td>
                          <td className="py-3 px-3 text-on-surface-variant truncate max-w-[140px]">
                            {d.author_email || 'admin'}
                          </td>
                          <td className="py-3 px-3 font-mono">
                            <HashBadge hash={d.content_hash} truncateLength={6} />
                          </td>
                          <td className="py-3 px-3 text-on-surface-variant whitespace-nowrap">
                            {d.created_at ? new Date(d.created_at).toLocaleDateString() : '—'}
                          </td>
                          <td className="py-3 px-3 text-right">
                            {d.is_current ? (
                              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-teal-400 bg-teal-500/10 px-2.5 py-0.5 rounded-full border border-teal-500/30">
                                <span className="material-symbols-outlined text-[13px]">check_circle</span>
                                Active
                              </span>
                            ) : (
                              <div className="inline-flex items-center gap-2 justify-end">
                                <span className="text-[10px] text-on-surface-variant font-mono uppercase px-1.5 py-0.5 rounded bg-surface-container border border-outline-variant/40">
                                  {d.status}
                                </span>
                                {isAdmin && onRevertVersion && (
                                  <button
                                    type="button"
                                    onClick={() => onRevertVersion(d.version_id, d.version_no, d.title)}
                                    title={`Rollback: Restore v${d.version_no} as active version`}
                                    className="inline-flex items-center gap-1 text-[11px] font-medium text-amber-300 hover:text-white bg-amber-500/15 hover:bg-amber-500/30 px-2.5 py-1 rounded-lg border border-amber-500/40 transition-all cursor-pointer shadow-sm active:scale-95"
                                  >
                                    <span className="material-symbols-outlined text-[14px]">undo</span>
                                    <span>Restore v{d.version_no}</span>
                                  </button>
                                )}
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                      {(!explorerData?.documents || explorerData.documents.length === 0) && (
                        <tr>
                          <td colSpan={7} className="text-center py-10 text-on-surface-variant italic">
                            No documents uploaded yet in this repository.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              )}

              {/* TAB 2: STRUCTURED RECORDS */}
              {explorerTab === 'records' && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-outline-variant bg-surface-container-low text-[11px] uppercase text-on-surface-variant font-medium">
                        <th className="py-2.5 px-3">Entity Type</th>
                        <th className="py-2.5 px-3">Identifier</th>
                        <th className="py-2.5 px-3">Status</th>
                        <th className="py-2.5 px-3">Attributes</th>
                        <th className="py-2.5 px-3">Timestamp</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant/60 font-body-sm">
                      {explorerData?.records?.map((r: any) => (
                        <tr key={r.record_id} className="hover:bg-surface-container-low/60">
                          <td className="py-3 px-3 font-semibold text-on-surface">{r.entity_type}</td>
                          <td className="py-3 px-3 text-secondary font-medium">
                            {r.identifier}
                          </td>
                          <td className="py-3 px-3">
                            <Badge variant={r.status === 'active' ? 'approved' : 'neutral'}>
                              {r.status}
                            </Badge>
                          </td>
                          <td className="py-3 px-3 text-[11px] text-on-surface-variant max-w-xs truncate font-mono">
                            {JSON.stringify(r.attributes)}
                          </td>
                          <td className="py-3 px-3 text-on-surface-variant whitespace-nowrap">
                            {r.created_at ? new Date(r.created_at).toLocaleDateString() : '—'}
                          </td>
                        </tr>
                      ))}
                      {(!explorerData?.records || explorerData.records.length === 0) && (
                        <tr>
                          <td colSpan={5} className="text-center py-10 text-on-surface-variant italic">
                            No structured records found in this repository.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              )}

              {/* TAB 3: TRANSACTION LOGS */}
              {explorerTab === 'logs' && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-outline-variant bg-surface-container-low text-[11px] uppercase text-on-surface-variant font-medium">
                        <th className="py-2.5 px-3">Action</th>
                        <th className="py-2.5 px-3">Actor</th>
                        <th className="py-2.5 px-3">Target</th>
                        <th className="py-2.5 px-3">Details</th>
                        <th className="py-2.5 px-3">Timestamp</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant/60 font-body-sm">
                      {explorerData?.logs?.map((l: any) => (
                        <tr key={l.event_id} className="hover:bg-surface-container-low/60">
                          <td className="py-3 px-3 font-medium text-on-surface">
                            {l.event_type}
                          </td>
                          <td className="py-3 px-3 text-on-surface-variant">
                            {l.actor_identifier}
                          </td>
                          <td className="py-3 px-3 text-on-surface-variant font-mono">
                            {l.target_identifier}
                          </td>
                          <td className="py-3 px-3 text-[11px] text-on-surface-variant max-w-xs truncate font-mono">
                            {JSON.stringify(l.event_payload)}
                          </td>
                          <td className="py-3 px-3 text-on-surface-variant whitespace-nowrap">
                            {l.occurred_at ? new Date(l.occurred_at).toLocaleString() : '—'}
                          </td>
                        </tr>
                      ))}
                      {(!explorerData?.logs || explorerData.logs.length === 0) && (
                        <tr>
                          <td colSpan={5} className="text-center py-10 text-on-surface-variant italic">
                            No audit history entries recorded for this repository.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between pt-3 border-t border-outline-variant/60">
          <span className="text-xs text-on-surface-variant">
            Governed repository under active organization compliance
          </span>
          <Button variant="outline" size="sm" onClick={onClose}>
            Close
          </Button>
        </div>
      </div>
    </div>
  );
};
