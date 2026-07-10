import React, { useState, useEffect } from 'react';
import apiClient from '../api/client';
import { usePolling } from '../hooks/usePolling';
import { useOrg } from '../context/OrgContext';
import { formatIST } from '../utils/formatters';
import { Plus, Trash2, RefreshCw, Clock } from 'lucide-react';

const ScheduledJobsPage = () => {
  const { activeOrg, loading: orgLoading } = useOrg();
  const [queues, setQueues] = useState([]);
  const [selectedQueue, setSelectedQueue] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', cron_expression: '', payload: '{"action": "my_task"}' });
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const init = async () => {
      if (!activeOrg) return;
      try {
        const res = await apiClient.get(`/projects?org_id=${activeOrg.id}`);
        if (res.data.length > 0) {
          const qRes = await apiClient.get(`/queues?project_id=${res.data[0].id}&org_id=${activeOrg.id}`);
          setQueues(qRes.data);
          if (qRes.data.length > 0) setSelectedQueue(qRes.data[0].id);
        }
      } catch (e) {}
    };
    if (!orgLoading) init();
  }, [activeOrg, orgLoading]);

  const fetchScheduledJobs = async () => {
    if (!selectedQueue || !activeOrg) return [];
    const res = await apiClient.get(`/scheduled-jobs?org_id=${activeOrg.id}&queue_id=${selectedQueue}`);
    return res.data;
  };

  const { data: scheduledJobs, refetch } = usePolling(fetchScheduledJobs, 15000);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    setSubmitting(true);
    try {
      let payload;
      try { payload = JSON.parse(form.payload); } catch (e) { setFormError('Invalid JSON payload'); setSubmitting(false); return; }
      await apiClient.post(`/scheduled-jobs?org_id=${activeOrg.id}`, {
        name: form.name,
        queue_id: selectedQueue,
        cron_expression: form.cron_expression,
        payload,
      });
      setForm({ name: '', cron_expression: '', payload: '{"action": "my_task"}' });
      setShowForm(false);
      refetch();
    } catch (e) {
      setFormError(e.response?.data?.detail?.message || 'Failed to create scheduled job');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this scheduled job?')) return;
    try {
      await apiClient.delete(`/scheduled-jobs/${id}?org_id=${activeOrg.id}`);
      refetch();
    } catch (e) {}
  };

  const handleToggle = async (job) => {
    try {
      await apiClient.patch(`/scheduled-jobs/${job.id}?org_id=${activeOrg.id}`, { is_active: !job.is_active });
      refetch();
    } catch (e) {}
  };

  const CRON_EXAMPLES = [
    { label: 'Every minute', value: '* * * * *' },
    { label: 'Every hour', value: '0 * * * *' },
    { label: 'Every day at midnight', value: '0 0 * * *' },
    { label: 'Every Monday 9am', value: '0 9 * * 1' },
  ];

  return (
    <div>
      <div className="header-actions">
        <h1>Scheduled Jobs (Cron)</h1>
        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button className="btn btn-secondary" onClick={refetch}><RefreshCw size={16} /> Refresh</button>
          <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
            <Plus size={16} /> New Scheduled Job
          </button>
        </div>
      </div>

      {/* Queue selector */}
      <div style={{ marginBottom: '1.5rem' }}>
        <select
          className="input-field"
          value={selectedQueue || ''}
          onChange={e => setSelectedQueue(e.target.value)}
          style={{ width: '300px' }}
        >
          {queues.map(q => <option key={q.id} value={q.id}>{q.name}</option>)}
        </select>
      </div>

      {/* Create form */}
      {showForm && (
        <div className="card" style={{ marginBottom: '1.5rem', border: '1px solid var(--primary)' }}>
          <h3 style={{ marginBottom: '1.25rem' }}>Create New Cron Job</h3>
          <form onSubmit={handleSubmit}>
            <div style={{ display: 'grid', gap: '1rem', marginBottom: '1rem' }}>
              <div>
                <label style={{ display: 'block', marginBottom: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Job Name</label>
                <input
                  className="input-field"
                  style={{ width: '100%' }}
                  placeholder="e.g. daily-report"
                  value={form.name}
                  onChange={e => setForm({ ...form, name: e.target.value })}
                  required
                />
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                  Cron Expression
                </label>
                <input
                  className="input-field"
                  style={{ width: '100%', fontFamily: 'monospace' }}
                  placeholder="e.g. 0 * * * * (every hour)"
                  value={form.cron_expression}
                  onChange={e => setForm({ ...form, cron_expression: e.target.value })}
                  required
                />
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
                  {CRON_EXAMPLES.map(ex => (
                    <button
                      key={ex.value}
                      type="button"
                      className="btn btn-secondary"
                      style={{ padding: '0.25rem 0.6rem', fontSize: '0.78rem' }}
                      onClick={() => setForm({ ...form, cron_expression: ex.value })}
                    >
                      {ex.label}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Payload (JSON)</label>
                <textarea
                  className="input-field"
                  style={{ width: '100%', minHeight: '80px', fontFamily: 'monospace', resize: 'vertical' }}
                  value={form.payload}
                  onChange={e => setForm({ ...form, payload: e.target.value })}
                />
              </div>
            </div>
            {formError && <p style={{ color: 'var(--danger)', marginBottom: '1rem' }}>{formError}</p>}
            <div style={{ display: 'flex', gap: '0.75rem' }}>
              <button className="btn btn-primary" type="submit" disabled={submitting}>
                {submitting ? 'Creating...' : 'Create Scheduled Job'}
              </button>
              <button className="btn btn-secondary" type="button" onClick={() => { setShowForm(false); setFormError(''); }}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      {/* Scheduled jobs list */}
      <div className="card">
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Cron Expression</th>
                <th>Status</th>
                <th>Next Fire At</th>
                <th>Last Fired At</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {scheduledJobs?.map(job => (
                <tr key={job.id}>
                  <td style={{ fontWeight: 600 }}>{job.name}</td>
                  <td>
                    <code style={{ background: 'var(--background)', padding: '2px 6px', borderRadius: '4px', fontSize: '0.85rem' }}>
                      {job.cron_expression}
                    </code>
                  </td>
                  <td>
                    <span style={{
                      padding: '3px 10px',
                      borderRadius: '12px',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      background: job.is_active ? 'rgba(34,197,94,0.15)' : 'rgba(107,114,128,0.15)',
                      color: job.is_active ? 'var(--success)' : 'var(--text-secondary)',
                    }}>
                      {job.is_active ? 'Active' : 'Paused'}
                    </span>
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>{formatIST(job.next_fire_at) || '—'}</td>
                  <td style={{ color: 'var(--text-secondary)' }}>{formatIST(job.last_fired_at) || 'Never'}</td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '0.3rem 0.75rem', fontSize: '0.8rem' }}
                        onClick={() => handleToggle(job)}
                      >
                        {job.is_active ? 'Pause' : 'Resume'}
                      </button>
                      <button
                        className="btn-link"
                        style={{ color: 'var(--danger)' }}
                        onClick={() => handleDelete(job.id)}
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {(!scheduledJobs || scheduledJobs.length === 0) && (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-secondary)' }}>
                    <Clock size={32} style={{ marginBottom: '0.75rem', opacity: 0.4, display: 'block', margin: '0 auto 0.75rem' }} />
                    No scheduled jobs yet. Create one to run tasks on a cron schedule.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ScheduledJobsPage;
