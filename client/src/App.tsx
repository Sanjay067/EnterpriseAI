import React, { useState, useEffect, useRef } from 'react';
import { RefreshCw } from 'lucide-react';
import {
  KBData,
  AuditEventItem,
  AuditVerifyStatus,
  UserProfile,
  RoleMatrixItem,
  PendingApprovalItem,
  ToastItem,
  ChatMessage,
  ExplorerData,
} from './types';

function formatApiError(detail: any): string {
  if (!detail) return 'An unexpected error occurred.';
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map(item => item.msg || item.message || JSON.stringify(item)).join('; ');
  }
  if (typeof detail === 'object') {
    return detail.message || detail.msg || JSON.stringify(detail);
  }
  return String(detail);
}

// Layout & Common
import { Sidebar } from './components/common/Sidebar';
import { Navbar } from './components/common/Navbar';
import { ToastContainer } from './components/common/ToastContainer';

// Auth
import { BootstrapModal } from './components/auth/BootstrapModal';
import { AuthScreen } from './components/auth/AuthScreen';

// Modals
import { IngestionStudioModal } from './components/kbs/IngestionStudioModal';
import { ProvisionKBModal } from './components/kbs/ProvisionKBModal';
import { SubKBExplorerModal } from './components/kbs/SubKBExplorerModal';
import { DiffViewerModal } from './components/approvals/DiffViewerModal';
import { EsignModal } from './components/approvals/EsignModal';
import { CreateRoleModal } from './components/roles/CreateRoleModal';

// Views
import { OverviewView } from './components/views/OverviewView';
import { KBsView } from './components/views/KBsView';
import { RolesView } from './components/views/RolesView';
import { AuditView } from './components/views/AuditView';
import { ApprovalsView } from './components/views/ApprovalsView';
import { QueryView } from './components/views/QueryView';

