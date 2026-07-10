import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { ArrowLeft, RefreshCw, Terminal, Clock, AlertTriangle } from 'lucide-react';
import { usePolling } from '../hooks/usePolling';
import { useOrg } from '../context/OrgContext';
import { formatIST } from '../utils/formatters';

const JobDetail = () => {
  const { queueId, jobId } = useParams();
  const navigate = useNavigate();
  const { activeOrg } = useOrg();
  const [executions, setExecutions] = useState([]);
  const [logs, setLogs] = useState([]);
  const [retryError, setRetryError] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');

  const fetchJob = async () => {
    if (!activeOrg) return null;
    const res = await apiClient.get(`/jobs/${jobId}?org_id=${activeOrg.id}`);
    return res.data;
  };

  const fetchExecutions = async () => {
    if (!activeOrg) return;
    try {
      const res = await apiClient.get(`/jobs/${jobId}/executions?org_id=${activeOrg.id}`);
      setExecutions(res.data);
    } catch (e) {}
  };

  const fetchLogs = async () => {
    if (!activeOrg) return;
    try {
      const res = await apiClient.get(`/jobs/${jobId}/logs?org_id=${activeOrg.id}`);
      setLogs(res.data);
    } catch (e) {}
  };

  const { data: job, refetch } = usePolling(fetchJob, 5000);

  useEffect(() => {
    if (activeOrg) {
      fetchExecutions();
      fetchLogs();
    }
  }, [activeOrg, jobId]);

  useEffect(() => {
    // re-fetch executions and logs when job changes status
    if (job) {
      fetchExecutions();
      fetchLogs();
    }
  }, [job?.status]);

  const handleRetry = async () => {
    try {
      setRetryError(null);
      await apiClient.post(`/jobs/${jobId}/retry?org_id=${activeOrg.id}`);
      refetch();
      fetchExecutions();
      fetchLogs();
    } catch (e) {
      setRetryError('Failed to retry job. It may need to be in failed/dead_letter status.');
    }
  };

  const logLevelColor = (level) => {
    if (level === 'ERROR') return 'var(--danger)';
    if (level === 'WARN') return 'var(--warning)';
    return 'var(--success)';
  };

  if (!job) return <div style={{ padding: '2rem', color: 'var(--text-secondary)' }}>Loading job details...</div>;

  const tabs = ['overview', 'payload', 'executions', 'logs'];

  return (
    <div>
      <div className="header-actions">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button className="btn-link" onClick={() => navigate(-1)}><ArrowLeft size={20} /></button>
          <h1>Job Details</h1>
        </div>
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          {(job.status === 'failed' || job.status === 'dead_letter') && (
            <button className="btn btn-primary" onClick={handleRetry}>↺ Retry Job</button>
          )}
          <button className="btn btn-secondary" onClick={() => { refetch(); fetchExecutions(); fetchLogs(); }}>
            <RefreshCw size={16} /> Refresh
          </button>
        </div>
      </div>

      {retryError && (
        <div style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid var(--danger)', borderRadius: '8px', padding: '1rem', marginBottom: '1rem', color: 'var(--danger)' }}>
          <AlertTriangle size={16} style={{ marginRight: '0.5rem', display: 'inline' }} />
          {retryError}
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '0', borderBottom: '1px solid var(--surface-border)', marginBottom: '1.5rem' }}>
        {tabs.map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: '0.75rem 1.5rem',
              background: 'none',
              border: 'none',
              borderBottom: activeTab === tab ? '2px solid var(--primary)' : '2px solid transparent',
              color: activeTab === tab ? 'var(--primary)' : 'var(--text-secondary)',
              cursor: 'pointer',
              textTransform: 'capitalize',
              fontWeight: activeTab === tab ? 600 : 400,
              fontSize: '0.95rem',
              transition: 'all 0.2s',
            }}
          >
            {tab}
            {tab === 'executions' && executions.length > 0 && (
              <span style={{ marginLeft: '0.5rem', background: 'var(--primary)', color: 'white', borderRadius: '10px', padding: '1px 7px', fontSize: '0.75rem' }}>
                {executions.length}
              </span>
            )}
            {tab === 'logs' && logs.length > 0 && (
              <span style={{ marginLeft: '0.5rem', background: 'var(--surface-border)', color: 'var(--text-secondary)', borderRadius: '10px', padding: '1px 7px', fontSize: '0.75rem' }}>
                {logs.length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div className="card">
          <div style={{ display: 'grid', gridTemplateColumns: '150px 1fr', gap: '0.85rem', color: 'var(--text-secondary)', fontSize: '0.95rem' }}>
            <span style={{ color: 'var(--text-secondary)' }}>Job ID:</span>
            <span style={{ color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: '0.85rem' }}>{job.id}</span>
            <span>Status:</span><StatusBadge status={job.status} />
            <span>Priority:</span><span style={{ color: 'var(--text-primary)' }}>{job.priority}</span>
            <span>Attempt:</span><span style={{ color: 'var(--text-primary)' }}>{job.attempt_number} / {job.max_attempts || 3}</span>
            <span>Queue ID:</span><span style={{ color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: '0.85rem' }}>{job.queue_id}</span>
            {job.batch_id && <><span>Batch ID:</span><span style={{ color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: '0.85rem' }}>{job.batch_id}</span></>}
            {job.idempotency_key && <><span>Idempotency:</span><span style={{ color: 'var(--text-primary)' }}>{job.idempotency_key}</span></>}
            <span>Scheduled:</span><span style={{ color: 'var(--text-primary)' }}>{formatIST(job.scheduled_at)}</span>
            <span>Created:</span><span style={{ color: 'var(--text-primary)' }}>{formatIST(job.created_at)}</span>
            {job.completed_at && <><span>Completed:</span><span style={{ color: 'var(--success)' }}>{formatIST(job.completed_at)}</span></>}
            {job.failed_at && <><span>Failed At:</span><span style={{ color: 'var(--danger)' }}>{formatIST(job.failed_at)}</span></>}
            {job.correlation_id && <><span>Correlation:</span><span style={{ color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: '0.85rem' }}>{job.correlation_id}</span></>}
          </div>
        </div>
      )}

      {/* Payload Tab */}
      {activeTab === 'payload' && (
        <div className="card">
          <h3 style={{ marginBottom: '1rem', color: 'var(--text-secondary)', fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Job Payload</h3>
          <pre style={{
            background: 'var(--background)',
            padding: '1.25rem',
            borderRadius: '8px',
            border: '1px solid var(--surface-border)',
            overflowX: 'auto',
            fontSize: '0.9rem',
            lineHeight: 1.6,
            color: 'var(--text-primary)',
          }}>
            {JSON.stringify(job.payload, null, 2)}
          </pre>
        </div>
      )}

      {/* Executions Tab */}
      {activeTab === 'executions' && (
        <div className="card">
          <h3 style={{ marginBottom: '1rem' }}>Execution History ({executions.length} attempts)</h3>
          {executions.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', textAlign: 'center', padding: '2rem' }}>No execution records yet.</p>
          ) : (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Attempt</th>
                    <th>Status</th>
                    <th>Worker ID</th>
                    <th>Started At</th>
                    <th>Duration</th>
                    <th>Error</th>
                  </tr>
                </thead>
                <tbody>
                  {executions.map(exec => (
                    <tr key={exec.id}>
                      <td>#{exec.attempt_number}</td>
                      <td><StatusBadge status={exec.status} /></td>
                      <td style={{ fontFamily: 'monospace', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                        {exec.worker_id ? exec.worker_id.substring(0, 12) + '...' : '—'}
                      </td>
                      <td>{formatIST(exec.started_at)}</td>
                      <td>{exec.duration_ms != null ? `${exec.duration_ms}ms` : '—'}</td>
                      <td style={{ color: 'var(--danger)', maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={exec.error_message}>
                        {exec.error_message || '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Logs Tab */}
      {activeTab === 'logs' && (
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
            <Terminal size={18} />
            <h3>Execution Logs ({logs.length} entries)</h3>
          </div>
          {logs.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', textAlign: 'center', padding: '2rem' }}>No log entries for this job yet.</p>
          ) : (
            <div style={{
              background: 'var(--background)',
              border: '1px solid var(--surface-border)',
              borderRadius: '8px',
              padding: '1rem',
              maxHeight: '500px',
              overflowY: 'auto',
              fontFamily: 'monospace',
              fontSize: '0.85rem',
              lineHeight: 1.8,
            }}>
              {logs.map(log => (
                <div key={log.id} style={{ marginBottom: '0.25rem', display: 'flex', gap: '1rem' }}>
                  <span style={{ color: 'var(--text-secondary)', flexShrink: 0 }}>{formatIST(log.created_at)}</span>
                  <span style={{ color: logLevelColor(log.level), flexShrink: 0, fontWeight: 600 }}>[{log.level}]</span>
                  <span style={{ color: 'var(--text-primary)' }}>{log.message}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default JobDetail;
