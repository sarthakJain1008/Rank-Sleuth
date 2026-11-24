import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true); setError('');
    const result = await register(form.full_name, form.email, form.password);
    if (result.ok) navigate('/login?registered=1');
    else setError(result.message);
    setLoading(false);
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">
          <div className="auth-logo-row">
            <div className="auth-logo-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="11" cy="11" r="8" />
                <path d="m21 21-4.35-4.35" />
              </svg>
            </div>
            <span className="auth-logo-name">RankSleuth</span>
          </div>
          <div className="auth-logo-sub">Create your account</div>
        </div>
        <div className="auth-panel">
          <h2>Get started</h2>
          {error && <div className="notice notice-error" style={{ marginBottom: 16 }}>⚠️ {error}</div>}
          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="field"><label>Full Name</label><input placeholder="Your name" value={form.full_name} onChange={set('full_name')} required /></div>
            <div className="field"><label>Email</label><input type="email" placeholder="you@company.com" value={form.email} onChange={set('email')} required /></div>
            <div className="field"><label>Password</label><input type="password" placeholder="Min 8 characters" value={form.password} onChange={set('password')} required minLength={8} /></div>
            <button type="submit" className="auth-submit" disabled={loading}>{loading ? 'Creating…' : 'Create account'}</button>
          </form>
          <div className="auth-footer">Already have an account? <Link to="/login">Sign in</Link></div>
        </div>
      </div>
    </div>
  );
}
