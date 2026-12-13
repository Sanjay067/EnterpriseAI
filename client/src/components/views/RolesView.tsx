import React from 'react';
import { RoleMatrixItem, UserProfile } from '../../types';
import { Button } from '../ui/Button';

interface RolesViewProps {
  rolesMatrix: RoleMatrixItem[];
  searchQuery: string;
  selectedUser: UserProfile | null;
  onOpenCreateRole: () => void;
  onCopyRoleKey: (key: string, name: string) => void;
  onRegenerateKey: (roleId: string, roleName: string) => void;
}

export const RolesView: React.FC<RolesViewProps> = ({
  rolesMatrix,
  searchQuery,
  selectedUser,
  onOpenCreateRole,
  onCopyRoleKey,
  onRegenerateKey,
}) => {
  const filtered = rolesMatrix.filter(
    (r) =>
      !searchQuery ||
      r.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.allowed_kbs?.some((k) => k.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (r.access_key && r.access_key.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  return (
    <div className="flex flex-col gap-6 w-full max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-outline-variant/60">
        <div className="flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[24px]">security</span>
            <h1 className="font-headline-xl text-headline-xl text-on-surface font-semibold tracking-tight">
              Roles &amp; Access Matrix
            </h1>
          </div>
          <p className="font-body-sm text-body-sm text-on-surface-variant">
            Manage organizational roles, access keys, document submission rights, and repository permissions.
          </p>
        </div>

        <Button variant="primary" icon="add_moderator" onClick={onOpenCreateRole}>
          Create Role
        </Button>
      </div>

      {/* Roles Matrix Table */}
      <div className="rounded-xl border border-outline-variant bg-surface-container-lowest overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-outline-variant bg-surface-container-low text-[11px] uppercase tracking-wider text-on-surface-variant font-medium">
                <th className="py-3 px-4">Role &amp; Description</th>
                <th className="py-3 px-4">Access Key</th>
                <th className="py-3 px-4 text-center">Read</th>
                <th className="py-3 px-4 text-center">Direct Publish</th>
                <th className="py-3 px-4 text-center">Submit Drafts</th>
                <th className="py-3 px-4 text-center">Review &amp; Sign</th>
                <th className="py-3 px-4">Permitted Repositories</th>
                <th className="py-3 px-4 text-right">Members</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-outline-variant/60 font-body-sm text-xs">
              {filtered.map((role) => (
                <tr key={role.role_id} className="hover:bg-surface-container-low/60 transition-colors">
                  <td className="py-3.5 px-4">
                    <div className="flex flex-col">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-on-surface text-sm">{role.name}</span>
                        {role.is_system && (
                          <span className="font-mono text-[10px] px-1.5 py-0.2 rounded bg-surface-container text-on-surface-variant border border-outline-variant/40">
                            SYSTEM
                          </span>
                        )}
                      </div>
                      {role.description && (
                        <span className="text-[11px] text-on-surface-variant mt-0.5 line-clamp-1">
                          {role.description}
                        </span>
                      )}
                    </div>
                  </td>

                  <td className="py-3.5 px-4">
                    {role.access_key ? (
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-xs px-2 py-0.5 rounded bg-surface-container border border-outline-variant/60 text-on-surface">
                          {role.access_key}
                        </span>
                        <button
                          type="button"
                          onClick={() => onCopyRoleKey(role.access_key!, role.name)}
                          title="Copy Key"
                          className="p-1 rounded text-outline hover:text-on-surface"
                        >
                          <span className="material-symbols-outlined text-[15px]">content_copy</span>
                        </button>
                        {selectedUser?.is_org_admin && (
                          <button
                            type="button"
                            onClick={() => onRegenerateKey(role.role_id, role.name)}
                            title="Rotate / Regenerate Role Access Key"
                            className="p-1 rounded text-outline hover:text-secondary"
                          >
                            <span className="material-symbols-outlined text-[15px]">refresh</span>
                          </button>
                        )}
                      </div>
                    ) : (
                      <span className="text-outline italic">No key issued</span>
                    )}
                  </td>

                  <td className="py-3.5 px-4 text-center">
                    <span className="material-symbols-outlined text-secondary text-[18px]">
                      check_circle
                    </span>
                  </td>

                  <td className="py-3.5 px-4 text-center">
                    {role.direct_push ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-secondary-fixed/40 text-on-secondary-fixed-variant text-[11px] font-medium font-mono">
                        <span className="material-symbols-outlined text-[14px]">bolt</span>
                        DIRECT
                      </span>
                    ) : (
                      <span className="text-outline text-xs">Approval Required</span>
                    )}
                  </td>

                  <td className="py-3.5 px-4 text-center">
                    {role.approval_write ? (
                      <span className="material-symbols-outlined text-secondary text-[18px]">check</span>
                    ) : (
                      <span className="material-symbols-outlined text-outline text-[18px]">remove</span>
                    )}
                  </td>

                  <td className="py-3.5 px-4 text-center">
                    {role.view_audit ? (
                      <span className="material-symbols-outlined text-secondary text-[18px]">check</span>
                    ) : (
                      <span className="material-symbols-outlined text-outline text-[18px]">remove</span>
                    )}
                  </td>

                  <td className="py-3.5 px-4">
                    <div className="flex flex-wrap gap-1 max-w-[220px]">
                      {role.allowed_kbs && role.allowed_kbs.length > 0 ? (
                        role.allowed_kbs.map((k, kIdx) => (
                          <span
                            key={kIdx}
                            className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-surface-container border border-outline-variant/60 text-on-surface-variant truncate max-w-[150px]"
                          >
                            {k}
                          </span>
                        ))
                      ) : (
                        <span className="text-outline text-xs italic">All Organization KBs</span>
                      )}
                    </div>
                  </td>

                  <td className="py-3.5 px-4 text-right font-mono font-semibold text-on-surface">
                    {role.users_count}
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
