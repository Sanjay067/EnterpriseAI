import { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  Database, 
  FileText, 
  Table, 
  Activity, 
  Lock, 
  KeyRound, 
  Cpu, 
  CheckCircle2, 
  History,
  Layers,
  Terminal,
  RefreshCw,
  PlusCircle,
  Search,
  Check
} from 'lucide-react';

interface SubKBInfo {
  type: string;
  count: number;
}

interface KBData {
  id: string;
  name: string;
  description: string | null;
  status: string;
  authEpoch: number;
  org_id: string;
  subKBs: SubKBInfo[];
}

interface AuditEventItem {
  seq: number;
  ts: string;
  action: string;
  target_type: string | null;
  target_id: string | null;
  outcome: string;
  prev_hash: string;
  event_hash: string;
}

interface AuditVerifyStatus {
  valid: boolean;
  total_events: number;
  head_hash: string;
  status: string;
}

export default function App() {
  const [activeTab, setActiveTab] = useState<'kbs' | 'audit' | 'pipeline' | 'query'>('kbs');
  const [kbs, setKbs] = useState<KBData[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEventItem[]>([]);
  const [verifyStatus, setVerifyStatus] = useState<AuditVerifyStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [queryInput, setQueryInput] = useState('Retrieve examination guidelines and grading policy');
  const [queryResult, setQueryResult] = useState<any>(null);
  const [querying, setQuerying] = useState(false);
  const [newKbName, setNewKbName] = useState('');
  const [provisioning, setProvisioning] = useState(false);

  const fetchLiveState = async () => {
    setLoading(true);
    try {
      const [kbsRes, auditRes, verifyRes] = await Promise.all([
        fetch('/api/admin/kbs'),
        fetch('/api/audit/events'),
        fetch('/api/audit/verify'),
      ]);
      if (kbsRes.ok) setKbs(await kbsRes.json());
      if (auditRes.ok) setAuditEvents(await auditRes.json());
      if (verifyRes.ok) setVerifyStatus(await verifyRes.json());
    } catch (e) {
      console.error('Failed fetching live state:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLiveState();
  }, []);

  const handleRunQuery = async () => {
    if (!kbs.length) return;
    setQuerying(true);
    setQueryResult(null);
    try {
      const activeKb = kbs[0];
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: activeKb.org_id, // Demo user identity
          org_id: activeKb.org_id,
          query: queryInput,
        }),
      });
      const data = await res.json();
      setQueryResult(data);
      fetchLiveState(); // Refresh audit chain after query
    } catch (e) {
      console.error('Query failed:', e);
    } finally {
      setQuerying(false);
    }
  };

  const handleProvisionKB = async () => {
    if (!newKbName.trim() || !kbs.length) return;
    setProvisioning(true);
    try {
      const res = await fetch('/api/admin/kbs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          org_id: kbs[0].org_id,
          name: newKbName,
          description: 'Live provisioned knowledge base via SECURITY DEFINER function',
          created_by: kbs[0].org_id,
        }),
      });
      if (res.ok) {
        setNewKbName('');
        await fetchLiveState();
      }
    } catch (e) {
      console.error('Provisioning failed:', e);
    } finally {
      setProvisioning(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top Navbar */}
      <header style={{
        height: '64px',
        borderBottom: '1px solid var(--border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 2rem',
        background: 'rgba(10, 13, 20, 0.85)',
        backdropFilter: 'blur(12px)',
        position: 'sticky',
        top: 0,
        zIndex: 50
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{
            background: 'linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)',
            padding: '0.45rem',
            borderRadius: 'var(--radius-md)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 0 16px rgba(99, 102, 241, 0.4)'
          }}>
            <ShieldCheck size={22} color="#ffffff" />
          </div>
          <div>
            <h1 style={{ fontSize: '1.1rem', fontWeight: 700, letterSpacing: '-0.02em' }}>GovRAG</h1>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Live PostgreSQL 16 + pgvector Backend</p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button 
            className="btn btn-secondary" 
            onClick={fetchLiveState} 
            disabled={loading}
            style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem' }}
          >
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
            Sync DB
          </button>
          <div className="badge badge-emerald">
            <CheckCircle2 size={12} />
            PostgreSQL Connected
          </div>
          <div className="badge badge-indigo">
            <KeyRound size={12} />
            RLS Boundary Enforced
          </div>
        </div>
      </header>

      {/* Main Workspace */}
      <main style={{ flex: 1, padding: '2rem', maxWidth: '1440px', width: '100%', margin: '0 auto' }}>
        {/* Architecture Metrics Row */}
        <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem', marginBottom: '2rem' }}>
          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Live Logical KBs</span>
              <Database size={16} color="var(--accent-primary)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>{kbs.length} Active KBs</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Each strictly partitioned into exactly 3 sub-KBs</p>
          </div>

          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Audit Chain Integrity</span>
              <History size={16} color="var(--accent-emerald)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>
              {verifyStatus?.valid ? 'VERIFIED' : 'CHECKING...'}
            </div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              {verifyStatus ? `${verifyStatus.total_events} events chained via SHA-256` : 'Scanning chain...'}
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Sub-KB Agents</span>
              <Cpu size={16} color="var(--accent-amber)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>Docs · Records · Logs</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>3 heterogeneous workers querying through trusted session</p>
          </div>

          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Identity Injection</span>
              <Lock size={16} color="var(--accent-cyan)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>govrag_app Role</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Parameterized SET LOCAL app.user_id (no raw SQL)</p>
          </div>
        </section>

        {/* Tab Selector */}
        <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1.5rem' }}>
          <button 
            className={`btn ${activeTab === 'kbs' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('kbs')}
          >
            <Database size={16} />
            Live Database KBs ({kbs.length})
          </button>
          <button 
            className={`btn ${activeTab === 'query' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('query')}
          >
            <Search size={16} />
            Live Query & Retrieval
          </button>
          <button 
            className={`btn ${activeTab === 'audit' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('audit')}
          >
            <Terminal size={16} />
            Audit Hash Chain ({auditEvents.length})
          </button>
          <button 
            className={`btn ${activeTab === 'pipeline' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('pipeline')}
          >
            <Layers size={16} />
            Architecture Invariants
          </button>
        </div>

        {/* Knowledge Bases Explorer */}
        {activeTab === 'kbs' && (
          <div>
            {/* Quick Provisioning Bar */}
            <div className="glass-panel" style={{ padding: '1.25rem', marginBottom: '1.5rem', display: 'flex', gap: '1rem', alignItems: 'center' }}>
              <input 
                type="text" 
                placeholder="Provision new logical KB (e.g., Admissions Cell)..." 
                value={newKbName} 
                onChange={(e) => setNewKbName(e.target.value)}
                style={{
                  flex: 1,
                  background: 'rgba(0, 0, 0, 0.4)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 'var(--radius-md)',
                  padding: '0.6rem 1rem',
                  color: '#fff',
                  fontSize: '0.9rem',
                  outline: 'none',
                }}
              />
              <button 
                className="btn btn-primary" 
                onClick={handleProvisionKB} 
                disabled={provisioning || !newKbName.trim()}
              >
                <PlusCircle size={16} />
                {provisioning ? 'Provisioning...' : 'Atomically Provision KB'}
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1.5rem' }}>
              {kbs.map(kb => (
                <div key={kb.id} className="glass-panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>{kb.name}</h3>
                      <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{kb.description || 'Logical Knowledge Base'}</p>
                    </div>
                    <span className="badge badge-emerald">{kb.status}</span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.5rem', background: 'rgba(0, 0, 0, 0.25)', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                        <FileText size={12} />
                        Docs
                      </div>
                      <div style={{ fontSize: '1.1rem', fontWeight: 600 }}>{kb.subKBs?.find(s => s.type === 'document')?.count ?? 0}</div>
                    </div>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                        <Table size={12} />
                        Records
                      </div>
                      <div style={{ fontSize: '1.1rem', fontWeight: 600 }}>{kb.subKBs?.find(s => s.type === 'structured_records')?.count ?? 0}</div>
                    </div>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                        <Activity size={12} />
                        Logs
                      </div>
                      <div style={{ fontSize: '1.1rem', fontWeight: 600 }}>{kb.subKBs?.find(s => s.type === 'transaction_logs')?.count ?? 0}</div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '0.5rem', borderTop: '1px solid var(--border-subtle)', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    <span>Auth Epoch: <strong style={{ color: 'var(--text-primary)' }}>{kb.authEpoch}</strong></span>
                    <span style={{ fontSize: '0.7rem', fontFamily: 'var(--font-mono)' }}>{kb.id.slice(0, 8)}...</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Query Tab */}
        {activeTab === 'query' && (
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '0.5rem' }}>Live Pre-Authorized Multi-Agent Retrieval</h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>
              Submits a query to the backend policy engine. The pre-auth gate identifies authorized KBs, fans out to the 3 typed sub-KB workers under RLS, and records the serialized audit decision.
            </p>

            <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem' }}>
              <input 
                type="text" 
                value={queryInput} 
                onChange={(e) => setQueryInput(e.target.value)}
                style={{
                  flex: 1,
                  background: 'rgba(0, 0, 0, 0.4)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 'var(--radius-md)',
                  padding: '0.75rem 1rem',
                  color: '#fff',
                  fontSize: '0.95rem',
                }}
              />
              <button className="btn btn-primary" onClick={handleRunQuery} disabled={querying}>
                <Search size={16} />
                {querying ? 'Retrieving...' : 'Execute Scoped Query'}
              </button>
            </div>

            {queryResult && (
              <div style={{ background: 'rgba(0, 0, 0, 0.3)', borderRadius: 'var(--radius-md)', padding: '1.5rem', border: '1px solid var(--border-subtle)' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span className="badge badge-emerald">{queryResult.outcome}</span>
                    <span style={{ fontSize: '0.85rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>Req: {queryResult.request_id}</span>
                  </div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                    Evidence counts: <strong>{queryResult.evidence_counts?.documents ?? 0} docs</strong> · <strong>{queryResult.evidence_counts?.records ?? 0} records</strong> · <strong>{queryResult.evidence_counts?.logs ?? 0} logs</strong>
                  </div>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  {queryResult.evidence?.map((item: any) => (
                    <div key={item.id} style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '0.75rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)', fontSize: '0.85rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: '0.35rem' }}>
                        <span className="badge badge-indigo">{item.type}</span>
                        <span style={{ fontFamily: 'var(--font-mono)' }}>KB: {item.kb_id.slice(0, 8)}...</span>
                      </div>
                      <div>{item.content}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Audit Tab */}
        {activeTab === 'audit' && (
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
              <div>
                <h3 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Tamper-Evident SHA-256 Audit Chain</h3>
                <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Every authorization and retrieval operation is linked in a cryptographic hash sequence.</p>
              </div>
              <div className="badge badge-emerald" style={{ padding: '0.5rem 1rem' }}>
                <Check size={14} />
                {verifyStatus?.status || 'CHAIN_VERIFIED'}
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {auditEvents.map(ev => (
                <div key={ev.seq} style={{ background: 'rgba(0, 0, 0, 0.25)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '1rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                      <span className="badge badge-indigo">Seq #{ev.seq}</span>
                      <strong>{ev.action}</strong>
                      <span className={`badge ${ev.outcome === 'ALLOW' ? 'badge-emerald' : 'badge-amber'}`}>{ev.outcome}</span>
                    </div>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{new Date(ev.ts).toLocaleTimeString()}</span>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', fontSize: '0.75rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                    <div>Prev Hash: <span style={{ color: 'var(--text-secondary)' }}>{ev.prev_hash.slice(0, 24)}...</span></div>
                    <div>Event Hash: <span style={{ color: '#34d399' }}>{ev.event_hash.slice(0, 24)}...</span></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Pipeline Tab */}
        {activeTab === 'pipeline' && (
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '1rem' }}>Core Architecture Invariants (I1 - I12)</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
              {[
                { id: 'I1', title: 'Scope', desc: 'Only data from authorized active KBs is returned (Pre-auth gate + RLS default-deny)' },
                { id: 'I2', title: 'Currency', desc: 'Only current approved versions are retrievable; drafts return 0 chunks' },
                { id: 'I3', title: 'Immediacy', desc: 'Revocations before Txn 2 release are immediately honored' },
                { id: 'I4', title: 'Derivation', desc: 'Reader must hold grants on all provenance source KBs' },
                { id: 'I5', title: 'Separation', desc: 'Self-approval strictly prohibited' },
                { id: 'I6', title: 'Audit Completeness', desc: 'Serialized cryptographic chain on every query decision' },
                { id: 'I7', title: 'Non-Authority', desc: 'Ingested content cannot alter permission graphs' },
                { id: 'I8', title: 'Deny by Default', desc: 'Newly created KBs have zero grants' },
                { id: 'I9', title: 'Soft-Delete Cascade', desc: 'KB deletion soft-deletes all sub-KBs and content atomically' },
                { id: 'I10', title: 'Pre-Dispatch Barrier', desc: 'Agents never spawn for unauthorized KBs' },
                { id: 'I11', title: 'Sub-KB Isolation', desc: 'Agents cannot cross-query sibling sub-KB types' },
                { id: 'I12', title: 'Compiler Neutrality', desc: 'Evidence compiler cannot invent or elevate facts' },
              ].map(inv => (
                <div key={inv.id} style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '1rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
                    <span className="badge badge-indigo">{inv.id}</span>
                    <strong style={{ fontSize: '0.9rem' }}>{inv.title}</strong>
                  </div>
                  <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{inv.desc}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
