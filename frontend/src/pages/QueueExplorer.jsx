import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiClient from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { usePolling } from '../hooks/usePolling';
import { Play, Pause, Settings, RefreshCw } from 'lucide-react';
import { useOrg } from '../context/OrgContext';
import { formatIST } from '../utils/formatters';

const QueueExplorer = () => {
  const [queues, setQueues] = useState([]);
  const [selectedQueue, setSelectedQueue] = useState(null);
  const { activeOrg, loading: orgLoading } = useOrg();
  
  const fetchQueues = async () => {
    if (!activeOrg) return;
    try {
      const orgId = activeOrg.id;
      const res = await apiClient.get(`/projects?org_id=${orgId}`);
      if (res.data.length > 0) {
        const pId = res.data[0].id;
        const qRes = await apiClient.get(`/queues?project_id=${pId}&org_id=${orgId}`);
        setQueues(qRes.data);
        if (!selectedQueue && qRes.data.length > 0) {
          setSelectedQueue(qRes.data[0].id);
        }
      } else {
        setQueues([]);
      }
    } catch (e) {
      console.error('Failed to fetch queues', e);
    }
  };

  useEffect(() => {
    if (!orgLoading) {
      fetchQueues();
    }
  }, [activeOrg, orgLoading]);

  const fetchJobs = async () => {
    if (!selectedQueue || !activeOrg) return { items: [] };
    const res = await apiClient.get(`/jobs?org_id=${activeOrg.id}&queue_id=${selectedQueue}&limit=20`);
    return res.data;
  };

  const { data: jobsData, refetch } = usePolling(fetchJobs, 5000);

  const togglePause = async (queue) => {
    try {
      const action = queue.is_paused ? 'resume' : 'pause';
      await apiClient.post(`/queues/${queue.id}/${action}?org_id=${activeOrg.id}`);
      fetchQueues();
    } catch (e) {
      console.error('Toggle failed', e);
    }
  };

  return (
    <div>
      <div className="header-actions">
        <h1>Queues</h1>
        <div style={{ display: 'flex', gap: '1rem' }}>
          {selectedQueue && (
            <>
              <button className="btn btn-primary" onClick={async () => {
                try {
                  await apiClient.post(`/jobs?org_id=${activeOrg.id}`, {
                    queue_id: selectedQueue,
                    payload: { action: "test_task", sleep: 2 }
                  });
                  refetch();
                } catch (e) {
                  console.error("Failed to submit job", e);
                }
              }}>
                Submit Test Job
              </button>
              
              <button className="btn btn-primary" style={{ backgroundColor: 'var(--danger)', borderColor: 'var(--danger)' }} onClick={async () => {
                try {
                  await apiClient.post(`/jobs?org_id=${activeOrg.id}`, {
                    queue_id: selectedQueue,
                    payload: { action: "test_failing_task", sleep: 1, fail: true },
                    max_attempts: 1
                  });
                  refetch();
                } catch (e) {
                  console.error("Failed to submit failing job", e);
                }
              }}>
                Submit Failing Job
              </button>
            </>
          )}
          <button className="btn btn-secondary" onClick={fetchQueues}>
            <RefreshCw size={16} /> Refresh
          </button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
        {queues.map(q => (
          <div 
            key={q.id} 
            className={`card ${selectedQueue === q.id ? 'active' : ''}`}
            onClick={() => setSelectedQueue(q.id)}
            style={{ cursor: 'pointer', border: selectedQueue === q.id ? '1px solid var(--primary)' : '1px solid var(--surface-border)' }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3>{q.name}</h3>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button className="btn-link" onClick={(e) => { e.stopPropagation(); togglePause(q); }}>
                  {q.is_paused ? <Play size={16} /> : <Pause size={16} />}
                </button>
                <Link to={`/queues/${q.id}/config`} className="btn-link" onClick={e => e.stopPropagation()}>
                  <Settings size={16} />
                </Link>
              </div>
            </div>
            <div style={{ marginTop: '1rem', display: 'flex', gap: '1rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              <span>Priority: {q.priority}</span>
              <span>Limit: {q.concurrency_limit}</span>
              {q.is_paused && <span style={{ color: 'var(--warning)' }}>Paused</span>}
            </div>
          </div>
        ))}
      </div>

      {selectedQueue && (
        <div className="card">
          <div className="header-actions">
            <h2>Recent Jobs</h2>
            <button className="btn btn-secondary" onClick={refetch}><RefreshCw size={16} /></button>
          </div>
          
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Status</th>
                  <th>Priority</th>
                  <th>Attempts</th>
                  <th>Scheduled For</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {jobsData?.items?.map(job => (
                  <tr key={job.id}>
                    <td>
                      <Link to={`/queues/${selectedQueue}/jobs/${job.id}`} style={{ color: 'var(--primary)' }}>
                        {job.id.substring(0, 8)}...
                      </Link>
                    </td>
                    <td><StatusBadge status={job.status} /></td>
                    <td>{job.priority}</td>
                    <td>{job.attempt_number} / {job.max_attempts || 3}</td>
                    <td>{formatIST(job.scheduled_at)}</td>
                    <td>{formatIST(job.created_at)}</td>
                  </tr>
                ))}
                {(!jobsData?.items || jobsData.items.length === 0) && (
                  <tr>
                    <td colSpan="6" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                      No jobs found in this queue.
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
