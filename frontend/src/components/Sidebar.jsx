import React from 'react';
import { NavLink } from 'react-router-dom';
import { Activity, Server, List, AlertTriangle, BarChart2, LogOut, Building } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useOrg } from '../context/OrgContext';

const Sidebar = () => {
  const { logout } = useAuth();
  const { activeOrg } = useOrg();

  return (
    <div className="sidebar glass-panel">
      <div className="sidebar-header">
        <h2>JobScheduler</h2>
        {activeOrg && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.5rem', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            <Building size={14} />
            <span>{activeOrg.name}</span>
          </div>
        )}
      </div>
      
      <nav className="sidebar-nav">
        <NavLink to="/queues" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <List size={20} />
          <span>Queues</span>
        </NavLink>
        
        <NavLink to="/workers" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Server size={20} />
          <span>Workers</span>
        </NavLink>
        
        <NavLink to="/dlq" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <AlertTriangle size={20} />
          <span>Dead Letters</span>
        </NavLink>
        
        <NavLink to="/metrics" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <BarChart2 size={20} />
          <span>Metrics</span>
        </NavLink>
      </nav>

      <div className="sidebar-footer">
        <button onClick={logout} className="nav-item btn-link" style={{ width: '100%' }}>
          <LogOut size={20} />
          <span>Logout</span>
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
