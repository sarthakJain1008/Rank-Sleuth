import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const NAV = [
  { section: 'Main' },
  { href: '/dashboard',          icon: '◈', label: 'Overview' },
  { href: '/sites',              icon: '🌐', label: 'Websites' },
  { section: 'SEO Tools' },
  { href: '/keywords',           icon: '📈', label: 'Keyword Tracker' },
  { href: '/keyword-research',   icon: '🔍', label: 'Keyword Research' },
  { href: '/serp',               icon: '📊', label: 'SERP Explorer' },
  { href: '/competitors',        icon: '⚔️', label: 'Competitors' },
  { section: 'Intelligence' },
  { href: '/audit',              icon: '🛡️', label: 'Website Audit' },
  { href: '/backlinks',          icon: '🔗', label: 'Backlink Intelligence' },
  { href: '/content',            icon: '📝', label: 'Content Intelligence' },
  { href: '/ml',                 icon: '🧠', label: 'ML Insights' },
  { section: 'Analytics' },
  { href: '/analytics',          icon: '📡', label: 'Analytics Dashboard' },
  { section: 'Reporting' },
  { href: '/reports',            icon: '📋', label: 'Reports' },
  { href: '/settings',           icon: '⚙️', label: 'Settings' },
];

export default function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div className="sidebar-logo">
        <div className="sidebar-logo-icon">⚡</div>
        <div>
          <div className="sidebar-logo-text">RankSleuth</div>
          <div className="sidebar-logo-version">SEO Intelligence</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="sidebar-nav">
        {NAV.map((item, i) =>
          item.section ? (
            <div key={i} className="nav-section-label">{item.section}</div>
          ) : (
            <NavLink
              key={item.href}
              to={item.href}
              className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </NavLink>
          )
        )}
      </nav>

      {/* Footer */}
      <div className="sidebar-footer">
        {user && (
          <div style={{ fontSize: 11.5, color: 'var(--text-dim)', padding: '4px 10px 8px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            👤 {user.full_name || user.email}
          </div>
        )}
        <button className="nav-link" onClick={handleLogout} style={{ color: 'var(--red)' }}>
          <span className="nav-icon">↩</span>
          Sign out
        </button>
      </div>
    </aside>
  );
}
