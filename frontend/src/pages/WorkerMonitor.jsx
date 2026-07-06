import React, { useState } from 'react';
import apiClient from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { usePolling } from '../hooks/usePolling';
import { RefreshCw, Server } from 'lucide-react';
import { formatIST } from '../utils/formatters';

const WorkerMonitor = () => {
  const fetchWorkers = async () => {
    const res = await apiClient.get('/workers');
    return res.data;
  };

  const { data: workers, refetch } = usePolling(fetchWorkers, 5000);

  return (
    <div>
      <div className="header-actions">
        <h1>Workers Monitor</h1>
        <button className="btn btn-secondary" onClick={refetch}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      <div className="table-container card">
        <table>
          <thead>
            <tr>
              <th>Worker Name</th>
              <th>Status</th>
              <th>Concurrency</th>
              <th>Last Heartbeat</th>
              <th>Registered At</th>
            </tr>
          </thead>
          <tbody>
            {workers?.map(worker => (
              <tr key={worker.id}>
                <td>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--primary)' }}>
                    <Server size={16} />
                    {worker.name}
                  </div>
                </td>
                <td><StatusBadge status={worker.status} /></td>
                <td>{worker.concurrency}</td>
                <td>{formatIST(worker.last_heartbeat_at)}</td>
                <td>{formatIST(worker.registered_at)}</td>
              </tr>
            ))}
            {(!workers || workers.length === 0) && (
              <tr>
                <td colSpan="5" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                  No workers found. Start a worker process to see it here.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default WorkerMonitor;
