import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiClient from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { usePolling } from '../hooks/usePolling';
import { Play, Pause, Settings, RefreshCw, Plus, Layers, Zap, AlertTriangle, CheckCircle, Clock } from 'lucide-react';
import { useOrg } from '../context/OrgContext';
import { formatIST } from '../utils/formatters';

const StatCard = ({ label, value, color, icon: Icon, delay = 0 }) => (
  <div className={`stat-card ${color}`} style={{ animationDelay: `${delay}ms` }}>
    <div className="stat-card-icon"><Icon size={20} /></div>
    <div className="stat-card-value">{value ?? '—'}</div>
    <div className="stat-card-label">{label}</div>
  </div>
);

const QueueExplorer = () => {
  const [queues, setQueues] = useState([]);
  const [selectedQueue, setSelectedQueue] = useState(null);
  const [queueStats, setQueueStats] = useState({});
  const [statusFilter, setStatusFilter] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { activeOrg, loading: orgLoading } = useOrg();

  const fetchQueues = async () => {
    if (!activeOrg) return;
    try {
      const res = await apiClient.get(`/projects?org_id=${activeOrg.id}`);
      if (res.data.length > 0) {
        const pId = res.data[0].id;
        const qRes = await apiClient.get(`/queues?project_id=${pId}&org_id=${activeOrg.id}`);
        setQueues(qRes.data);
        if (!selectedQueue && qRes.data.length > 0) setSelectedQueue(qRes.data[0].id);
        // fetch stats per queue
        qRes.data.forEach(async q => {
          try {
            const s = await apiClient.get(`/queues/${q.id}?org_id=${activeOrg.id}`);
            setQueueStats(prev => ({ ...prev, [q.id]: s.data }));
          } catch {}
        });
      } else {
        setQueues([]);
      }
    } catch (e) {}
  };

  useEffect(() => { if (!orgLoading) fetchQueues(); }, [activeOrg, orgLoading]);

  const fetchJobs = async () => {
    if (!selectedQueue || !activeOrg) return { items: [] };
    const params = new URLSearchParams({ org_id: activeOrg.id, queue_id: selectedQueue, limit: '25' });
    if (statusFilter) params.append('status_filter', statusFilter);
    const res = await apiClient.get(`/jobs?${params}`);
    return res.data;
  };

  const { data: jobsData, refetch } = usePolling(fetchJobs, 4000);

  const togglePause = async (queue, e) => {
    e.stopPropagation();
    try {
      const action = queue.is_paused ? 'resume' : 'pause';
      await apiClient.post(`/queues/${queue.id}/${action}?org_id=${activeOrg.id}`);
      fetchQueues();
    } catch {}
  };

  const submitJob = async (fail = false) => {
    if (submitting) return;
    setSubmitting(true);
    try {
      await apiClient.post(`/jobs?org_id=${activeOrg.id}`, {
        queue_id: selectedQueue,
        payload: fail ? { action: 'test_failing_task', fail: true } : { action: 'test_task', sleep: 2 },
        ...(fail ? { max_attempts: 1 } : {}),
      });
      refetch();
    } catch {}
    setSubmitting(false);
  };

  const selectedQueueData = queues.find(q => q.id === selectedQueue);
  const stats = queueStats[selectedQueue] || {};
  const totalJobs = (stats.depth || 0) + (stats.in_flight || 0) + (stats.completed_count || 0);

  return (
    <div>
      {/* Header */}
      <div className="header-actions">
        <div className="page-title">
          <h1>Queues</h1>
          <p>Manage job queues and monitor live execution</p>
        </div>
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          {selectedQueue && (
            <>
              <button className="btn btn-secondary btn-sm" onClick={() => submitJob(false)} disabled={submitting}>
                <Zap size={14} /> Test Job
              </button>
              <button className="btn btn-danger btn-sm" onClick={() => submitJob(true)} disabled={submitting}>
                <AlertTriangle size={14} /> Failing Job
              </button>
            </>
          )}
          <button className="btn btn-secondary btn-sm" onClick={fetchQueues}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* Queue Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
        {queues.length === 0 && (
          <div className="card" style={{ gridColumn: '1/-1' }}>
            <div className="empty-state">
              <div className="empty-state-icon"><Layers size={32} /></div>
              <h3>No Queues Found</h3>
              <p>Create a project and queue via the API to get started.</p>
            </div>
          </div>
        )}
        {queues.map((q, i) => {
          const s = queueStats[q.id] || {};
          const inFlight = s.in_flight || 0;
          const capacity = q.concurrency_limit || 1;
          const utilization = Math.min(100, Math.round((inFlight / capacity) * 100));
          return (
            <div
              key={q.id}
              className={`queue-card ${selectedQueue === q.id ? 'selected' : ''}`}
              onClick={() => setSelectedQueue(q.id)}
              style={{ animationDelay: `${i * 60}ms`, animation: 'slide-up 0.4s ease backwards' }}
            >
              <div className="queue-card-header">
                <div>
                  <div className="queue-card-name">{q.name}</div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
                    Priority {q.priority} · Concurrency {q.concurrency_limit}
                  </div>
                </div>
                <div className="queue-card-actions">
                  <button className="btn-link" title={q.is_paused ? 'Resume' : 'Pause'} onClick={e => togglePause(q, e)}>
                    {q.is_paused ? <Play size={15} color="var(--accent-emerald)" /> : <Pause size={15} />}
                  </button>
                  <Link to={`/queues/${q.id}/config`} className="btn-link" onClick={e => e.stopPropagation()} title="Configure">
                    <Settings size={15} />
                  </Link>
                </div>
              </div>

              {/* Inline stats row */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', marginBottom: '0.75rem' }}>
                {[
                  { label: 'Queued', val: s.depth ?? '—', color: 'var(--accent-blue)' },
                  { label: 'Running', val: s.in_flight ?? '—', color: 'var(--accent-amber)' },
                  { label: 'Done', val: s.completed_count ?? '—', color: 'var(--accent-emerald)' },
                ].map(({ label, val, color }) => (
                  <div key={label} style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 8, padding: '0.5rem 0.4rem', textAlign: 'center' }}>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color }}>{val}</div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>{label}</div>
                  </div>
                ))}
              </div>

              {/* Utilization bar */}
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: 'var(--text-muted)', marginBottom: '0.35rem' }}>
                <span>Utilization</span>
                <span>{utilization}%</span>
              </div>
              <div className="progress-bar">
                <div className="progress-fill blue" style={{ width: `${utilization}%` }} />
              </div>

              {q.is_paused && (
                <div style={{ marginTop: '0.6rem', display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.75rem', color: 'var(--accent-amber)', fontWeight: 600 }}>
                  <Pause size={11} /> PAUSED
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Stats Row for selected queue */}
      {selectedQueue && (
        <div className="stats-grid" style={{ gridTemplateColumns: 'repeat(5, 1fr)' }}>
          <StatCard label="Queued" value={stats.depth} color="blue" icon={Clock} delay={0} />
          <StatCard label="In Flight" value={stats.in_flight} color="amber" icon={Zap} delay={60} />
          <StatCard label="Completed" value={stats.completed_count} color="green" icon={CheckCircle} delay={120} />
          <StatCard label="Failed" value={stats.failed_count} color="red" icon={AlertTriangle} delay={180} />
          <StatCard label="Dead Letters" value={stats.dlq_count} color="red" icon={AlertTriangle} delay={240} />
        </div>
      )}

      {/* Jobs Table */}
      {selectedQueue && (
        <div className="card" style={{ padding: 0 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1.25rem 1.5rem', borderBottom: '1px solid var(--border)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <h2 style={{ margin: 0, fontSize: '1rem' }}>
                Jobs — <span style={{ color: 'var(--text-secondary)', fontWeight: 400 }}>{selectedQueueData?.name}</span>
              </h2>
            </div>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              <select
                className="input-field"
                style={{ width: 140, padding: '0.4rem 0.75rem', fontSize: '0.82rem' }}
                value={statusFilter}
                onChange={e => { setStatusFilter(e.target.value); refetch(); }}
              >
                <option value="">All Status</option>
                {['queued', 'claimed', 'running', 'completed', 'failed', 'dead_letter'].map(s => (
                  <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
                ))}
              </select>
              <button className="btn btn-secondary btn-sm" onClick={refetch}><RefreshCw size={13} /></button>
            </div>
          </div>

          <div className="table-container" style={{ border: 'none', borderRadius: 0 }}>
            <table>
              <thead>
                <tr>
                  <th>Job ID</th>
                  <th>Status</th>
                  <th>Priority</th>
                  <th>Attempt</th>
                  <th>Scheduled</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {jobsData?.items?.map(job => (
                  <tr key={job.id}>
                    <td>
                      <Link to={`/queues/${selectedQueue}/jobs/${job.id}`} style={{ color: 'var(--accent-blue)', fontFamily: 'JetBrains Mono, monospace', fontSize: '0.82rem', fontWeight: 500 }}>
                        {job.id.substring(0, 8)}…
                      </Link>
                    </td>
                    <td><StatusBadge status={job.status} /></td>
                    <td>
                      <span style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: 28, height: 28, borderRadius: 6, background: 'rgba(59,130,246,0.1)', color: 'var(--accent-blue)', fontSize: '0.82rem', fontWeight: 700 }}>
                        {job.priority}
                      </span>
                    </td>
                    <td>
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                        {job.attempt_number} <span style={{ color: 'var(--text-muted)' }}>/ {job.max_attempts || 3}</span>
                      </span>
                    </td>
                    <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{formatIST(job.scheduled_at)}</td>
                    <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{formatIST(job.created_at)}</td>
                  </tr>
                ))}
                {(!jobsData?.items || jobsData.items.length === 0) && (
                  <tr>
                    <td colSpan="6">
                      <div className="table-empty">
                        <Layers size={32} />
                        <p>No jobs found. Submit a test job above to get started.</p>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default QueueExplorer;
