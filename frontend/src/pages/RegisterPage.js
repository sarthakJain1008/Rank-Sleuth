import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

function passwordStrength(pwd) {
  let score = 0;
  if (pwd.length >= 8)  score++;
  if (/[A-Z]/.test(pwd)) score++;
  if (/[0-9]/.test(pwd)) score++;
  if (/[^A-Za-z0-9]/.test(pwd)) score++;
  return score; // 0-4
}

const strengthLabel = ['', 'Weak', 'Fair', 'Good', 'Strong'];
const strengthColor = ['', '#ef4444', '#f97316', '#eab308', '#22c55e'];

export default function RegisterPage() {
  const { register, loading } = useAuth();
  const navigate = useNavigate();

  const [form, setForm]       = useState({ full_name: '', email: '', password: '', confirm: '' });
  const [errors, setErrors]   = useState({});
  const [apiError, setApiError]   = useState('');
  const [success, setSuccess] = useState('');

  const strength = passwordStrength(form.password);

  const validate = () => {
    const e = {};
    if (!form.email)    e.email    = 'Email is required.';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) e.email = 'Enter a valid email.';
    if (!form.password) e.password = 'Password is required.';
    else if (form.password.length < 8) e.password = 'Password must be at least 8 characters.';
    if (form.password !== form.confirm) e.confirm = 'Passwords do not match.';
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

    const result = await register(form.full_name, form.email, form.password);
    if (result.ok) {
      setSuccess('Account created! Redirecting to login…');
      setTimeout(() => navigate('/login'), 1800);
    } else {
      setApiError(result.message);
    }
  };

  return (
    <div className="auth-root">
      <div className="auth-brand">
        <div className="logo">Rank<span>Sleuth</span></div>
        <p className="tagline">Join thousands of SEO professionals who track their Google &amp; AI search visibility in one place.</p>
        <ul className="brand-features">
          <li><span className="icon">🆓</span> Free during beta</li>
          <li><span className="icon">📈</span> Up to 10 tracked sites</li>
          <li><span className="icon">🌐</span> Google &amp; AI engine coverage</li>
          <li><span className="icon">🔐</span> Secure JWT authentication</li>
        </ul>
      </div>

      <div className="auth-panel">
        <div className="auth-card">
          <h1>Create account</h1>
          <p className="subtitle">Start tracking your search visibility for free</p>

          {apiError && <div className="alert alert-error"><span>⚠️</span> {apiError}</div>}
          {success  && <div className="alert alert-success"><span>✅</span> {success}</div>}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-group">
              <label htmlFor="full_name">Full name <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>(optional)</span></label>
              <input
                id="full_name" name="full_name" type="text"
                placeholder="Sarthak Jain"
                value={form.full_name} onChange={handleChange}
              />
            </div>

            <div className="form-group">
              <label htmlFor="email">Email address</label>
              <input
                id="email" name="email" type="email"
                autoComplete="email" placeholder="you@example.com"
                value={form.email} onChange={handleChange}
                className={errors.email ? 'error-input' : ''}
              />
              {errors.email && <p className="field-error">{errors.email}</p>}
            </div>

            <div className="form-group">
              <label htmlFor="password">Password</label>
              <input
                id="password" name="password" type="password"
                autoComplete="new-password" placeholder="At least 8 characters"
                value={form.password} onChange={handleChange}
                className={errors.password ? 'error-input' : ''}
              />
              {form.password && (
                <>
                  <div className="strength-bar">
                    <div
                      className="fill"
                      style={{ width: `${(strength / 4) * 100}%`, background: strengthColor[strength] }}
                    />
                  </div>
                  <p className="strength-label" style={{ color: strengthColor[strength] }}>
                    {strengthLabel[strength]} password
                  </p>
                </>
              )}
              {errors.password && <p className="field-error">{errors.password}</p>}
            </div>

            <div className="form-group">
              <label htmlFor="confirm">Confirm password</label>
              <input
                id="confirm" name="confirm" type="password"
                autoComplete="new-password" placeholder="Repeat password"
                value={form.confirm} onChange={handleChange}
                className={errors.confirm ? 'error-input' : ''}
              />
              {errors.confirm && <p className="field-error">{errors.confirm}</p>}
            </div>

            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? <><span className="spinner" /> Creating account…</> : 'Create account'}
            </button>
          </form>

          <div className="auth-footer" style={{ marginTop: '1.25rem' }}>
            Already have an account? <Link to="/login">Sign in</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
