import React, { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { sitesApi } from '../api';

export default function SitesPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showAddForm, setShowAddForm] = useState(false);
  const [form, setForm] = useState({ domain: '', display_name: '' });
  const [submitting, setSubmitting] = useState(false);

  const fetchSites = useCallback(async () => {
    try {
      setLoading(true);
      setError('');
      const res = await sitesApi.list();
      setSites(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch sites.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSites();
  }, [fetchSites]);

  const handleAddSubmit = async (e) => {
    e.preventDefault();
    if (!form.domain.trim()) {
      setError('Please provide a domain name.');
      return;
    }
    try {
      setSubmitting(true);
      setError('');
      await sitesApi.create({
        domain: form.domain.trim(),
        display_name: form.display_name.trim() || undefined,
      });
      setForm({ domain: '', display_name: '' });
      setShowAddForm(false);
      fetchSites();
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not add site.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (siteId, domain) => {
    if (!window.confirm(`Are you sure you want to stop tracking ${domain}?`)) {
      return;
    }
    try {
      await sitesApi.delete(siteId);
      setSites((prev) => prev.filter((s) => s.id !== siteId));
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete site.');
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="page-layout">
      <nav className="navbar">
        <Link to="/dashboard" className="nav-logo">
          Rank<span>Sleuth</span>
        </Link>
        <div className="nav-actions">
          <Link to="/dashboard" className="btn btn-link" style={{ marginRight: '1rem' }}>
            Dashboard
          </Link>
          <Link to="/sites" className="btn btn-link" style={{ marginRight: '1rem', fontWeight: 'bold' }}>
            Sites
          </Link>
          <span style={{ color: 'var(--text-muted)', fontSize: '.9rem' }}>
            👤 {user?.full_name || user?.email}
          </span>
          <button className="btn btn-link" onClick={handleLogout} style={{ marginLeft: '.5rem' }}>
            Logout
          </button>
        </div>
      </nav>

      <div className="page-content">
        <div className="page-header">
          <div>
            <h1>Tracked Sites</h1>
            <p style={{ color: 'var(--text-muted)', marginTop: '.25rem' }}>
              Websites currently being monitored for search and AI visibility.
            </p>
          </div>
          <button
            className="btn btn-primary"
            style={{ width: 'auto', margin: 0 }}
            onClick={() => setShowAddForm((prev) => !prev)}
          >
            {showAddForm ? '✕ Cancel' : '+ Add Site'}
          </button>
        </div>

        {error && (
          <div className="alert alert-error" style={{ marginBottom: '1.5rem' }}>
            <span>⚠️</span> {error}
          </div>
        )}

        {showAddForm && (
          <div className="inline-form">
            <h3>Add New Website</h3>
            <form onSubmit={handleAddSubmit}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
                <div className="form-group" style={{ margin: 0 }}>
                  <label htmlFor="domain">Domain Name or URL *</label>
                  <input
                    id="domain"
                    type="text"
                    placeholder="e.g. bennett.edu.in or https://mysite.com"
                    value={form.domain}
                    onChange={(e) => setForm({ ...form, domain: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group" style={{ margin: 0 }}>
                  <label htmlFor="display_name">Display Name (optional)</label>
                  <input
                    id="display_name"
                    type="text"
                    placeholder="e.g. Bennett Portal"
                    value={form.display_name}
                    onChange={(e) => setForm({ ...form, display_name: e.target.value })}
                  />
                </div>
              </div>
              <div style={{ display: 'flex', gap: '.75rem' }}>
                <button type="submit" className="btn btn-primary" style={{ width: 'auto' }} disabled={submitting}>
                  {submitting ? 'Adding…' : 'Save Site'}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowAddForm(false)}
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        )}

        {loading ? (
          <div style={{ textAlign: 'center', padding: '3rem 0' }}>
            <span className="spinner-sm" style={{ width: '28px', height: '28px' }} />
            <p style={{ color: 'var(--text-muted)', marginTop: '.5rem' }}>Loading tracked sites…</p>
          </div>
        ) : sites.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">🌐</div>
            <h3>No sites tracked yet</h3>
            <p>Add your website domain to start tracking keywords and search ranking performance.</p>
            <button
              className="btn btn-primary"
              style={{ width: 'auto', marginTop: '1rem' }}
              onClick={() => setShowAddForm(true)}
            >
              + Add Your First Site
            </button>
          </div>
        ) : (
          <div className="sites-grid">
            {sites.map((site) => (
              <div key={site.id} className="site-card">
                <div className="site-domain">{site.domain}</div>
                <div className="site-meta">
                  {site.display_name && site.display_name !== site.domain && (
                    <div>Label: {site.display_name}</div>
                  )}
                  <div>Added on: {new Date(site.created_at).toLocaleDateString()}</div>
                </div>
                <div className="site-card-actions">
                  <Link to={`/sites/${site.id}`} className="btn btn-secondary btn-sm" style={{ textDecoration: 'none' }}>
                    🔍 Manage Keywords
                  </Link>
                  <button
                    onClick={() => handleDelete(site.id, site.domain)}
                    className="btn btn-danger btn-sm"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
