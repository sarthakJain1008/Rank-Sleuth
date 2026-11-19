import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

function passwordStrength(pwd) {
  let score = 0;
  if (pwd.length >= 8)         score++;
  if (/[A-Z]/.test(pwd))       score++;
  if (/[0-9]/.test(pwd))       score++;
  if (/[^A-Za-z0-9]/.test(pwd)) score++;
  return score;
}
const strengthLabel = ['', 'Weak', 'Fair', 'Good', 'Strong'];
const strengthColor = ['', '#ef4444', '#f97316', '#eab308', '#22c55e'];

export default function ResetPasswordPage() {
  const { resetPassword } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [token, setToken]       = useState(searchParams.get('token') || '');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm]   = useState('');
  const [errors, setErrors]     = useState({});
  const [result, setResult]     = useState(null);
  const [loading, setLoading]   = useState(false);

  const strength = passwordStrength(password);

  // If token is in URL, pre-fill and lock it
  const tokenFromUrl = !!searchParams.get('token');

  const validate = () => {
    const e = {};
    if (!token)    e.token    = 'Reset token is required.';
    if (!password) e.password = 'New password is required.';
    else if (password.length < 8) e.password = 'Password must be at least 8 characters.';
    if (password !== confirm) e.confirm = 'Passwords do not match.';
    return e;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }

    setLoading(true);
    const res = await resetPassword(token, password);
    setResult(res);
    setLoading(false);

    if (res.ok) {
      setTimeout(() => navigate('/login'), 2500);
    }
  };

  return (
    <div className="auth-root">
      <div className="auth-brand">
        <div className="logo">Rank<span>Sleuth</span></div>
        <p className="tagline">Choose a strong new password to secure your account.</p>
        <ul className="brand-features">
          <li><span className="icon">🔐</span> Minimum 8 characters</li>
          <li><span className="icon">🔡</span> Mix upper, lower, numbers & symbols</li>
          <li><span className="icon">🚫</span> Don't reuse old passwords</li>
          <li><span className="icon">✅</span> Token is one-time use only</li>
        </ul>
      </div>

      <div className="auth-panel">
        <div className="auth-card">
          <h1>Reset password</h1>
          <p className="subtitle">Enter your reset token and choose a new password.</p>

          {result?.ok && (
            <div className="alert alert-success">
              <span>✅</span> {result.message} Redirecting to login…
            </div>
          )}

          {result && !result.ok && (
            <div className="alert alert-error"><span>⚠️</span> {result.message}</div>
          )}

          {!result?.ok && (
            <form onSubmit={handleSubmit} noValidate>
              {!tokenFromUrl && (
                <div className="form-group">
                  <label htmlFor="token">Reset token</label>
                  <input
                    id="token" name="token" type="text"
                    placeholder="Paste your reset token here"
                    value={token}
                    onChange={(e) => { setToken(e.target.value); setErrors(er => ({ ...er, token: '' })); }}
                    className={errors.token ? 'error-input' : ''}
                  />
                  {errors.token && <p className="field-error">{errors.token}</p>}
                </div>
              )}

              {tokenFromUrl && (
                <div className="dev-token-box" style={{ marginBottom: '1rem' }}>
                  <strong>🔑 Token:</strong> {token.slice(0, 12)}…{token.slice(-6)}
                </div>
              )}

              <div className="form-group">
                <label htmlFor="password">New password</label>
                <input
                  id="password" name="password" type="password"
                  autoComplete="new-password" placeholder="At least 8 characters"
                  value={password}
                  onChange={(e) => { setPassword(e.target.value); setErrors(er => ({ ...er, password: '' })); }}
                  className={errors.password ? 'error-input' : ''}
                />
                {password && (
                  <>
                    <div className="strength-bar">
                      <div className="fill" style={{ width: `${(strength / 4) * 100}%`, background: strengthColor[strength] }} />
                    </div>
                    <p className="strength-label" style={{ color: strengthColor[strength] }}>
                      {strengthLabel[strength]} password
                    </p>
                  </>
                )}
                {errors.password && <p className="field-error">{errors.password}</p>}
              </div>

              <div className="form-group">
                <label htmlFor="confirm">Confirm new password</label>
                <input
                  id="confirm" name="confirm" type="password"
                  autoComplete="new-password" placeholder="Repeat new password"
                  value={confirm}
                  onChange={(e) => { setConfirm(e.target.value); setErrors(er => ({ ...er, confirm: '' })); }}
                  className={errors.confirm ? 'error-input' : ''}
                />
                {errors.confirm && <p className="field-error">{errors.confirm}</p>}
              </div>

              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? <><span className="spinner" /> Resetting…</> : 'Reset password'}
              </button>

              <div className="auth-footer" style={{ marginTop: '1.25rem' }}>
                <Link to="/login">← Back to login</Link>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
