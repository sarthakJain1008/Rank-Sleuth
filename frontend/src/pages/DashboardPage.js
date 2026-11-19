import React, { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { sitesApi, keywordsApi } from '../api';

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [sites, setSites] = useState([]);
  const [keywordCount, setKeywordCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = useCallback(async () => {
    try {
      setLoading(true);
      const res = await sitesApi.list();
      const siteList = res.data;
      setSites(siteList);

      // Fetch keywords across all sites
      let totalKw = 0;
      await Promise.all(
        siteList.map(async (s) => {
          try {
            const kwRes = await keywordsApi.list(s.id);
            totalKw += kwRes.data.length;
          } catch (e) {
            // ignore individual site failure
          }
        })
      );
      setKeywordCount(totalKw);
    } catch (err) {
      console.error('Failed to fetch dashboard stats', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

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
          <Link to="/dashboard" className="btn btn-link" style={{ marginRight: '1rem', fontWeight: 'bold' }}>
            Dashboard
          </Link>
          <Link to="/sites" className="btn btn-link" style={{ marginRight: '1rem' }}>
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
            <h1>Dashboard</h1>
            <p style={{ color: 'var(--text-muted)', marginTop: '.25rem' }}>
              Welcome back, <strong>{user?.full_name || user?.email}</strong>! Here is an overview of your search visibility.
            </p>
          </div>
          <Link to="/sites" className="btn btn-primary" style={{ width: 'auto', margin: 0, textDecoration: 'none' }}>
            + Manage Sites
          </Link>
        </div>

        {/* Stats Grid */}
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-value">{loading ? '…' : sites.length}</div>
            <div className="stat-label">Tracked Websites</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{loading ? '…' : keywordCount}</div>
            <div className="stat-label">Total Keywords</div>
          </div>
          <div className="stat-card">
            <div className="stat-value" style={{ color: 'var(--success)' }}>Active</div>
            <div className="stat-label">Monitoring Health</div>
          </div>
          <div className="stat-card">
            <div className="stat-value" style={{ fontSize: '1.25rem', color: 'var(--text)' }}>
              Phase 2 ✅
            </div>
            <div className="stat-label">Current Pipeline Phase</div>
          </div>
        </div>

        {/* Recent Sites Section */}
        <div style={{ marginTop: '2.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <h2>Your Tracked Sites</h2>
            {sites.length > 0 && (
              <Link to="/sites" className="btn btn-link">
                View all ({sites.length}) &rarr;
              </Link>
            )}
          </div>

          {loading ? (
            <div style={{ textAlign: 'center', padding: '2rem 0' }}>
              <span className="spinner-sm" style={{ width: '24px', height: '24px' }} />
              <p style={{ color: 'var(--text-muted)', marginTop: '.5rem' }}>Loading sites…</p>
            </div>
          ) : sites.length === 0 ? (
            <div className="empty-state" style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <div className="empty-icon">🚀</div>
              <h3>No websites added yet</h3>
              <p>Add your first domain to track keyword positions and AI engine mentions.</p>
              <Link to="/sites" className="btn btn-primary" style={{ width: 'auto', marginTop: '1rem', textDecoration: 'none' }}>
                + Add Website
              </Link>
            </div>
          ) : (
            <div className="sites-grid">
              {sites.slice(0, 4).map((site) => (
                <div key={site.id} className="site-card">
                  <div className="site-domain">{site.domain}</div>
                  <div className="site-meta">
                    {site.display_name && site.display_name !== site.domain && (
                      <div>Label: {site.display_name}</div>
                    )}
                    <div>Tracked since: {new Date(site.created_at).toLocaleDateString()}</div>
                  </div>
                  <div className="site-card-actions">
                    <Link to={`/sites/${site.id}`} className="btn btn-secondary btn-sm" style={{ textDecoration: 'none' }}>
                      🔍 View Keywords &amp; Ranks
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