export default function App() {
  const [activeView, setActiveView] = useState<'overview' | 'kb' | 'roles' | 'audit' | 'approvals' | 'query'>('overview');
  const [kbs, setKbs] = useState<KBData[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEventItem[]>([]);
  const [verifyStatus, setVerifyStatus] = useState<AuditVerifyStatus | null>(null);
  const [rolesMatrix, setRolesMatrix] = useState<RoleMatrixItem[]>([]);
  const [approvals, setApprovals] = useState<PendingApprovalItem[]>([]);
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [selectedUser, setSelectedUser] = useState<UserProfile | null>(() => {
    try {
      const saved = localStorage.getItem('govrag_session');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  // Toasts
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const addToast = (message: string, type: 'success' | 'error' | 'info' = 'info') => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts(prev => [...prev, { id, type, message }]);
    setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== id));
    }, 4000);
  };

  // Day-0 Bootstrap State
  const [systemInitialized, setSystemInitialized] = useState<boolean | null>(null);
  const [bootOrgName, setBootOrgName] = useState('Novis Biotherapeutics');
  const [bootAdminEmail, setBootAdminEmail] = useState('admin@novisbio.com');
  const [bootAdminPassword, setBootAdminPassword] = useState('password');
  const [bootLoading, setBootLoading] = useState(false);
  const [bootError, setBootError] = useState<string | null>(null);

  // Zero-Trust Auth State
  const [authOrgs, setAuthOrgs] = useState<Array<{ org_id: string; name: string }>>([]);
  const [authRoles, setAuthRoles] = useState<Array<{ role_id: string; name: string }>>([]);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(false);

  // Modals & Explorer States
  const [selectedExplorerKb, setSelectedExplorerKb] = useState<KBData | null>(null);
  const [explorerTab, setExplorerTab] = useState<'docs' | 'records' | 'logs'>('docs');
  const [explorerData, setExplorerData] = useState<ExplorerData | null>(null);
  const [isExplorerLoading, setIsExplorerLoading] = useState(false);

  const [isSubmitDocOpen, setIsSubmitDocOpen] = useState(false);
  const [docKbId, setDocKbId] = useState('');

  const [isEsignOpen, setIsEsignOpen] = useState(false);
  const [esignTarget, setEsignTarget] = useState<PendingApprovalItem | null>(null);
  const [esignMeaning, setEsignMeaning] = useState('I have reviewed and approved this version for operational release.');
  const [esignComment, setEsignComment] = useState('Quality assurance verification and SOP validation completed.');
  const [esignPassword, setEsignPassword] = useState('');
  const [esignLoading, setEsignLoading] = useState(false);
  const [esignError, setEsignError] = useState<string | null>(null);

  const [isCreateRoleOpen, setIsCreateRoleOpen] = useState(false);
  const [newRoleName, setNewRoleName] = useState('');
  const [newRoleDesc, setNewRoleDesc] = useState('');
  const [newRoleReadOnly, setNewRoleReadOnly] = useState(true);
  const [newRoleDirectPush, setNewRoleDirectPush] = useState(false);
  const [newRoleApprovalWrite, setNewRoleApprovalWrite] = useState(true);
  const [newRoleViewAudit, setNewRoleViewAudit] = useState(false);
  const [newRoleAllowedKbs, setNewRoleAllowedKbs] = useState<string[]>([]);
  const [isCreatingRole, setIsCreatingRole] = useState(false);
  const [userAuthorizedKbs, setUserAuthorizedKbs] = useState<KBData[]>([]);

  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [newKbName, setNewKbName] = useState('');
  const [newKbDesc, setNewKbDesc] = useState('');
  const [newKbWriteMode, setNewKbWriteMode] = useState<'direct' | 'approval'>('approval');
  const [isProvisioning, setIsProvisioning] = useState(false);

  const [approvalActionLoading, setApprovalActionLoading] = useState<string | null>(null);
  const [approvalError, setApprovalError] = useState<string | null>(null);
  const [selectedDiffItem, setSelectedDiffItem] = useState<{
    version: PendingApprovalItem;
    base_version?: any;
    isLoading: boolean;
  } | null>(null);

  const [isVerifying, setIsVerifying] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const searchInputRef = useRef<HTMLInputElement>(null);

  // Scoped Query Studio State
  const [selectedKBs, setSelectedKBs] = useState<string[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLog, setChatLog] = useState<ChatMessage[]>([
    {
      sender: 'bot',
      text: 'Welcome to Query Studio. Ask a question across your authorized knowledge bases — retrieval runs through the pre-authorization gate and returns governed citations.',
      ts: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);
  const [isQuerying, setIsQuerying] = useState(false);

  // Data Fetching
  const selectedUserRef = useRef<UserProfile | null>(null);
  selectedUserRef.current = selectedUser;

  const fetchAllData = async (userOverride?: UserProfile | null) => {
    try {
      const u = userOverride !== undefined ? userOverride : selectedUserRef.current;
      const orgParam = u?.org_id ? `?org_id=${u.org_id}` : '';

      const [kbsRes, auditRes, verifyRes, usersRes, rolesRes, approvalsRes] = await Promise.all([
        fetch(`/api/admin/kbs${orgParam}`).catch(() => null),
        fetch(`/api/audit/events${orgParam}`).catch(() => null),
        fetch('/api/audit/verify').catch(() => null),
        fetch('/api/users').catch(() => null),
        fetch(`/api/admin/roles/matrix${orgParam}`).catch(() => null),
        fetch(`/api/admin/approvals${orgParam}`).catch(() => null),
      ]);

      if (kbsRes && kbsRes.ok) {
        const kbData: KBData[] = await kbsRes.json();
        setKbs(kbData);
      }
      if (auditRes && auditRes.ok) setAuditEvents(await auditRes.json());
      if (verifyRes && verifyRes.ok) setVerifyStatus(await verifyRes.json());
      if (rolesRes && rolesRes.ok) setRolesMatrix(await rolesRes.json());
      if (approvalsRes && approvalsRes.ok) setApprovals(await approvalsRes.json());

      if (usersRes && usersRes.ok) {
        const uList: UserProfile[] = await usersRes.json();
        setUsers(uList);
      }

      // Fetch user-authorized KBs if user is active
      if (u?.user_id) {
        try {
          const authKbsRes = await fetch(`/api/users/${u.user_id}/kbs`);
          if (authKbsRes.ok) {
            const authKbs: KBData[] = await authKbsRes.json();
            setUserAuthorizedKbs(authKbs);
            if (userOverride !== undefined || selectedKBs.length === 0) {
              setSelectedKBs(authKbs.map(k => k.id));
            }
          }
        } catch {}
      }
    } catch (err) {
      console.error('Error refreshing state:', err);
    }
  };

  useEffect(() => {
    fetchAllData();
    const interval = setInterval(() => fetchAllData(), 10000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (
        e.key === '/' &&
        document.activeElement !== searchInputRef.current &&
        !(document.activeElement instanceof HTMLInputElement || document.activeElement instanceof HTMLTextAreaElement)
      ) {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  useEffect(() => {
    fetch('/api/system/status')
      .then(res => {
        if (!res.ok) throw new Error('status unavailable');
        return res.json();
      })
      .then(data => setSystemInitialized(data.initialized))
      .catch(() => {
        // Cold start fallback: retry once before assuming initialized
        setTimeout(() => {
          fetch('/api/system/status')
            .then(res => res.json())
            .then(data => setSystemInitialized(data.initialized))
            .catch(() => {
              setSystemInitialized(true);
            });
        }, 1000);
      });
  }, []);

  const fetchRolesForOrg = async (orgId: string) => {
    try {
      const res = await fetch(`/api/auth/roles?org_id=${orgId}`);
      if (res.ok) {
        const data = await res.json();
        setAuthRoles(data);
      }
    } catch {}
  };

  useEffect(() => {
    fetch('/api/auth/organizations')
      .then(res => res.json())
      .then(data => {
        setAuthOrgs(data);
        if (data.length > 0) {
          fetchRolesForOrg(data[0].org_id);
        }
      })
      .catch(() => {});
  }, []);

  // Auth Handlers
  const handleBootstrap = async (e: React.FormEvent) => {
    e.preventDefault();
    setBootError(null);
    setBootLoading(true);
    try {
      const res = await fetch('/api/system/bootstrap', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          org_name: bootOrgName.trim(),
          admin_email: bootAdminEmail.trim(),
          admin_password: bootAdminPassword.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        setBootError(formatApiError(data.detail) || 'Failed to initialize enterprise organization.');
      } else {
        const u = data.user;
        setSystemInitialized(true);
        setSelectedUser(u);
        selectedUserRef.current = u;
        localStorage.setItem('govrag_session', JSON.stringify(u));
        if (data.token) {
          localStorage.setItem('govrag_token', data.token);
        }
        addToast(`Organization '${data.org_name}' initialized! Master key: ${data.admin_role_key}`, 'success');
        await fetchAllData(u);
      }
    } catch (err: any) {
      setBootError(err.message || 'Network error initializing system.');
    } finally {
      setBootLoading(false);
    }
  };

  const handleLogin = async (credentials: { email: string; password: string; role_key?: string }) => {
    setAuthError(null);
    setAuthLoading(true);
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(credentials),
      });

      let data: any = null;
      try {
        data = await res.json();
      } catch {
        // Non-JSON response
      }

      if (!res.ok || !data?.success) {
        setAuthError(formatApiError(data?.detail) || data?.message || 'Authentication failed. Please verify credentials and role key.');
      } else {
        const u = data.user;
        setSelectedUser(u);
        selectedUserRef.current = u;
        localStorage.setItem('govrag_session', JSON.stringify(u));
        if (data.token) {
          localStorage.setItem('govrag_token', data.token);
        }
        addToast(`Authenticated as ${u.email} (${u.role})`, 'success');
        await fetchAllData(u);
      }
    } catch (err: any) {
      setAuthError(err.message || 'Login network error.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleSignup = async (payload: {
    org_id?: string;
    org_name?: string;
    role_id?: string;
    email: string;
    password: string;
    role_key?: string;
    is_admin?: boolean;
  }) => {
    setAuthError(null);
    setAuthLoading(true);
    try {
      const res = await fetch('/api/auth/signup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      let data: any = null;
      try {
        data = await res.json();
      } catch {
        // Non-JSON response
      }

      if (!res.ok || !data?.success) {
        setAuthError(formatApiError(data?.detail) || data?.message || 'Sign up failed. Please check your credentials.');
      } else {
        const u = data.user;
        setSelectedUser(u);
        selectedUserRef.current = u;
        localStorage.setItem('govrag_session', JSON.stringify(u));
        if (data.token) {
          localStorage.setItem('govrag_token', data.token);
        }
        addToast(`Account created & verified! Welcome, ${u.email}`, 'success');
        await fetchAllData(u);
      }
    } catch (err: any) {
      setAuthError(err.message || 'Sign up network error.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('govrag_session');
    localStorage.removeItem('govrag_token');
    setSelectedUser(null);
    selectedUserRef.current = null;
    addToast('Signed out of session', 'info');
  };

  // Sub-KB Explorer & Approvals
  const handleOpenExplorer = async (kb: KBData) => {
    setSelectedExplorerKb(kb);
    setIsExplorerLoading(true);
    setExplorerTab('docs');
    try {
      const res = await fetch(`/api/admin/kbs/${kb.id}/explorer`);
      if (res.ok) {
        const data = await res.json();
        setExplorerData(data);
      } else {
        setExplorerData({ documents: [], records: [], logs: [] });
      }
    } catch {
      setExplorerData({ documents: [], records: [], logs: [] });
    } finally {
      setIsExplorerLoading(false);
    }
  };

  const handleRevertVersion = async (versionId: string, versionNo: number, title: string) => {
    if (!selectedUser) return;
    try {
      const res = await fetch(`/api/admin/documents/${versionId}/revert`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          actor_id: selectedUser.user_id,
          reason: `Administrative rollback: Restoring v${versionNo} of "${title}"`,
        }),
      });
      let data: any = null;
      try {
        data = await res.json();
      } catch {}
      if (res.ok && data?.success) {
        addToast(`Rolled back to v${versionNo}! Activated as v${data.version_no}.`, 'success');
        if (selectedExplorerKb) {
          await handleOpenExplorer(selectedExplorerKb);
        }
        await fetchAllData();
      } else {
        addToast(formatApiError(data?.detail) || data?.message || 'Failed to revert version.', 'error');
      }
    } catch (e: any) {
      addToast(e.message || 'Error executing rollback.', 'error');
    }
  };

  const handleOpenEsignModal = (appr: PendingApprovalItem) => {
    if (selectedUser?.user_id === appr.author_id) {
      addToast('Invariant I5 Violation: Author cannot approve their own submission.', 'error');
      return;
    }
    setEsignTarget(appr);
    setEsignPassword('');
    setEsignError(null);
    setIsEsignOpen(true);
  };

  const handleExecuteEsignApproval = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!esignTarget || !selectedUser) return;
    setEsignLoading(true);
    setEsignError(null);
    try {
      const res = await fetch(`/api/admin/approvals/${esignTarget.version_id}/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision: 'approve',
          reviewer_id: selectedUser.user_id,
          meaning: esignMeaning,
          comments: esignComment,
          reviewer_password: esignPassword || undefined,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setEsignError(data.detail || 'Electronic signature authentication failed.');
      } else {
        addToast(
          `Digitally signed & approved! ${data.superseded_version_id ? 'Prior version superseded.' : 'Version indexed in vector memory.'}`,
          'success'
        );
        setIsEsignOpen(false);
        setEsignTarget(null);
        await fetchAllData();
      }
    } catch (err: any) {
      setEsignError(err.message || 'Error processing electronic signature');
    } finally {
      setEsignLoading(false);
    }
  };

  const handleOpenDiff = async (appr: PendingApprovalItem) => {
    setSelectedDiffItem({ version: appr, isLoading: true });
    try {
      const res = await fetch(`/api/admin/approvals/${appr.version_id}/diff`);
      if (res.ok) {
        const data = await res.json();
        setSelectedDiffItem({
          version: data.version,
          base_version: data.base_version,
          isLoading: false,
        });
      } else {
        setSelectedDiffItem({ version: appr, isLoading: false });
      }
    } catch {
      setSelectedDiffItem({ version: appr, isLoading: false });
    }
  };

  const handleApprovalDecision = async (versionId: string, decision: 'approve' | 'reject') => {
    if (!selectedUser) return;
    setApprovalActionLoading(versionId);
    setApprovalError(null);
    try {
      const res = await fetch(`/api/admin/approvals/${versionId}/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision,
          reviewer_id: selectedUser.user_id,
        }),
      });
      if (!res.ok) {
        const data = await res.json();
        setApprovalError(data.detail || 'Failed to record decision');
      } else {
        await fetchAllData();
      }
    } catch (e: any) {
      setApprovalError(e.message || 'Approval decision error');
    } finally {
      setApprovalActionLoading(null);
    }
  };

  const handleCreateKB = async () => {
    if (!newKbName.trim() || !selectedUser) return;
    setIsProvisioning(true);
    try {
      const res = await fetch('/api/admin/kbs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          org_id: selectedUser.org_id,
          name: newKbName,
          description: newKbDesc || `${newKbName} repository with atomic sub-KBs`,
          created_by: selectedUser.user_id,
          write_mode: newKbWriteMode,
        }),
      });
      if (res.ok) {
        addToast(`Knowledge base "${newKbName}" provisioned successfully.`, 'success');
        setNewKbName('');
        setNewKbDesc('');
        setIsCreateModalOpen(false);
        await fetchAllData();
      } else {
        const data = await res.json().catch(() => ({}));
        addToast(formatApiError(data.detail) || 'Failed to provision knowledge base.', 'error');
      }
    } finally {
      setIsProvisioning(false);
    }
  };

  const handleCreateCustomRole = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRoleName.trim() || !selectedUser) return;
    setIsCreatingRole(true);
    try {
      const permissions: string[] = ['read'];
      if (newRoleApprovalWrite) permissions.push('create', 'update');
      if (newRoleViewAudit) permissions.push('approve');
      if (newRoleDirectPush) permissions.push('manage_access');

      const res = await fetch('/api/admin/roles', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          org_id: selectedUser.org_id,
          name: newRoleName.trim(),
          description: newRoleDesc.trim() || `Custom role ${newRoleName}`,
          permissions,
          direct_push: newRoleDirectPush,
          allowed_kbs: newRoleAllowedKbs,
          created_by: selectedUser.user_id,
        }),
      });
      let data: any = null;
      try {
        data = await res.json();
      } catch {
        // Non-JSON response
      }
      if (res.ok && data) {
        addToast(`Created role "${newRoleName}"! Enclave Key: ${data.access_key}`, 'success');
        setIsCreateRoleOpen(false);
        setNewRoleName('');
        setNewRoleDesc('');
        setNewRoleAllowedKbs([]);
        await fetchAllData();
      } else {
        addToast(formatApiError(data?.detail) || data?.message || 'Failed to create role', 'error');
      }
    } catch (e: any) {
      addToast(e.message || 'Role creation error', 'error');
    } finally {
      setIsCreatingRole(false);
    }
  };

  const handleRegenerateKey = async (roleId: string, roleName: string) => {
    if (!selectedUser) return;
    try {
      const res = await fetch(`/api/admin/roles/${roleId}/regenerate-key`, { method: 'POST' });
      let data: any = null;
      try {
        data = await res.json();
      } catch {
        // Non-JSON response
      }
      if (res.ok && data?.access_key) {
        addToast(`Regenerated Access Key for ${roleName}: ${data.access_key}`, 'success');
        await fetchAllData();
      } else {
        addToast(formatApiError(data?.detail) || data?.message || 'Failed to regenerate key', 'error');
      }
    } catch (e: any) {
      addToast(e.message || 'Key regeneration error', 'error');
    }
  };

  const handleVerifyChain = async () => {
    setIsVerifying(true);
    try {
      const res = await fetch('/api/audit/verify');
      if (res.ok) {
        setVerifyStatus(await res.json());
      }
    } finally {
      setIsVerifying(false);
    }
  };

  const handleSendQuery = async () => {
    if (!chatInput.trim() || !selectedUser) return;
    const userMsg = chatInput;
    setChatInput('');
    setIsQuerying(true);

    const nowStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    setChatLog(prev => [...prev, { sender: 'user', text: userMsg, ts: nowStr }]);

    try {
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: selectedUser.user_id,
          org_id: selectedUser.org_id,
          query: userMsg,
          synthesize: true,
          scope_kbs: selectedKBs.length > 0 ? selectedKBs : undefined,
        }),
      });

      const data = await res.json();
      const botAnswer =
        data.answer ||
        (data.outcome === 'DENIED'
          ? 'Access Denied: The pre-authorization gate prevented query evaluation because your role holds no active grants on the target repository.'
          : 'No matching evidence found within your authorized scope.');

      setChatLog(prev => [
        ...prev,
        {
          sender: 'bot',
          text: botAnswer,
          citations: (data.evidence || []).map((e: any) => ({
            kb_name: e.kb_name || 'Repository',
            id: e.id || '',
            similarity: e.similarity ?? e.score ?? 0,
            hash: e.content_hash || e.hash || '',
            content: e.content || e.text || '',
            document_title: e.document_title || e.title || (e.type === 'record' ? 'Structured Record' : 'Document Evidence'),
          })),
          agent_trace: data.agent_trace || [],
          ts: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
      fetchAllData();
    } catch {
      setChatLog(prev => [
        ...prev,
        { sender: 'bot', text: 'Error querying knowledge base. Please check connectivity.', ts: nowStr },
      ]);
    } finally {
      setIsQuerying(false);
    }
  };

  const toggleKBSelection = (id: string) => {
    setSelectedKBs(prev => (prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]));
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    addToast(`Copied ${label} to clipboard!`, 'info');
  };

  const viewTitles: Record<string, { title: string; crumb: string }> = {
    overview: { title: 'Workspace Overview', crumb: 'WORKSPACE / OVERVIEW' },
    kb: { title: 'Knowledge Bases', crumb: 'WORKSPACE / KNOWLEDGE BASES' },
    roles: { title: 'Roles & Permissions', crumb: 'ACCESS / ROLES' },
    audit: { title: 'Audit Log', crumb: 'GOVERNANCE / AUDIT LOG' },
    approvals: { title: 'Approvals Queue', crumb: 'GOVERNANCE / APPROVALS' },
    query: { title: 'Knowledge Assistant', crumb: 'WORKSPACE / ASSISTANT' },
  };

  const totalEntries = kbs.reduce((acc, kb) => {
    const d = kb.subKBs?.find(s => s.type === 'document')?.count || 0;
    const r = kb.subKBs?.find(s => s.type === 'structured_records')?.count || 0;
    const l = kb.subKBs?.find(s => s.type === 'transaction_logs')?.count || 0;
    return acc + d + r + l;
  }, 0);

  // Initializing Governance Enclave State
  if (systemInitialized === null) {
    return (
      <div className="auth-backdrop" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ textAlign: 'center', color: 'var(--text-dim)', padding: '2rem' }}>
          <RefreshCw size={28} className="spin" style={{ color: 'var(--primary)', marginBottom: '12px' }} />
          <div style={{ fontWeight: 600, color: 'var(--text)', fontSize: '15px' }}>Initializing Governance Enclave…</div>
          <div style={{ fontSize: '12px', color: 'var(--text-faint)', marginTop: '4px' }}>Verifying zero-trust cryptographic state</div>
        </div>
      </div>
    );
  }

  // Day-0 Enclave Bootstrap Screen
  if (systemInitialized === false) {
    return (
      <BootstrapModal
        bootOrgName={bootOrgName}
        setBootOrgName={setBootOrgName}
        bootAdminEmail={bootAdminEmail}
        setBootAdminEmail={setBootAdminEmail}
        bootAdminPassword={bootAdminPassword}
        setBootAdminPassword={setBootAdminPassword}
        bootLoading={bootLoading}
        bootError={bootError}
        onBootstrap={handleBootstrap}
        toasts={toasts}
      />
    );
  }

  // Zero-Trust Auth Screen
  if (!selectedUser) {
    return (
      <AuthScreen
        authOrgs={authOrgs}
        authRoles={authRoles}
        onOrgChange={fetchRolesForOrg}
        authError={authError}
        setAuthError={setAuthError}
        authLoading={authLoading}
        onLogin={handleLogin}
        onSignup={handleSignup}
        toasts={toasts}
      />
    );
  }

  return (
    <>
      <div className="min-h-screen bg-background text-on-surface">
      {/* Sidebar Navigation */}
      <Sidebar
        activeView={activeView}
        setActiveView={setActiveView}
        auditCount={auditEvents.length}
        approvalsCount={approvals.length}
        selectedUser={selectedUser}
        users={users}
        onSelectUser={u => {
          setSelectedUser(u);
          selectedUserRef.current = u;
          localStorage.setItem('govrag_session', JSON.stringify(u));
          addToast(`Switched persona to ${u.email} (${u.role})`, 'info');
          fetchAllData(u);
        }}
      />

      {/* Main Workspace Area */}
      <div className="pl-[260px] flex flex-col min-h-screen">
        <Navbar
          activeView={activeView}
          viewTitles={viewTitles}
          searchQuery={searchQuery}
          setSearchQuery={setSearchQuery}
          searchInputRef={searchInputRef}
          selectedUser={selectedUser}
          onLogout={handleLogout}
        />

        <main className={`pt-20 px-6 sm:px-8 ${activeView === 'query' ? 'pb-4 h-[calc(100vh-1rem)] overflow-hidden' : 'pb-12'} flex-1 w-full`}>
          {activeView === 'overview' && (
            <OverviewView
              kbs={kbs}
              selectedUser={selectedUser}
              totalEntries={totalEntries}
              approvals={approvals}
              auditEvents={auditEvents}
              verifyStatus={verifyStatus}
              searchQuery={searchQuery}
              onOpenCreateKB={() => setIsCreateModalOpen(true)}
              onNavigateToAudit={() => setActiveView('audit')}
            />
          )}

          {activeView === 'kb' && (
            <KBsView
              kbs={kbs}
              searchQuery={searchQuery}
              onOpenExplorer={handleOpenExplorer}
              onOpenSubmitDoc={kbId => {
                if (kbId) setDocKbId(kbId);
                setIsSubmitDocOpen(true);
              }}
              onOpenCreateKB={() => setIsCreateModalOpen(true)}
            />
          )}

          {activeView === 'roles' && (
            <RolesView
              rolesMatrix={rolesMatrix}
              searchQuery={searchQuery}
              selectedUser={selectedUser}
              onOpenCreateRole={() => setIsCreateRoleOpen(true)}
              onCopyRoleKey={copyToClipboard}
              onRegenerateKey={handleRegenerateKey}
            />
          )}

          {activeView === 'audit' && (
            <AuditView
              auditEvents={auditEvents}
              verifyStatus={verifyStatus}
              searchQuery={searchQuery}
              selectedUser={selectedUser}
              isVerifying={isVerifying}
              onVerifyChain={handleVerifyChain}
            />
          )}

          {activeView === 'approvals' && (
            <ApprovalsView
              approvals={approvals}
              searchQuery={searchQuery}
              selectedUser={selectedUser}
              approvalActionLoading={approvalActionLoading}
              approvalError={approvalError}
              onOpenSubmitDoc={() => {
                if (kbs.length > 0 && !docKbId) setDocKbId(kbs[0].id);
                setIsSubmitDocOpen(true);
              }}
              onOpenEsignModal={handleOpenEsignModal}
              onOpenDiff={handleOpenDiff}
              onDecision={handleApprovalDecision}
            />
          )}

          {activeView === 'query' && (
            <QueryView
              kbs={selectedUser?.is_org_admin ? kbs : userAuthorizedKbs}
              selectedKBs={selectedKBs}
              toggleKBSelection={toggleKBSelection}
              selectedUser={selectedUser}
              chatLog={chatLog}
              chatInput={chatInput}
              setChatInput={setChatInput}
              isQuerying={isQuerying}
              onSendQuery={handleSendQuery}
            />
          )}
        </main>
      </div>
    </div>

    {/* Global Modals (Rendered outside CSS grid shell) */}
      <ProvisionKBModal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        newKbName={newKbName}
        setNewKbName={setNewKbName}
        newKbDesc={newKbDesc}
        setNewKbDesc={setNewKbDesc}
        newKbWriteMode={newKbWriteMode}
        setNewKbWriteMode={setNewKbWriteMode}
        isProvisioning={isProvisioning}
        onCreateKB={handleCreateKB}
      />

      <SubKBExplorerModal
        selectedExplorerKb={selectedExplorerKb}
        onClose={() => setSelectedExplorerKb(null)}
        explorerTab={explorerTab}
        setExplorerTab={setExplorerTab}
        explorerData={explorerData}
        isExplorerLoading={isExplorerLoading}
        isAdmin={Boolean(selectedUser?.is_org_admin)}
        onRevertVersion={handleRevertVersion}
      />

      <IngestionStudioModal
        isOpen={isSubmitDocOpen}
        onClose={() => setIsSubmitDocOpen(false)}
        kbs={selectedUser?.is_org_admin ? kbs : (userAuthorizedKbs.length > 0 ? userAuthorizedKbs : kbs)}
        selectedUser={selectedUser}
        defaultKbId={docKbId || selectedExplorerKb?.id}
        onSuccess={(msg, isApprovalPending) => {
          addToast(msg, 'success');
          if (isApprovalPending) {
            setActiveView('approvals');
          }
          fetchAllData();
        }}
        onError={err => addToast(err, 'error')}
      />

      <DiffViewerModal
        selectedDiffItem={selectedDiffItem}
        onClose={() => setSelectedDiffItem(null)}
        selectedUser={selectedUser}
        approvalActionLoading={approvalActionLoading}
        onDecision={handleApprovalDecision}
      />

      <EsignModal
        isOpen={isEsignOpen}
        onClose={() => setIsEsignOpen(false)}
        esignTarget={esignTarget}
        esignMeaning={esignMeaning}
        setEsignMeaning={setEsignMeaning}
        esignComment={esignComment}
        setEsignComment={setEsignComment}
        esignPassword={esignPassword}
        setEsignPassword={setEsignPassword}
        esignLoading={esignLoading}
        esignError={esignError}
        onExecuteEsign={handleExecuteEsignApproval}
      />

      <CreateRoleModal
        isOpen={isCreateRoleOpen}
        onClose={() => setIsCreateRoleOpen(false)}
        kbs={kbs}
        allowedKbs={newRoleAllowedKbs}
        setAllowedKbs={setNewRoleAllowedKbs}
        newRoleName={newRoleName}
        setNewRoleName={setNewRoleName}
        newRoleDesc={newRoleDesc}
        setNewRoleDesc={setNewRoleDesc}
        newRoleReadOnly={newRoleReadOnly}
        setNewRoleReadOnly={setNewRoleReadOnly}
        newRoleDirectPush={newRoleDirectPush}
        setNewRoleDirectPush={setNewRoleDirectPush}
        newRoleApprovalWrite={newRoleApprovalWrite}
        setNewRoleApprovalWrite={setNewRoleApprovalWrite}
        newRoleViewAudit={newRoleViewAudit}
        setNewRoleViewAudit={setNewRoleViewAudit}
        isCreatingRole={isCreatingRole}
        onCreateCustomRole={handleCreateCustomRole}
      />

      <ToastContainer toasts={toasts} />
    </>
  );
}
