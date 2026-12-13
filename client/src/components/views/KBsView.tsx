import React from 'react';
import { KBData } from '../../types';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';

interface KBsViewProps {
  kbs: KBData[];
  searchQuery: string;
  onOpenExplorer: (kb: KBData) => void;
  onOpenSubmitDoc: (kbId?: string) => void;
  onOpenCreateKB: () => void;
}

export const KBsView: React.FC<KBsViewProps> = ({
  kbs,
  searchQuery,
  onOpenExplorer,
  onOpenSubmitDoc,
  onOpenCreateKB,
}) => {
  const filteredKbs = kbs.filter(
    (k) =>
      !searchQuery ||
      k.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (k.description && k.description.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  const totalDocs = kbs.reduce(
    (acc, k) => acc + (k.subKBs?.find((s) => s.type === 'document')?.count || 0),
    0
  );
  const totalRecords = kbs.reduce(
    (acc, k) => acc + (k.subKBs?.find((s) => s.type === 'structured_records')?.count || 0),
    0
  );
  const totalLogs = kbs.reduce(
    (acc, k) => acc + (k.subKBs?.find((s) => s.type === 'transaction_logs')?.count || 0),
    0
  );

  return (
    <div className="flex flex-col gap-6 w-full max-w-7xl mx-auto pb-12">
      {/* View Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-outline-variant/60">
        <div className="flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[24px]">folder_special</span>
            <h1 className="font-headline-xl text-headline-xl text-on-surface font-semibold tracking-tight">
              Knowledge Bases
            </h1>
          </div>
          <p className="font-body-sm text-body-sm text-on-surface-variant">
            Document repositories, clinical protocols, and standard operating procedures.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            icon="upload_file"
            onClick={() => onOpenSubmitDoc(kbs.length > 0 ? kbs[0].id : undefined)}
          >
            Upload Document
          </Button>
          <Button variant="primary" icon="add" onClick={onOpenCreateKB}>
            Create Repository
          </Button>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl border border-outline-variant bg-surface-container-lowest flex flex-col gap-1 shadow-sm">
          <span className="text-xs text-on-surface-variant font-medium">Repositories</span>
          <span className="font-headline-lg text-2xl text-on-surface font-bold">
            {kbs.length}
          </span>
          <span className="text-[11px] text-teal-600 dark:text-teal-400 font-medium">Active &amp; Governed</span>
        </div>

        <div className="p-4 rounded-xl border border-outline-variant bg-surface-container-lowest flex flex-col gap-1 shadow-sm">
          <span className="text-xs text-on-surface-variant font-medium">Approved Documents</span>
          <span className="font-headline-lg text-2xl text-on-surface font-bold">
            {totalDocs}
          </span>
          <span className="text-[11px] text-on-surface-variant">Policies, SOPs &amp; Guides</span>
        </div>

        <div className="p-4 rounded-xl border border-outline-variant bg-surface-container-lowest flex flex-col gap-1 shadow-sm">
          <span className="text-xs text-on-surface-variant font-medium">Data Records</span>
          <span className="font-headline-lg text-2xl text-on-surface font-bold">
            {totalRecords}
          </span>
          <span className="text-[11px] text-on-surface-variant">Batch &amp; Quality Records</span>
        </div>

        <div className="p-4 rounded-xl border border-outline-variant bg-surface-container-lowest flex flex-col gap-1 shadow-sm">
          <span className="text-xs text-on-surface-variant font-medium">Audit Entries</span>
          <span className="font-headline-lg text-2xl text-on-surface font-bold">
            {totalLogs}
          </span>
          <span className="text-[11px] text-on-surface-variant">Verified Change History</span>
        </div>
      </div>

      {/* Repositories Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {filteredKbs.map((kb) => {
          const docCount = kb.subKBs?.find((s) => s.type === 'document')?.count || 0;
          const recCount = kb.subKBs?.find((s) => s.type === 'structured_records')?.count || 0;
          const logCount = kb.subKBs?.find((s) => s.type === 'transaction_logs')?.count || 0;

          return (
            <div
              key={kb.id}
              className="rounded-2xl border border-outline-variant bg-surface-container-lowest p-5 flex flex-col justify-between gap-4 shadow-sm hover:border-secondary transition-all group"
            >
              <div className="flex flex-col gap-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="w-9 h-9 rounded-xl bg-teal-500/15 flex items-center justify-center text-teal-600 dark:text-teal-400 group-hover:bg-secondary group-hover:text-white transition-colors">
                      <span className="material-symbols-outlined text-[20px]">folder</span>
                    </div>
                    <div>
                      <h3 className="font-headline-md text-base text-on-surface font-semibold leading-snug group-hover:text-secondary transition-colors">
                        {kb.name}
                      </h3>
                      <span className="text-xs text-on-surface-variant">
                        {kb.write_mode === 'direct' ? 'Direct Publish' : 'Governed Repository'}
                      </span>
                    </div>
                  </div>

                  <Badge variant="approved">
                    Active
                  </Badge>
                </div>

                <p className="font-body-sm text-xs text-on-surface-variant line-clamp-2 min-h-[36px]">
                  {kb.description || 'Enterprise governed knowledge repository with strict compliance storage.'}
                </p>

                {/* Content Counters */}
                <div className="flex items-center gap-2 pt-1">
                  <div className="flex-1 p-2 rounded-xl bg-surface-container-low border border-outline-variant/40 flex flex-col items-center">
                    <span className="text-[10px] text-on-surface-variant uppercase font-medium">Documents</span>
                    <span className="font-semibold text-on-surface text-sm">{docCount}</span>
                  </div>
                  <div className="flex-1 p-2 rounded-xl bg-surface-container-low border border-outline-variant/40 flex flex-col items-center">
                    <span className="text-[10px] text-on-surface-variant uppercase font-medium">Records</span>
                    <span className="font-semibold text-on-surface text-sm">{recCount}</span>
                  </div>
                  <div className="flex-1 p-2 rounded-xl bg-surface-container-low border border-outline-variant/40 flex flex-col items-center">
                    <span className="text-[10px] text-on-surface-variant uppercase font-medium">History</span>
                    <span className="font-semibold text-on-surface text-sm">{logCount}</span>
                  </div>
                </div>
              </div>

              {/* Card Actions */}
              <div className="flex items-center justify-between pt-3 border-t border-outline-variant/40">
                <span className="text-xs text-on-surface-variant font-medium">
                  {docCount + recCount} total items
                </span>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => onOpenSubmitDoc(kb.id)}
                    title="Upload document to this repository"
                    className="p-1.5 rounded-lg border border-outline-variant text-on-surface-variant hover:text-secondary hover:border-secondary transition-colors"
                  >
                    <span className="material-symbols-outlined text-[18px]">upload</span>
                  </button>
                  <Button size="sm" variant="secondary" onClick={() => onOpenExplorer(kb)}>
                    Open Repository
                  </Button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
