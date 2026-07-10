import React from 'react';
import apiClient from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { usePolling } from '../hooks/usePolling';
import { RefreshCw, Server, Cpu, Activity, Wifi } from 'lucide-react';
import { formatIST } from '../utils/formatters';

const WorkerCard = ({ worker }) => {
  const isActive = worker.status === 'active';
  const isStale = worker.status === 'stale';

  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem', padding: '1.25rem', transition: 'all 0.25s', borderColor: isActive ? 'rgba(16,185,129,0.25)' : undefined }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{
            width: 40, height: 40, borderRadius: 10,
            background: isActive ? 'rgba(16,185,129,0.12)' : 'rgba(255,255,255,0.04)',
            border: `1px solid ${isActive ? 'rgba(16,185,129,0.25)' : 'var(--border)'}`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Server size={18} color={isActive ? 'var(--accent-emerald)' : 'var(--text-muted)'} />
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.95rem', color: 'var(--text-primary)', fontFamily: 'JetBrains Mono, monospace' }}>
              {worker.name}
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '0.15rem', fontFamily: 'monospace' }}>
              {worker.id.substring(0, 16)}…
            </div>
          </div>
        </div>
        <StatusBadge status={worker.status} />
      </div>

      {/* Metrics */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.75rem' }}>
        <div style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 8, padding: '0.65rem 0.875rem' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: '0.25rem' }}>Concurrency</div>
          <div style={{ fontSize: '1.3rem', fontWeight: 700, color: 'var(--accent-blue)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <Cpu size={14} /> {worker.concurrency}
          </div>
        </div>
        <div style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 8, padding: '0.65rem 0.875rem' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: '0.25rem' }}>Heartbeat</div>
          <div style={{ fontSize: '0.78rem', fontWeight: 500, color: isActive ? 'var(--accent-emerald)' : 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <Wifi size={13} /> {formatIST(worker.last_heartbeat_at) || '—'}
          </div>
        </div>
      </div>

      {/* Footer */}
      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
        <span>Registered: {formatIST(worker.registered_at) || '—'}</span>
        {isStale && <span style={{ color: 'var(--accent-amber)' }}>⚠ Stale — not sending heartbeats</span>}
      </div>
    </div>
  );
};

const WorkerMonitor = () => {
  const fetchWorkers = async () => {
    const res = await apiClient.get('/workers');
    return res.data;
  };

  const { data: workers, refetch } = usePolling(fetchWorkers, 5000);

  const active = workers?.filter(w => w.status === 'active').length ?? 0;
  const stale = workers?.filter(w => w.status === 'stale').length ?? 0;
  const total = workers?.length ?? 0;

  return (
    <div>
      <div className="header-actions">
        <div className="page-title">
          <h1>Workers Monitor</h1>
          <p>Live view of all worker nodes and their health status</p>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={refetch}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Summary Stats */}
      <div className="stats-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)', marginBottom: '2rem' }}>
        <div className="stat-card green" style={{ animationDelay: '0ms' }}>
          <div className="stat-card-icon"><Activity size={20} /></div>
          <div className="stat-card-value">{active}</div>
          <div className="stat-card-label">Active Workers</div>
        </div>
        <div className="stat-card amber" style={{ animationDelay: '60ms' }}>
          <div className="stat-card-icon"><Wifi size={20} /></div>
          <div className="stat-card-value">{stale}</div>
          <div className="stat-card-label">Stale Workers</div>
        </div>
        <div className="stat-card blue" style={{ animationDelay: '120ms' }}>
          <div className="stat-card-icon"><Server size={20} /></div>
          <div className="stat-card-value">{total}</div>
          <div className="stat-card-label">Total Workers</div>
        </div>
      </div>

      {/* Live Indicator */}
      {active > 0 && (
        <div className="alert alert-success" style={{ marginBottom: '1.5rem' }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--accent-emerald)', animation: 'pulse-glow 1.5s infinite', flexShrink: 0 }} />
          <span><strong>{active} worker{active > 1 ? 's' : ''} online</strong> — polling for jobs every second</span>
        </div>
      )}

      {/* Worker Cards Grid */}
      {(!workers || workers.length === 0) ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon"><Server size={36} /></div>
            <h3>No Workers Found</h3>
            <p>Start a worker container to see it register here. Workers auto-register on startup and send heartbeats every 15s.</p>
          </div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: '1.25rem' }}>
          {workers.map((worker, i) => (
            <div key={worker.id} style={{ animation: `slide-up 0.4s ease ${i * 80}ms backwards` }}>
              <WorkerCard worker={worker} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default WorkerMonitor;
