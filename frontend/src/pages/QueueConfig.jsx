import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import { ArrowLeft, Save } from 'lucide-react';
import { useOrg } from '../context/OrgContext';

const QueueConfig = () => {
  const { queueId } = useParams();
  const navigate = useNavigate();
  const { activeOrg, loading: orgLoading } = useOrg();
  
  const [queue, setQueue] = useState(null);
  const [formData, setFormData] = useState({ priority: 0, concurrency_limit: 10 });
  const [msg, setMsg] = useState('');

  useEffect(() => {
    const fetchQ = async () => {
      if (!activeOrg) return;
      const res = await apiClient.get(`/queues/${queueId}?org_id=${activeOrg.id}`);
      setQueue(res.data);
      setFormData({
        priority: res.data.priority,
        concurrency_limit: res.data.concurrency_limit
      });
    };
    if (!orgLoading) {
      fetchQ();
    }
  }, [queueId, activeOrg, orgLoading]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!activeOrg) return;
    try {
      await apiClient.patch(`/queues/${queueId}?org_id=${activeOrg.id}`, {
        priority: parseInt(formData.priority, 10),
        concurrency_limit: parseInt(formData.concurrency_limit, 10)
      });
      setMsg('Queue updated successfully');
      setTimeout(() => setMsg(''), 3000);
    } catch (e) {
      setMsg('Failed to update queue');
    }
  };

  if (!queue) return <div>Loading...</div>;

  return (
    <div>
      <div className="header-actions">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button className="btn-link" onClick={() => navigate(-1)}><ArrowLeft size={20} /></button>
          <h1>Queue Configuration: {queue.name}</h1>
        </div>
      </div>

      <div className="card" style={{ maxWidth: '600px' }}>
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Priority</label>
            <input 
              type="number" 
              className="input-field" 
              value={formData.priority}
              onChange={e => setFormData({...formData, priority: e.target.value})}
            />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Concurrency Limit</label>
            <input 
              type="number" 
              className="input-field" 
              value={formData.concurrency_limit}
              onChange={e => setFormData({...formData, concurrency_limit: e.target.value})}
            />
          </div>
          
          <div style={{ marginTop: '1rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <button type="submit" className="btn btn-primary"><Save size={16} /> Save Changes</button>
            {msg && <span style={{ color: msg.includes('success') ? 'var(--success)' : 'var(--danger)' }}>{msg}</span>}
          </div>
        </form>
      </div>
    </div>
  );
};

export default QueueConfig;
