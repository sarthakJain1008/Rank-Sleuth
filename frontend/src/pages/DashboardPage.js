import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <>
      <nav className="navbar">
        <a href="/dashboard" className="nav-logo">RankSleuth</a>
        <div className="nav-actions">
          <span style={{ color: 'var(--text-muted)', fontSize: '.9rem' }}>
            👤 {user?.full_name || user?.email || 'User'}
          </span>
          <button className="btn btn-link" onClick={handleLogout} style={{ marginLeft: '.5rem' }}>
            Logout
          </button>
        </div>
      </nav>

      <div className="dashboard-hero">
        <span className="badge">Phase 1 Complete ✅</span>
        <h1>Welcome to RankSleuth!</h1>
        <p>
          You're now authenticated. 🎉
          <br /><br />
          The dashboard is coming in <strong>Phase 2</strong> — this is where you'll see
          your keyword rankings, AI mention tracking, drop alerts, and competitor analysis.
        </p>
        <div style={{ marginTop: '2rem', display: 'flex', gap: '1rem', justifyContent: 'center' }}>
          <span style={{ background: '#f1f5f9', padding: '.6rem 1.2rem', borderRadius: '8px', fontSize: '.9rem', color: 'var(--text-muted)' }}>
            🔜 Rank Tracker
          </span>
          <span style={{ background: '#f1f5f9', padding: '.6rem 1.2rem', borderRadius: '8px', fontSize: '.9rem', color: 'var(--text-muted)' }}>
            🔜 AI Mention Monitor
          </span>
          <span style={{ background: '#f1f5f9', padding: '.6rem 1.2rem', borderRadius: '8px', fontSize: '.9rem', color: 'var(--text-muted)' }}>
            🔜 Drop Diagnosis
          </span>
        </div>
      </div>
    </>
  );
}
