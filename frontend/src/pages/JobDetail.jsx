import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { ArrowLeft, RefreshCw, AlertTriangle, Terminal } from 'lucide-react';
import { usePolling } from '../hooks/usePolling';
import { useOrg } from '../context/OrgContext';
import { formatIST } from '../utils/formatters';

const JobDetail = () => {
  const { queueId, jobId } = useParams();
  const navigate = useNavigate();
  const { activeOrg, loading: orgLoading } = useOrg();

  const fetchJob = async () => {
    if (!activeOrg) return null;
    const res = await apiClient.get(`/jobs/${jobId}?org_id=${activeOrg.id}`);
    return res.data;
  };

  const { data: job, refetch } = usePolling(fetchJob, 5000);
  const [retryError, setRetryError] = useState(null);

  const handleRetry = async () => {
    try {
      await apiClient.post(`/jobs/${jobId}/retry?org_id=${activeOrg.id}`);
      refetch();
    } catch (e) {
      setRetryError('Failed to retry job');
    }
  };

  if (!job) return <div>Loading...</div>;

  return (
    <div>
      <div className="header-actions">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button className="btn-link" onClick={() => navigate(-1)}><ArrowLeft size={20} /></button>
          <h1>Job Details</h1>
        </div>
        <button className="btn btn-secondary" onClick={refetch}><RefreshCw size={16} /> Refresh</button>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <h2 style={{ marginBottom: '1rem' }}>ID: {job.id}</h2>
            <div style={{ display: 'grid', gridTemplateColumns: '120px 1fr', gap: '0.5rem', color: 'var(--text-secondary)' }}>
              <span>Status:</span> <StatusBadge status={job.status} />
              <span>Queue ID:</span> <span>{job.queue_id}</span>
              <span>Priority:</span> <span>{job.priority}</span>
              <span>Attempt:</span> <span>{job.attempt_number} / {job.max_attempts || 3}</span>
              <span>Scheduled:</span> <span>{formatIST(job.scheduled_at)}</span>
              <span>Created:</span> <span>{formatIST(job.created_at)}</span>
              {job.completed_at && <><span>Completed:</span> <span>{formatIST(job.completed_at)}</span></>}
              {job.failed_at && <><span>Failed:</span> <span>{formatIST(job.failed_at)}</span></>}
            </div>
          </div>
          
          {(job.status === 'failed' || job.status === 'dead_letter') && (
            <div style={{ textAlign: 'right' }}>
              <button className="btn btn-primary" onClick={handleRetry}>Retry Job</button>
              {retryError && <div style={{ color: 'var(--danger)', marginTop: '0.5rem', fontSize: '0.9rem' }}>{retryError}</div>}
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: '1rem' }}>Payload</h3>
        <pre style={{ 
          background: 'var(--background)', 
          padding: '1rem', 
          borderRadius: '8px',
          border: '1px solid var(--surface-border)',
          overflowX: 'auto'
        }}>
          {JSON.stringify(job.payload, null, 2)}
        </pre>
      </div>
    </div>
  );
};

export default JobDetail;
