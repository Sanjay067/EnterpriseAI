import React from 'react';
import { KBData } from '../../types';
import { Button } from '../ui/Button';

interface CreateRoleModalProps {
  isOpen: boolean;
  onClose: () => void;
  kbs: KBData[];
  allowedKbs: string[];
  setAllowedKbs: React.Dispatch<React.SetStateAction<string[]>>;
  newRoleName: string;
  setNewRoleName: (val: string) => void;
  newRoleDesc: string;
  setNewRoleDesc: (val: string) => void;
  newRoleReadOnly: boolean;
  setNewRoleReadOnly: (val: boolean) => void;
  newRoleDirectPush: boolean;
  setNewRoleDirectPush: (val: boolean) => void;
  newRoleApprovalWrite: boolean;
  setNewRoleApprovalWrite: (val: boolean) => void;
  newRoleViewAudit: boolean;
  setNewRoleViewAudit: (val: boolean) => void;
  isCreatingRole: boolean;
  onCreateCustomRole: (e: React.FormEvent) => Promise<void>;
}

export const CreateRoleModal: React.FC<CreateRoleModalProps> = ({
  isOpen,
  onClose,
  kbs,
  allowedKbs,
  setAllowedKbs,
  newRoleName,
  setNewRoleName,
  newRoleDesc,
  setNewRoleDesc,
  newRoleReadOnly,
  setNewRoleReadOnly,
  newRoleDirectPush,
  setNewRoleDirectPush,
  newRoleApprovalWrite,
  setNewRoleApprovalWrite,
  newRoleViewAudit,
  setNewRoleViewAudit,
  isCreatingRole,
  onCreateCustomRole,
}) => {
  if (!isOpen) return null;

  const toggleKb = (id: string) => {
    setAllowedKbs(prev =>
      prev.includes(id) ? prev.filter(k => k !== id) : [...prev, id]
    );
  };

  const selectAllKbs = () => {
    setAllowedKbs(kbs.map(k => k.id));
  };

  const clearAllKbs = () => {
    setAllowedKbs([]);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl rounded-xl border border-outline-variant bg-surface-container-lowest p-6 shadow-2xl flex flex-col gap-5 my-auto"
        onClick={e => e.stopPropagation()}
      >
        <form onSubmit={onCreateCustomRole} className="flex flex-col gap-4">
          {/* Header */}
          <div className="flex items-start justify-between border-b border-outline-variant/60 pb-3">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-lg bg-surface-container flex items-center justify-center text-secondary">
                <span className="material-symbols-outlined text-[20px]">admin_panel_settings</span>
              </div>
              <div>
                <h3 className="font-headline-md text-headline-md text-on-surface font-semibold">
                  Provision Custom Role
                </h3>
                <p className="font-body-sm text-body-sm text-on-surface-variant">
                  Configure repository grants, capabilities, and issue an enclave cryptographic key.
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
          <div className="flex flex-col gap-3.5 max-h-[65vh] overflow-y-auto pr-1">
            <div className="flex flex-col gap-1.5">
              <label className="font-label-md text-label-md text-on-surface font-medium">
                Role Title
              </label>
              <input
                type="text"
                required
                placeholder="e.g., Principal Investigator / Biostatistician"
                value={newRoleName}
                onChange={e => setNewRoleName(e.target.value)}
                className="w-full h-10 px-3 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-body-md focus:outline-none focus:border-secondary"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label className="font-label-md text-label-md text-on-surface font-medium">
                Operational Description
              </label>
              <input
                type="text"
                placeholder="e.g., Access to blinded clinical trial registries and safety efficacy reports"
                value={newRoleDesc}
                onChange={e => setNewRoleDesc(e.target.value)}
                className="w-full h-10 px-3 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-body-md focus:outline-none focus:border-secondary"
              />
            </div>

            {/* Knowledge Base Grants */}
            <div className="flex flex-col gap-1.5">
              <div className="flex items-center justify-between">
                <label className="font-label-md text-label-md text-on-surface font-medium flex items-center gap-1.5">
                  <span className="material-symbols-outlined text-[16px] text-secondary">database</span>
                  <span>Assigned Repositories ({allowedKbs.length} selected)</span>
                </label>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={selectAllKbs}
                    className="text-xs text-secondary hover:underline cursor-pointer font-medium"
                  >
                    Select All
                  </button>
                  <span className="text-outline-variant">|</span>
                  <button
                    type="button"
                    onClick={clearAllKbs}
                    className="text-xs text-on-surface-variant hover:underline cursor-pointer"
                  >
                    Clear
                  </button>
                </div>
              </div>

              <div className="flex flex-col gap-1.5 max-h-40 overflow-y-auto p-2 rounded-lg border border-outline-variant bg-surface-container-low">
                {kbs.length === 0 ? (
                  <div className="text-xs text-on-surface-variant p-3 text-center">
                    No repositories provisioned in this enclave.
                  </div>
                ) : (
                  kbs.map(k => {
                    const isGranted = allowedKbs.includes(k.id);
                    return (
                      <div
                        key={k.id}
                        onClick={() => toggleKb(k.id)}
                        className={`flex items-center gap-2.5 p-2 rounded-lg cursor-pointer border transition-colors ${
                          isGranted
                            ? 'bg-secondary-container/30 border-secondary/40 text-on-surface'
                            : 'bg-surface-container-lowest border-outline-variant/60 text-on-surface-variant hover:border-outline'
                        }`}
                      >
                        <div
                          className={`w-4 h-4 rounded flex items-center justify-center border text-[11px] ${
                            isGranted
                              ? 'bg-secondary text-on-secondary border-secondary'
                              : 'border-outline-variant bg-surface-container-lowest'
                          }`}
                        >
                          {isGranted && <span className="material-symbols-outlined text-[12px]">check</span>}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="text-xs font-semibold text-on-surface truncate">
                            {k.name}
                          </div>
                          {k.description && (
                            <div className="text-[11px] text-on-surface-variant truncate">
                              {k.description}
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>

            {/* Granular Capabilities */}
            <div className="flex flex-col gap-1.5">
              <label className="font-label-md text-label-md text-on-surface font-medium">
                Role Permissions &amp; Approvals
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <label className="flex items-start gap-2.5 p-2.5 rounded-lg border border-outline-variant bg-surface-container-low cursor-pointer hover:border-secondary transition-colors">
                  <input
                    type="checkbox"
                    checked={newRoleReadOnly}
                    onChange={e => setNewRoleReadOnly(e.target.checked)}
                    className="mt-0.5 rounded text-secondary focus:ring-secondary"
                  />
                  <div>
                    <span className="text-xs font-semibold text-on-surface block">
                      Read &amp; Search Documents
                    </span>
                    <span className="text-[11px] text-on-surface-variant block">
                      Query and view authorized repositories
                    </span>
                  </div>
                </label>

                <label className="flex items-start gap-2.5 p-2.5 rounded-lg border border-outline-variant bg-surface-container-low cursor-pointer hover:border-secondary transition-colors">
                  <input
                    type="checkbox"
                    checked={newRoleApprovalWrite}
                    onChange={e => setNewRoleApprovalWrite(e.target.checked)}
                    className="mt-0.5 rounded text-secondary focus:ring-secondary"
                  />
                  <div>
                    <span className="text-xs font-semibold text-on-surface block">
                      Author &amp; Propose Drafts
                    </span>
                    <span className="text-[11px] text-on-surface-variant block">
                      Submit document revisions for independent review
                    </span>
                  </div>
                </label>

                <label className="flex items-start gap-2.5 p-2.5 rounded-lg border border-outline-variant bg-surface-container-low cursor-pointer hover:border-secondary transition-colors">
                  <input
                    type="checkbox"
                    checked={newRoleViewAudit}
                    onChange={e => setNewRoleViewAudit(e.target.checked)}
                    className="mt-0.5 rounded text-secondary focus:ring-secondary"
                  />
                  <div>
                    <span className="text-xs font-semibold text-on-surface block">
                      Review &amp; Sign-Off
                    </span>
                    <span className="text-[11px] text-on-surface-variant block">
                      Audit trail access and e-signature sign-off
                    </span>
                  </div>
                </label>

                <label className="flex items-start gap-2.5 p-2.5 rounded-lg border border-outline-variant bg-surface-container-low cursor-pointer hover:border-secondary transition-colors">
                  <input
                    type="checkbox"
                    checked={newRoleDirectPush}
                    onChange={e => setNewRoleDirectPush(e.target.checked)}
                    className="mt-0.5 rounded text-secondary focus:ring-secondary"
                  />
                  <div>
                    <span className="text-xs font-semibold text-on-surface block">
                      Direct Document Release
                    </span>
                    <span className="text-[11px] text-on-surface-variant block">
                      Publish without four-eyes review (Admin only)
                    </span>
                  </div>
                </label>
              </div>
            </div>
          </div>

          {/* Footer */}
          <div className="flex items-center justify-end gap-3 pt-3 border-t border-outline-variant/60">
            <Button variant="ghost" type="button" onClick={onClose}>
              Cancel
            </Button>
            <Button
              variant="primary"
              type="submit"
              icon="key"
              loading={isCreatingRole}
              disabled={isCreatingRole || !newRoleName.trim()}
            >
              Issue Role &amp; Access Key
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
