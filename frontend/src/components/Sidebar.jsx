import React from 'react';
import { NavLink } from 'react-router-dom';
import { List, Server, AlertTriangle, BarChart2, LogOut, Building2, Clock, Zap } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useOrg } from '../context/OrgContext';

const NAV_ITEMS = [
  { to: '/queues', icon: List, label: 'Queues' },
  { to: '/workers', icon: Server, label: 'Workers' },
  { to: '/dlq', icon: AlertTriangle, label: 'Dead Letters' },
  { to: '/scheduled-jobs', icon: Clock, label: 'Cron Jobs' },
  { to: '/metrics', icon: BarChart2, label: 'Metrics' },
];

const Sidebar = () => {
  const { logout } = useAuth();
  const { activeOrg } = useOrg();

  return (
    <div className="sidebar glass-panel" style={{ borderRadius: 0, padding: 0 }}>
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon">
            <Zap size={18} color="white" />
          </div>
          <h2>JobScheduler</h2>
        </div>
        {activeOrg && (
          <div className="sidebar-org-badge">
            <Building2 size={11} />
            <span style={{ maxWidth: 160, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {activeOrg.name}
            </span>
          </div>
        )}
      </div>

      <nav className="sidebar-nav">
        <span className="sidebar-nav-label">Navigation</span>
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Icon size={18} />
            <span>{label}</span>
            <span className="nav-item-dot" />
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <button
          onClick={logout}
          className="nav-item btn-link"
          style={{ width: '100%', justifyContent: 'flex-start', borderRadius: 10, padding: '0.7rem 1rem' }}
        >
          <LogOut size={18} />
          <span>Log Out</span>
        </button>
        <p style={{ textAlign: 'center', marginTop: '0.75rem', fontSize: '0.7rem', color: 'var(--text-muted)' }}>
          v1.0.0 · Codity.ai Assignment
        </p>
      </div>
    </div>
  );
};

export default Sidebar;
