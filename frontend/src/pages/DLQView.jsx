import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiClient from '../api/client';
import { usePolling } from '../hooks/usePolling';
import { RefreshCw, PlayCircle } from 'lucide-react';
import { useOrg } from '../context/OrgContext';
import { formatIST } from '../utils/formatters';

const DLQView = () => {
  const [queues, setQueues] = useState([]);
  const [selectedQueue, setSelectedQueue] = useState(null);
  const { activeOrg, loading: orgLoading } = useOrg();

  useEffect(() => {
    const init = async () => {
      if (!activeOrg) return;
      try {
        const res = await apiClient.get(`/projects?org_id=${activeOrg.id}`);
        if (res.data.length > 0) {
          const pId = res.data[0].id;
          const qRes = await apiClient.get(`/queues?project_id=${pId}&org_id=${activeOrg.id}`);
          setQueues(qRes.data);
          if (qRes.data.length > 0) {
            setSelectedQueue(qRes.data[0].id);
          }
        }
      } catch (e) {}
    };
    if (!orgLoading) {
      init();
    }
  }, [activeOrg, orgLoading]);

  const fetchDLQ = async () => {
    if (!selectedQueue || !activeOrg) return [];
    const res = await apiClient.get(`/dlq?org_id=${activeOrg.id}&queue_id=${selectedQueue}`);
    return res.data;
  };

  const { data: dlqItems, refetch } = usePolling(fetchDLQ, 5000);

  const handleRequeue = async (id) => {
    try {
      if (!activeOrg) return;
      await apiClient.post(`/dlq/${id}/requeue?org_id=${activeOrg.id}`);
      refetch();
    } catch (e) {
      console.error('Failed to requeue', e);
    }
  };

  return (
    <div>
      <div className="header-actions">
        <h1>Dead Letter Queue</h1>
        <button className="btn btn-secondary" onClick={refetch}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      <div style={{ marginBottom: '2rem' }}>
        <select 
          className="input-field" 
          value={selectedQueue || ''} 
          onChange={(e) => setSelectedQueue(e.target.value)}
          style={{ width: '300px' }}
        >
          {queues.map(q => <option key={q.id} value={q.id}>{q.name}</option>)}
        </select>
      </div>

      <div className="table-container card">
        <table>
          <thead>
            <tr>
              <th>Job ID</th>
              <th>Reason</th>
              <th>Created At</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {dlqItems?.map(item => (
              <tr key={item.id}>
                <td>
                  <Link to={`/queues/${selectedQueue}/jobs/${item.job_id}`} style={{ color: 'var(--primary)' }}>
                    {item.job_id.substring(0, 8)}...
                  </Link>
                </td>
                <td style={{ color: 'var(--danger)', maxWidth: '400px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={item.reason}>
                  {item.reason}
                </td>
                <td>{formatIST(item.created_at)}</td>
                <td>
                  {!item.requeued_at ? (
                    <button className="btn btn-primary" onClick={() => handleRequeue(item.id)}>
                      <PlayCircle size={16} /> Requeue
                    </button>
                  ) : (
                    <span style={{ color: 'var(--success)' }}>Requeued</span>
                  )}
                </td>
              </tr>
            ))}
            {(!dlqItems || dlqItems.length === 0) && (
              <tr>
                <td colSpan="4" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                  No dead letters in this queue.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default DLQView;
