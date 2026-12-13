import React from 'react';
import { Button } from '../ui/Button';

interface ProvisionKBModalProps {
  isOpen: boolean;
  onClose: () => void;
  newKbName: string;
  setNewKbName: (val: string) => void;
  newKbDesc: string;
  setNewKbDesc: (val: string) => void;
  newKbWriteMode: 'direct' | 'approval';
  setNewKbWriteMode: (val: 'direct' | 'approval') => void;
  isProvisioning: boolean;
  onCreateKB: () => Promise<void>;
}

export const ProvisionKBModal: React.FC<ProvisionKBModalProps> = ({
  isOpen,
  onClose,
  newKbName,
  setNewKbName,
  newKbDesc,
  setNewKbDesc,
  newKbWriteMode,
  setNewKbWriteMode,
  isProvisioning,
  onCreateKB,
}) => {
  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-xl border border-outline-variant bg-surface-container-lowest p-6 shadow-2xl flex flex-col gap-5 my-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between border-b border-outline-variant/60 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-surface-container flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[20px]">create_new_folder</span>
            </div>
            <div>
              <h3 className="font-headline-md text-headline-md text-on-surface font-semibold">
                Provision Knowledge Base
              </h3>
              <p className="font-body-sm text-body-sm text-on-surface-variant">
                Atomically provisions 3 typed sub-stores with Row-Level Security enclaves.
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

        {/* Form Fields */}
        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="font-label-md text-label-md text-on-surface font-medium">
              Repository Name
            </label>
            <input
              type="text"
              required
              placeholder="e.g., Toxicology &amp; Safety Pharmacology SOPs"
              value={newKbName}
              onChange={(e) => setNewKbName(e.target.value)}
              className="w-full h-10 px-3 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-body-md focus:outline-none focus:border-secondary"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="font-label-md text-label-md text-on-surface font-medium">
              Description
            </label>
            <textarea
              rows={2}
              placeholder="e.g., Pre-clinical animal study protocols, OECD test guidelines, and CAPA validation logs"
              value={newKbDesc}
              onChange={(e) => setNewKbDesc(e.target.value)}
              className="w-full p-2.5 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs focus:outline-none focus:border-secondary"
            />
          </div>

          {/* Sub-Store Guarantee Box */}
          <div className="p-3 rounded-lg border border-outline-variant/60 bg-surface-container-low flex flex-col gap-1 text-xs">
            <span className="font-mono text-[10px] uppercase text-on-surface-variant font-medium">
              Storage Partition Guarantee (Invariant I11)
            </span>
            <div className="flex items-center gap-2 pt-0.5 font-mono text-[11px] text-on-surface">
              <span className="material-symbols-outlined text-secondary text-[16px]">verified</span>
              <span>Plane 1 (Docs/pgvector) · Plane 2 (JSONB GIN) · Plane 3 (Append-Only Logs)</span>
            </div>
          </div>

          {/* Write Governance Policy */}
          <div className="flex flex-col gap-2">
            <label className="font-label-md text-label-md text-on-surface font-medium">
              Write Governance Policy
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <label
                onClick={() => setNewKbWriteMode('approval')}
                className={`p-3 rounded-lg border flex flex-col gap-1 cursor-pointer transition-all ${
                  newKbWriteMode === 'approval'
                    ? 'border-secondary bg-secondary-container/20 text-on-surface'
                    : 'border-outline-variant bg-surface-container-lowest text-on-surface-variant hover:border-outline'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-xs text-on-surface">Approval-Gated</span>
                  <input
                    type="radio"
                    name="write-mode"
                    checked={newKbWriteMode === 'approval'}
                    readOnly
                    className="accent-secondary"
                  />
                </div>
                <span className="text-[11px]">Submissions quarantine into 4-Eyes review</span>
              </label>

              <label
                onClick={() => setNewKbWriteMode('direct')}
                className={`p-3 rounded-lg border flex flex-col gap-1 cursor-pointer transition-all ${
                  newKbWriteMode === 'direct'
                    ? 'border-secondary bg-secondary-container/20 text-on-surface'
                    : 'border-outline-variant bg-surface-container-lowest text-on-surface-variant hover:border-outline'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-xs text-on-surface">Direct Push</span>
                  <input
                    type="radio"
                    name="write-mode"
                    checked={newKbWriteMode === 'direct'}
                    readOnly
                    className="accent-secondary"
                  />
                </div>
                <span className="text-[11px]">Authorized writes land directly in vector memory</span>
              </label>
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-surface-container-low border border-outline-variant/40 flex items-center gap-2 text-xs text-on-surface-variant">
            <span className="material-symbols-outlined text-[16px] text-secondary">policy</span>
            <span>A signed audit entry will be generated automatically upon provisioning.</span>
          </div>
        </div>

        {/* Modal Actions */}
        <div className="flex items-center justify-end gap-3 pt-3 border-t border-outline-variant/60">
          <Button variant="outline" onClick={onClose} disabled={isProvisioning}>
            Cancel
          </Button>
          <Button
            variant="primary"
            icon="add"
            disabled={isProvisioning || !newKbName.trim()}
            loading={isProvisioning}
            onClick={onCreateKB}
          >
            Provision Repository
          </Button>
        </div>
      </div>
    </div>
  );
};
