import React, { useState, useEffect } from 'react';
import apiClient from '../api/client';
import { usePolling } from '../hooks/usePolling';

const MetricsDashboard = () => {
  const [metricsRaw, setMetricsRaw] = useState('');

  const fetchMetrics = async () => {
    // Note: Prometheus metrics endpoint returns plain text
    const res = await apiClient.get('/metrics', { responseType: 'text' });
    return res.data;
  };

  const { data, refetch } = usePolling(fetchMetrics, 10000);

  useEffect(() => {
    if (data) {
      setMetricsRaw(data);
    }
  }, [data]);

  return (
    <div>
      <div className="header-actions">
        <h1>Prometheus Metrics</h1>
      </div>
      
      <div className="card">
        <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>
          Raw Prometheus metrics exported by the backend application.
        </p>
        <pre style={{ 
          background: 'var(--background)', 
          padding: '1rem', 
          borderRadius: '8px',
          border: '1px solid var(--surface-border)',
          overflowX: 'auto',
          fontSize: '0.85rem'
        }}>
          {metricsRaw || 'Loading metrics...'}
        </pre>
      </div>
    </div>
  );
};

export default MetricsDashboard;
