import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ForgotPasswordPage() {
  const { forgotPassword } = useAuth();

  const [email, setEmail]       = useState('');
  const [emailError, setEmailError] = useState('');
  const [result, setResult]     = useState(null); // { ok, message }
  const [loading, setLoading]   = useState(false);

  // Extract dev token from the response message if present
  const devToken = result?.ok
    ? (result.message.match(/reset token: ([A-Za-z0-9_-]+)/)?.[1] || null)
    : null;

  const validate = () => {
    if (!email) return 'Email is required.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return 'Enter a valid email.';
    return '';
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const err = validate();
    if (err) { setEmailError(err); return; }

    setLoading(true);
    const res = await forgotPassword(email);
    setResult(res);
    setLoading(false);
  };

  return (
    <div className="auth-root">
      <div className="auth-brand">
        <div className="logo">Rank<span>Sleuth</span></div>
        <p className="tagline">No worries — it happens to everyone. We'll help you get back in.</p>
        <ul className="brand-features">
          <li><span className="icon">🔑</span> Secure one-time reset link</li>
          <li><span className="icon">⏱️</span> Link expires in 15 minutes</li>
          <li><span className="icon">🔒</span> Old password stays intact until reset</li>
        </ul>
      </div>

      <div className="auth-panel">
        <div className="auth-card">
          <h1>Forgot password?</h1>
          <p className="subtitle">
            Enter the email linked to your account and we'll send a reset link.
          </p>

          {result && !result.ok && (
            <div className="alert alert-error"><span>⚠️</span> {result.message}</div>
          )}

          {result?.ok ? (
            <>
              <div className="alert alert-success">
                <span>📧</span> {result.message.replace(/\[DEV MODE.*?\]/, '').trim()}
              </div>

              {devToken && (
                <div className="dev-token-box">
                  <strong>🛠 Dev mode — copy your reset token:</strong>
                  <br />
                  <code>{devToken}</code>
                  <br /><br />
                  <Link to={`/reset-password?token=${devToken}`} className="btn btn-link">
                    → Go to Reset Password page
                  </Link>
                </div>
              )}

              <div className="auth-footer" style={{ marginTop: '1.5rem' }}>
                <Link to="/login">← Back to login</Link>
              </div>
            </>
          ) : (
            <form onSubmit={handleSubmit} noValidate>
              <div className="form-group">
                <label htmlFor="email">Email address</label>
                <input
                  id="email" name="email" type="email"
                  autoComplete="email" placeholder="you@example.com"
                  value={email}
                  onChange={(e) => { setEmail(e.target.value); setEmailError(''); }}
                  className={emailError ? 'error-input' : ''}
                />
                {emailError && <p className="field-error">{emailError}</p>}
              </div>

              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? <><span className="spinner" /> Sending…</> : 'Send reset link'}
              </button>

              <div className="auth-footer" style={{ marginTop: '1.25rem' }}>
                Remember your password? <Link to="/login">Sign in</Link>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
