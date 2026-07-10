import React, { useState, useEffect } from 'react';
import apiClient from '../api/client';
import { usePolling } from '../hooks/usePolling';
import { useOrg } from '../context/OrgContext';
import { RefreshCw, BarChart2, Activity, CheckCircle, AlertTriangle, Zap, Clock } from 'lucide-react';

// Parse prometheus text format into a structured object
const parsePrometheus = (text) => {
  const metrics = {};
  if (!text) return metrics;
  const lines = text.split('\n');
  for (const line of lines) {
    if (line.startsWith('#') || !line.trim()) continue;
    const match = line.match(/^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{[^}]*\})?\s+([\d.e+-]+)/);
    if (match) metrics[match[1]] = parseFloat(match[2]);
  }
  return metrics;
};

const MiniBarChart = ({ data, color }) => {
  const max = Math.max(...data, 1);
  return (
    <div className="mini-bars">
      {data.map((v, i) => (
        <div key={i} className="mini-bar" style={{ height: `${Math.max(8, (v / max) * 100)}%`, background: color }} />
      ))}
    </div>
  );
};

const MetricCard = ({ title, value, unit, icon: Icon, color, subtitle, chartData }) => (
  <div className={`stat-card ${color}`} style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <div className="stat-card-icon"><Icon size={20} /></div>
      {chartData && (
        <MiniBarChart data={chartData} color={
          color === 'green' ? 'var(--accent-emerald)' :
          color === 'red' ? 'var(--accent-rose)' :
          color === 'amber' ? 'var(--accent-amber)' : 'var(--accent-blue)'
        } />
      )}
    </div>
    <div>
      <div className="stat-card-value">{value ?? '—'}<span style={{ fontSize: '0.9rem', fontWeight: 400, marginLeft: 4, color: 'var(--text-muted)' }}>{unit}</span></div>
      <div className="stat-card-label">{title}</div>
      {subtitle && <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>{subtitle}</div>}
    </div>
  </div>
);

const MetricsDashboard = () => {
  const { activeOrg } = useOrg();
  const [queueSummary, setQueueSummary] = useState({ queued: 0, running: 0, completed: 0, failed: 0, dlq: 0 });
  const [history, setHistory] = useState({ queued: [], completed: [], failed: [] });
  const [metricsRaw, setMetricsRaw] = useState('');

  const fetchMetrics = async () => {
    try {
      const res = await apiClient.get('/metrics', { responseType: 'text' });
      return res.data;
    } catch { return ''; }
  };

  const fetchQueueData = async () => {
    if (!activeOrg) return;
    try {
      const projRes = await apiClient.get(`/projects?org_id=${activeOrg.id}`);
      if (!projRes.data.length) return;
      const qRes = await apiClient.get(`/queues?project_id=${projRes.data[0].id}&org_id=${activeOrg.id}`);

      let totalQueued = 0, totalRunning = 0, totalCompleted = 0, totalFailed = 0, totalDlq = 0;
      for (const q of qRes.data) {
        try {
          const s = await apiClient.get(`/queues/${q.id}?org_id=${activeOrg.id}`);
          totalQueued += s.data.depth || 0;
          totalRunning += s.data.in_flight || 0;
          totalCompleted += s.data.completed_count || 0;
          totalFailed += s.data.failed_count || 0;
          totalDlq += s.data.dlq_count || 0;
        } catch {}
      }

      setQueueSummary({ queued: totalQueued, running: totalRunning, completed: totalCompleted, failed: totalFailed, dlq: totalDlq });
      setHistory(prev => ({
        queued: [...(prev.queued.slice(-11)), totalQueued],
        completed: [...(prev.completed.slice(-11)), totalCompleted],
        failed: [...(prev.failed.slice(-11)), totalFailed],
      }));
    } catch {}
  };

  const { data: rawData, refetch } = usePolling(fetchMetrics, 15000);
  useEffect(() => { if (rawData) setMetricsRaw(rawData); }, [rawData]);
  useEffect(() => { fetchQueueData(); }, [activeOrg]);

  // Poll queue data too
  usePolling(fetchQueueData, 5000);

  const promMetrics = parsePrometheus(metricsRaw);
  const cpuTime = promMetrics['process_cpu_seconds_total'];
  const memBytes = promMetrics['process_resident_memory_bytes'];
  const memMb = memBytes ? Math.round(memBytes / 1024 / 1024) : null;
  const openFds = promMetrics['process_open_fds'];
  const uptime = promMetrics['process_start_time_seconds']
    ? Math.round((Date.now() / 1000 - promMetrics['process_start_time_seconds']) / 60)
    : null;

  return (
    <div>
      <div className="header-actions">
        <div className="page-title">
          <h1>Metrics Dashboard</h1>
          <p>Live system health and job throughput overview</p>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={refetch}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Job Stats */}
      <h3 style={{ color: 'var(--text-muted)', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '1rem', fontWeight: 600 }}>
        Job Throughput
      </h3>
      <div className="stats-grid" style={{ marginBottom: '2rem' }}>
        <MetricCard title="Queued" value={queueSummary.queued} icon={Clock} color="blue" chartData={history.queued} />
        <MetricCard title="In Flight" value={queueSummary.running} icon={Zap} color="amber" subtitle="Currently executing" />
        <MetricCard title="Completed" value={queueSummary.completed} icon={CheckCircle} color="green" chartData={history.completed} />
        <MetricCard title="Failed" value={queueSummary.failed} icon={AlertTriangle} color="red" chartData={history.failed} />
        <MetricCard title="Dead Letter" value={queueSummary.dlq} icon={AlertTriangle} color="red" subtitle="Permanently failed" />
      </div>

      {/* Process Stats */}
      <h3 style={{ color: 'var(--text-muted)', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '1rem', fontWeight: 600 }}>
        Process Health (Prometheus)
      </h3>
      <div className="stats-grid" style={{ gridTemplateColumns: 'repeat(4, 1fr)', marginBottom: '2rem' }}>
        <MetricCard title="CPU Time" value={cpuTime != null ? cpuTime.toFixed(2) : '—'} unit="s" icon={Activity} color="blue" />
        <MetricCard title="Memory" value={memMb != null ? memMb : '—'} unit="MB" icon={BarChart2} color="cyan" />
        <MetricCard title="Open FDs" value={openFds ?? '—'} icon={Activity} color="blue" subtitle="File descriptors" />
        <MetricCard title="Uptime" value={uptime != null ? uptime : '—'} unit="min" icon={Clock} color="green" />
      </div>

      {/* Raw Prometheus */}
      <div className="card" style={{ padding: 0 }}>
        <div style={{ padding: '1.25rem 1.5rem', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3 style={{ margin: 0, fontSize: '0.95rem' }}>Raw Prometheus Output</h3>
          <span className="pill">text/plain · {metricsRaw.split('\n').length} lines</span>
        </div>
        <div className="terminal" style={{ maxHeight: 400, borderRadius: '0 0 var(--radius) var(--radius)', border: 'none' }}>
          {metricsRaw
            ? metricsRaw.split('\n').map((line, i) => (
                <div key={i} className="terminal-line">
                  <span className={line.startsWith('#') ? 'terminal-time' : 'terminal-msg'} style={{ color: line.startsWith('#') ? 'var(--text-muted)' : '#e2e8f0' }}>
                    {line || ' '}
                  </span>
                </div>
              ))
            : <span className="terminal-time">Loading metrics…</span>
          }
        </div>
      </div>
    </div>
  );
};

export default MetricsDashboard;
