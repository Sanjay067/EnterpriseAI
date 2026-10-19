import { useState } from 'react';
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
  Terminal
} from 'lucide-react';

interface KBStatus {
  id: string;
  name: string;
  department: string;
  subKBs: { type: string; count: number }[];
  authEpoch: number;
  status: 'active' | 'suspended';
}

const SEED_KBS: KBStatus[] = [
  {
    id: 'kb-exam-01',
    name: 'Exam Cell Knowledge Base',
    department: 'Academic Affairs',
    subKBs: [
      { type: 'document', count: 142 },
      { type: 'structured_records', count: 520 },
      { type: 'transaction_logs', count: 1840 },
    ],
    authEpoch: 3,
    status: 'active',
  },
  {
    id: 'kb-placement-02',
    name: 'Placement Cell Knowledge Base',
    department: 'Career Services',
    subKBs: [
      { type: 'document', count: 88 },
      { type: 'structured_records', count: 910 },
      { type: 'transaction_logs', count: 3410 },
    ],
    authEpoch: 5,
    status: 'active',
  },
  {
    id: 'kb-faculty-03',
    name: 'Faculty & HR Knowledge Base',
    department: 'Administration',
    subKBs: [
      { type: 'document', count: 215 },
      { type: 'structured_records', count: 310 },
      { type: 'transaction_logs', count: 890 },
    ],
    authEpoch: 2,
    status: 'active',
  },
  {
    id: 'kb-student-04',
    name: 'Student Services Knowledge Base',
    department: 'Dean of Students',
    subKBs: [
      { type: 'document', count: 320 },
      { type: 'structured_records', count: 1450 },
      { type: 'transaction_logs', count: 4210 },
    ],
    authEpoch: 4,
    status: 'active',
  },
  {
    id: 'kb-research-05',
    name: 'Research Lab Knowledge Base',
    department: 'R&D Division',
    subKBs: [
      { type: 'document', count: 512 },
      { type: 'structured_records', count: 180 },
      { type: 'transaction_logs', count: 620 },
    ],
    authEpoch: 1,
    status: 'active',
  },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<'kbs' | 'audit' | 'pipeline'>('kbs');
  const [kbs] = useState<KBStatus[]>(SEED_KBS);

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
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Governed RAG & Heterogeneous Memory</p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <div className="badge badge-emerald">
            <CheckCircle2 size={12} />
            RLS Enforcement Active
          </div>
          <div className="badge badge-indigo">
            <KeyRound size={12} />
            Pre-Auth Gate Strict
          </div>
        </div>
      </header>

      {/* Main Workspace */}
      <main style={{ flex: 1, padding: '2rem', maxWidth: '1440px', width: '100%', margin: '0 auto' }}>
        {/* Architecture Metrics Row */}
        <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem', marginBottom: '2rem' }}>
          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Pre-Auth Gate</span>
              <Lock size={16} color="var(--accent-primary)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>100% Parameterized</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>SET LOCAL app.user_id + app.org_id injected via trusted session</p>
          </div>

          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Three Sub-KB Agents</span>
              <Cpu size={16} color="var(--accent-emerald)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>Document · Record · Log</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Independent retrieval workers strictly isolated by sub-KB type</p>
          </div>

          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Release Protocol</span>
              <Activity size={16} color="var(--accent-amber)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>2-Txn Advisory Lock</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Linearized release decisions serialize against concurrent revocations</p>
          </div>

          <div className="glass-panel" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Tamper-Evident Audit</span>
              <History size={16} color="var(--accent-cyan)" />
            </div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>SHA-256 Hash Chain</div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Row-locked head with externally signed cryptographic checkpoints</p>
          </div>
        </section>

        {/* Tab Selector */}
        <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1.5rem' }}>
          <button 
            className={`btn ${activeTab === 'kbs' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('kbs')}
          >
            <Database size={16} />
            Logical Knowledge Bases ({kbs.length})
          </button>
          <button 
            className={`btn ${activeTab === 'pipeline' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('pipeline')}
          >
            <Layers size={16} />
            Retrieval Pipeline (ADR 002)
          </button>
          <button 
            className={`btn ${activeTab === 'audit' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('audit')}
          >
            <Terminal size={16} />
            Audit Chain & Invariant Matrix
          </button>
        </div>

        {/* Knowledge Bases Explorer */}
        {activeTab === 'kbs' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1.5rem' }}>
            {kbs.map(kb => (
              <div key={kb.id} className="glass-panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>{kb.name}</h3>
                    <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{kb.department}</p>
                  </div>
                  <span className="badge badge-emerald">{kb.status}</span>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.5rem', background: 'rgba(0, 0, 0, 0.25)', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                      <FileText size={12} />
                      Docs
                    </div>
                    <div style={{ fontSize: '1rem', fontWeight: 600 }}>{kb.subKBs[0].count}</div>
                  </div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                      <Table size={12} />
                      Records
                    </div>
                    <div style={{ fontSize: '1rem', fontWeight: 600 }}>{kb.subKBs[1].count}</div>
                  </div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                      <Activity size={12} />
                      Logs
                    </div>
                    <div style={{ fontSize: '1rem', fontWeight: 600 }}>{kb.subKBs[2].count}</div>
                  </div>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '0.5rem', borderTop: '1px solid var(--border-subtle)', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  <span>Auth Epoch: <strong style={{ color: 'var(--text-primary)' }}>{kb.authEpoch}</strong></span>
                  <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)' }}>{kb.id}</span>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Pipeline Tab */}
        {activeTab === 'pipeline' && (
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '1rem' }}>Two-Transaction Boundary (ADR 002)</h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr auto 1fr auto 1fr', alignItems: 'center', gap: '1rem', margin: '2rem 0' }}>
              <div style={{ background: 'rgba(99, 102, 241, 0.1)', border: '1px solid rgba(99, 102, 241, 0.3)', padding: '1.25rem', borderRadius: 'var(--radius-md)' }}>
                <div style={{ fontWeight: 600, color: '#818cf8', marginBottom: '0.5rem' }}>Transaction 1: Scoped Retrieval</div>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>REPEATABLE READ isolation. Sets context, pre-authorizes target KBs, retrieves chunks with RLS, snapshots auth epochs, writes retrieval audit, then commits.</p>
              </div>

              <div style={{ color: 'var(--text-muted)', fontWeight: 700 }}>➔</div>

              <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', padding: '1.25rem', borderRadius: 'var(--radius-md)' }}>
                <div style={{ fontWeight: 600, color: '#34d399', marginBottom: '0.5rem' }}>LLM Call (Zero DB Locks)</div>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Compiled evidence prompt submitted to LLM or deterministic cache. No database connections or locks held during inference.</p>
              </div>

              <div style={{ color: 'var(--text-muted)', fontWeight: 700 }}>➔</div>

              <div style={{ background: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.3)', padding: '1.25rem', borderRadius: 'var(--radius-md)' }}>
                <div style={{ fontWeight: 600, color: '#fbbf24', marginBottom: '0.5rem' }}>Transaction 2: Release Decision</div>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>READ COMMITTED with SHARED advisory locks. Revalidates evidence active status, read grants, and epoch counters. Releases or withholds answer.</p>
              </div>
            </div>
          </div>
        )}

        {/* Audit Tab */}
        {activeTab === 'audit' && (
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '1rem' }}>Invariants & Security Verification</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
              {[
                { id: 'I1', title: 'Scope', desc: 'Only data from authorized active KBs is returned' },
                { id: 'I2', title: 'Currency', desc: 'Only current approved versions are retrievable' },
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
