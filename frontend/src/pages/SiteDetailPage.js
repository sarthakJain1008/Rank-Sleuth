import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { sitesApi, keywordsApi } from '../api';

export default function SiteDetailPage() {
  const { siteId } = useParams();
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [site, setSite] = useState(null);
  const [keywords, setKeywords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Add keyword state
  const [showAddKeyword, setShowAddKeyword] = useState(false);
  const [keywordText, setKeywordText] = useState('');
  const [checkFrequency, setCheckFrequency] = useState('daily');
  const [addingKeyword, setAddingKeyword] = useState(false);

  // Active snapshot logging row
  const [activeLogKeywordId, setActiveLogKeywordId] = useState(null);
  const [logForm, setLogForm] = useState({
    position: '',
    impressions: '',
    clicks: '',
    snapshot_date: new Date().toISOString().split('T')[0],
    source: 'manual',
  });
  const [loggingSnapshot, setLoggingSnapshot] = useState(false);

  // Active history view row
  const [activeHistoryKeywordId, setActiveHistoryKeywordId] = useState(null);
  const [historyData, setHistoryData] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      setError('');
      const [siteRes, kwRes] = await Promise.all([
        sitesApi.get(siteId),
        keywordsApi.list(siteId),
      ]);
      setSite(siteRes.data);
      setKeywords(kwRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load site details.');
    } finally {
      setLoading(false);
    }
  }, [siteId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleAddKeyword = async (e) => {
    e.preventDefault();
    if (!keywordText.trim()) return;
    try {
      setAddingKeyword(true);
      setError('');
      await keywordsApi.add(siteId, {
        keyword_text: keywordText.trim(),
        check_frequency: checkFrequency,
      });
      setKeywordText('');
      setShowAddKeyword(false);
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not add keyword.');
    } finally {
      setAddingKeyword(false);
    }
  };

  const handleDeleteKeyword = async (kwId, kwText) => {
    if (!window.confirm(`Stop tracking keyword "${kwText}"?`)) return;
    try {
      await keywordsApi.delete(siteId, kwId);
      setKeywords((prev) => prev.filter((k) => k.id !== kwId));
      if (activeHistoryKeywordId === kwId) setActiveHistoryKeywordId(null);
      if (activeLogKeywordId === kwId) setActiveLogKeywordId(null);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete keyword.');
    }
  };

  const handleToggleLogForm = (kwId) => {
    if (activeLogKeywordId === kwId) {
      setActiveLogKeywordId(null);
    } else {
      setActiveLogKeywordId(kwId);
      setLogForm({
        position: '',
        impressions: '',
        clicks: '',
        snapshot_date: new Date().toISOString().split('T')[0],
        source: 'manual',
      });
    }
  };

  const handleSaveSnapshot = async (e, kwId) => {
    e.preventDefault();
    try {
      setLoggingSnapshot(true);
      await keywordsApi.addSnapshot(siteId, kwId, {
        snapshot_date: logForm.snapshot_date,
        position: logForm.position ? parseFloat(logForm.position) : null,
        impressions: logForm.impressions ? parseInt(logForm.impressions, 10) : null,
        clicks: logForm.clicks ? parseInt(logForm.clicks, 10) : null,
        source: logForm.source || 'manual',
      });
      setActiveLogKeywordId(null);
      loadData();
      if (activeHistoryKeywordId === kwId) {
        handleViewHistory(kwId);
      }
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to log rank snapshot.');
    } finally {
      setLoggingSnapshot(false);
    }
  };

  const handleViewHistory = async (kwId) => {
    if (activeHistoryKeywordId === kwId) {
      setActiveHistoryKeywordId(null);
      setHistoryData([]);
      return;
    }
    try {
      setActiveHistoryKeywordId(kwId);
      setLoadingHistory(true);
      const res = await keywordsApi.getHistory(siteId, kwId, 20);
      setHistoryData(res.data);
    } catch (err) {
      alert('Could not fetch history.');
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (loading) {
    return (
      <div className="page-layout">
        <div style={{ textAlign: 'center', padding: '5rem 0' }}>
          <span className="spinner-sm" style={{ width: '32px', height: '32px' }} />
          <p style={{ color: 'var(--text-muted)', marginTop: '1rem' }}>Loading site data…</p>
        </div>
      </div>
    );
  }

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
        <Link to="/sites" className="back-link">
          ← Back to Sites
        </Link>

        <div className="page-header" style={{ marginBottom: '1.5rem' }}>
          <div>
            <h1>{site?.display_name || site?.domain}</h1>
            <p style={{ color: 'var(--text-muted)', marginTop: '.25rem' }}>
              Domain: <strong style={{ color: 'var(--text)' }}>{site?.domain}</strong> &bull; Tracking {keywords.length} keywords
            </p>
          </div>
          <button
            className="btn btn-primary"
            style={{ width: 'auto', margin: 0 }}
            onClick={() => setShowAddKeyword((prev) => !prev)}
          >
            {showAddKeyword ? '✕ Cancel' : '+ Add Keyword'}
          </button>
        </div>

        {error && (
          <div className="alert alert-error" style={{ marginBottom: '1.5rem' }}>
            <span>⚠️</span> {error}
          </div>
        )}

        {showAddKeyword && (
          <div className="inline-form">
            <h3>Add Keyword to Track</h3>
            <form onSubmit={handleAddKeyword}>
              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
                <div className="form-group" style={{ margin: 0 }}>
                  <label htmlFor="kw_text">Keyword or Search Query *</label>
                  <input
                    id="kw_text"
                    type="text"
                    placeholder="e.g. computer science admissions 2026"
                    value={keywordText}
                    onChange={(e) => setKeywordText(e.target.value)}
                    required
                  />
                </div>
                <div className="form-group" style={{ margin: 0 }}>
                  <label htmlFor="frequency">Check Frequency</label>
                  <select
                    id="frequency"
                    value={checkFrequency}
                    onChange={(e) => setCheckFrequency(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '.7rem 1rem',
                      border: '1.5px solid var(--border)',
                      borderRadius: '8px',
                      fontSize: '.95rem',
                      background: '#fff',
                    }}
                  >
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                  </select>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '.75rem' }}>
                <button type="submit" className="btn btn-primary" style={{ width: 'auto' }} disabled={addingKeyword}>
                  {addingKeyword ? 'Adding…' : 'Start Tracking'}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowAddKeyword(false)}
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        )}

        {keywords.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">🎯</div>
            <h3>No keywords added yet</h3>
            <p>Add search terms your target audience searches for to start monitoring their SERP position and AI mentions.</p>
            <button
              className="btn btn-primary"
              style={{ width: 'auto', marginTop: '1rem' }}
              onClick={() => setShowAddKeyword(true)}
            >
              + Add First Keyword
            </button>
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Keyword</th>
                  <th>Frequency</th>
                  <th>Latest Position</th>
                  <th>Impressions</th>
                  <th>Clicks</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {keywords.map((kw) => (
                  <React.Fragment key={kw.id}>
                    <tr>
                      <td>
                        <strong>{kw.keyword_text}</strong>
                      </td>
                      <td>
                        <span style={{ textTransform: 'capitalize', color: 'var(--text-muted)' }}>
                          {kw.check_frequency}
                        </span>
                      </td>
                      <td>
                        {kw.latest_position !== null && kw.latest_position !== undefined ? (
                          <span className="position-badge">
                            #{kw.latest_position}
                          </span>
                        ) : (
                          <span className="position-na">No data yet</span>
                        )}
                      </td>
                      <td>{kw.latest_impressions !== null && kw.latest_impressions !== undefined ? kw.latest_impressions.toLocaleString() : '—'}</td>
                      <td>{kw.latest_clicks !== null && kw.latest_clicks !== undefined ? kw.latest_clicks.toLocaleString() : '—'}</td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'inline-flex', gap: '.4rem' }}>
                          <button
                            onClick={() => handleToggleLogForm(kw.id)}
                            className="btn btn-secondary btn-sm"
                          >
                            {activeLogKeywordId === kw.id ? 'Close' : '📊 Log Rank'}
                          </button>
                          <button
                            onClick={() => handleViewHistory(kw.id)}
                            className="btn btn-secondary btn-sm"
                          >
                            {activeHistoryKeywordId === kw.id ? 'Hide' : '📈 History'}
                          </button>
                          <button
                            onClick={() => handleDeleteKeyword(kw.id, kw.keyword_text)}
                            className="btn btn-danger btn-sm"
                          >
                            ✕
                          </button>
                        </div>
                      </td>
                    </tr>

                    {/* Inline Log Snapshot Form */}
                    {activeLogKeywordId === kw.id && (
                      <tr>
                        <td colSpan="6" style={{ background: '#f8fafc', padding: '1rem 1.5rem' }}>
                          <div className="log-form">
                            <h4 style={{ marginBottom: '.75rem', color: '#166534', fontSize: '.9rem' }}>
                              Record Rank Snapshot for "{kw.keyword_text}"
                            </h4>
                            <form onSubmit={(e) => handleSaveSnapshot(e, kw.id)}>
                              <div className="form-row" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '.75rem', marginBottom: '.75rem' }}>
                                <div>
                                  <label style={{ fontSize: '.8rem', display: 'block', marginBottom: '.2rem' }}>Date</label>
                                  <input
                                    type="date"
                                    value={logForm.snapshot_date}
                                    onChange={(e) => setLogForm({ ...logForm, snapshot_date: e.target.value })}
                                    style={{ width: '100%', padding: '.4rem', border: '1px solid var(--border)', borderRadius: '6px' }}
                                    required
                                  />
                                </div>
                                <div>
                                  <label style={{ fontSize: '.8rem', display: 'block', marginBottom: '.2rem' }}>Position (1-100)</label>
                                  <input
                                    type="number"
                                    step="0.1"
                                    placeholder="e.g. 4.5"
                                    value={logForm.position}
                                    onChange={(e) => setLogForm({ ...logForm, position: e.target.value })}
                                    style={{ width: '100%', padding: '.4rem', border: '1px solid var(--border)', borderRadius: '6px' }}
                                  />
                                </div>
                                <div>
                                  <label style={{ fontSize: '.8rem', display: 'block', marginBottom: '.2rem' }}>Impressions</label>
                                  <input
                                    type="number"
                                    placeholder="e.g. 1250"
                                    value={logForm.impressions}
                                    onChange={(e) => setLogForm({ ...logForm, impressions: e.target.value })}
                                    style={{ width: '100%', padding: '.4rem', border: '1px solid var(--border)', borderRadius: '6px' }}
                                  />
                                </div>
                                <div>
                                  <label style={{ fontSize: '.8rem', display: 'block', marginBottom: '.2rem' }}>Clicks</label>
                                  <input
                                    type="number"
                                    placeholder="e.g. 85"
                                    value={logForm.clicks}
                                    onChange={(e) => setLogForm({ ...logForm, clicks: e.target.value })}
                                    style={{ width: '100%', padding: '.4rem', border: '1px solid var(--border)', borderRadius: '6px' }}
                                  />
                                </div>
                              </div>
                              <div style={{ display: 'flex', gap: '.5rem' }}>
                                <button type="submit" className="btn btn-primary btn-sm" disabled={loggingSnapshot}>
                                  {loggingSnapshot ? 'Saving…' : 'Save Snapshot'}
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => setActiveLogKeywordId(null)}
                                >
                                  Cancel
                                </button>
                              </div>
                            </form>
                          </div>
                        </td>
                      </tr>
                    )}

                    {/* Inline History Display */}
                    {activeHistoryKeywordId === kw.id && (
                      <tr>
                        <td colSpan="6" style={{ background: '#f8fafc', padding: '1rem 1.5rem' }}>
                          <div className="history-panel">
                            <h4 style={{ marginBottom: '.5rem', fontSize: '.9rem' }}>
                              Ranking History for "{kw.keyword_text}"
                            </h4>
                            {loadingHistory ? (
                              <p style={{ color: 'var(--text-muted)', fontSize: '.85rem' }}>Loading history…</p>
                            ) : historyData.length === 0 ? (
                              <p style={{ color: 'var(--text-muted)', fontSize: '.85rem' }}>
                                No snapshots recorded yet. Use the "Log Rank" button to add one.
                              </p>
                            ) : (
                              <div style={{ display: 'flex', flexDirection: 'column', gap: '.4rem' }}>
                                {historyData.map((h) => (
                                  <div key={h.id} className="history-item">
                                    <span>📅 <strong>{h.snapshot_date}</strong></span>
                                    <span>Rank: <strong>{h.position !== null ? `#${h.position}` : 'N/A'}</strong></span>
                                    <span>Impressions: <strong>{h.impressions || 0}</strong></span>
                                    <span>Clicks: <strong>{h.clicks || 0}</strong></span>
                                    <span>CTR: <strong>{h.ctr ? `${h.ctr}%` : '—'}</strong></span>
                                    <span style={{ marginLeft: 'auto', fontStyle: 'italic' }}>source: {h.source}</span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
