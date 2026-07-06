import React from 'react';

const StatusBadge = ({ status }) => {
  const getStatusColor = (s) => {
    switch (s?.toLowerCase()) {
      case 'completed': return 'var(--success)';
      case 'running': return 'var(--primary)';
      case 'failed':
      case 'dead_letter': return 'var(--danger)';
      case 'retrying': return 'var(--warning)';
      case 'claimed': return 'var(--primary-glow)';
      case 'active': return 'var(--success)';
      case 'stale': return 'var(--warning)';
      case 'deregistered': return 'var(--surface-border)';
      default: return 'var(--text-secondary)';
    }
  };

  return (
    <span 
      className="badge" 
      style={{ 
        backgroundColor: `${getStatusColor(status)}33`, // 33 for 20% opacity
        color: getStatusColor(status),
        border: `1px solid ${getStatusColor(status)}`
      }}
    >
      {status}
    </span>
  );
};

export default StatusBadge;
