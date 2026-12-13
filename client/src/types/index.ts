export interface SubKBInfo {
  type: string;
  count: number;
}

export interface KBData {
  id: string;
  name: string;
  description: string | null;
  status: string;
  authEpoch: number;
  org_id: string;
  subKBs: SubKBInfo[];
  write_mode?: string;
}

export interface AuditEventItem {
  seq: number;
  ts: string;
  action: string;
  actor_id?: string | null;
  actor_email?: string | null;
  target_type: string | null;
  target_id: string | null;
  outcome: string;
  prev_hash: string;
  event_hash: string;
}

export interface AuditVerifyStatus {
  valid: boolean;
  total_events: number;
  head_hash: string;
  status: string;
}

export interface UserProfile {
  user_id: string;
  email: string;
  is_org_admin: boolean;
  org_id: string;
  org_name: string;
  role: string;
}

export interface RoleMatrixItem {
  role_id: string;
  name: string;
  description: string;
  is_system: boolean;
  access_key?: string;
  read_only: boolean;
  direct_push: boolean;
  approval_write: boolean;
  view_audit: boolean;
  allowed_kbs: string[];
  users_count: number;
}

export interface PendingApprovalItem {
  version_id: string;
  block_id: string;
  version_no: number;
  base_version_id?: string | null;
  title: string;
  content?: string;
  content_snippet: string;
  content_hash: string;
  author_id: string;
  author_email: string;
  kb_id: string;
  kb_name: string;
  created_at: string;
}

export interface ToastItem {
  id: string;
  type: 'success' | 'error' | 'info';
  message: string;
}

export interface AgentTraceStep {
  step: number;
  agent: string;
  plane: string;
  status: string;
  detail: string;
  kbs?: string[];
  variants?: string[];
}

export interface ChatMessage {
  sender: 'user' | 'bot';
  text: string;
  citations?: Array<{
    kb_name: string;
    id: string;
    similarity: number;
    hash: string;
    document_title?: string;
    content?: string;
  }>;
  agent_trace?: AgentTraceStep[];
  ts: string;
}

export interface ExplorerData {
  documents: Array<{
    version_id: string;
    block_id: string;
    title: string;
    type: string;
    version_no: number;
    status: string;
    is_current?: boolean;
    content_snippet: string;
    content_hash: string;
    author_email: string;
    chunks_count: number;
    created_at: string;
  }>;
  records: Array<{
    record_id: string;
    entity_type: string;
    identifier: string;
    attributes: Record<string, any>;
    status: string;
    created_at: string;
  }>;
  logs: Array<{
    event_id: string;
    event_type: string;
    target_identifier: string;
    actor_identifier: string;
    payload: Record<string, any>;
    created_at: string;
  }>;
}
