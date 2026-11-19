import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { login, loading } = useAuth();
  const navigate = useNavigate();

  const [form, setForm]     = useState({ email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');

  const validate = () => {
    const e = {};
    if (!form.email)    e.email    = 'Email is required.';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) e.email = 'Enter a valid email.';
    if (!form.password) e.password = 'Password is required.';
    return e;
  };

  const handleChange = (e) => {
    setForm(f => ({ ...f, [e.target.name]: e.target.value }));
    setErrors(er => ({ ...er, [e.target.name]: '' }));
    setApiError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }

    const result = await login(form.email, form.password);
    if (result.ok) navigate('/dashboard');
    else setApiError(result.message);
  };

  return (
    <div className="auth-root">
      {/* ── Brand panel ── */}
      <div className="auth-brand">
        <div className="logo">Rank<span>Sleuth</span></div>
        <p className="tagline">Track your Google rank &amp; AI search visibility. Know why you dropped — before your competitors do.</p>
        <ul className="brand-features">
          <li><span className="icon">📊</span> Live rank tracking across queries</li>
          <li><span className="icon">🤖</span> AI mention monitoring (ChatGPT, Gemini)</li>
          <li><span className="icon">🔍</span> Drop cause diagnosis with confidence score</li>
          <li><span className="icon">🔔</span> Instant alerts when visibility changes</li>
        </ul>
      </div>

      {/* ── Form panel ── */}
      <div className="auth-panel">
        <div className="auth-card">
          <h1>Welcome back</h1>
          <p className="subtitle">Sign in to your RankSleuth account</p>

          {apiError && (
            <div className="alert alert-error">
              <span>⚠️</span> {apiError}
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-group">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={form.email}
                onChange={handleChange}
                className={errors.email ? 'error-input' : ''}
              />
              {errors.email && <p className="field-error">{errors.email}</p>}
            </div>

            <div className="form-group">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                placeholder="Your password"
                value={form.password}
                onChange={handleChange}
                className={errors.password ? 'error-input' : ''}
              />
              {errors.password && <p className="field-error">{errors.password}</p>}
            </div>

            <div style={{ textAlign: 'right', marginBottom: '.5rem' }}>
              <Link to="/forgot-password" className="btn btn-link" style={{ fontSize: '.87rem' }}>
                Forgot my password?
              </Link>
            </div>

            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? <><span className="spinner" /> Signing in…</> : 'Sign in'}
            </button>
          </form>

          <div className="divider">or</div>

          <div className="auth-footer">
            Don't have an account?{' '}
            <Link to="/register">Create one free</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
