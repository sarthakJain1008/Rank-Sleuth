import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

function Icon({ name, size = 20 }) {
  const paths = {
    mail: <><rect x="2" y="4" width="20" height="16" rx="2" /><path d="m2 6 10 7 10-7" /></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></>,
    eye: <><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z" /><circle cx="12" cy="12" r="3" /></>,
    eyeOff: <><path d="M3 3 21 21M10.6 6.1A11.9 11.9 0 0 1 12 6c6.5 0 10 6 10 6a16 16 0 0 1-3 3.5M6.3 7.7C3.6 9.4 2 12 2 12s3.5 6 10 6c1.5 0 2.8-.3 4-.8" /><path d="M10 10a3 3 0 0 0 4 4" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

function BrandMark() {
  return <span className="login-brand-mark" aria-hidden="true">
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="11" cy="11" r="8" />
      <path d="m21 21-4.35-4.35" />
    </svg>
  </span>;
}

export default function LoginPage() {
  const { login, loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [remember, setRemember] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (loading) return;
    setLoading(true);
    setError('');
    try {
      const result = await login(email.trim(), password, remember);
      if (result.ok) navigate('/dashboard', { replace: true });
      else setError(result.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignIn = async () => {
    if (loading) return;
    setLoading(true);
    setError('');
    try {
      const result = await loginWithGoogle(remember);
      if (result.ok) navigate('/dashboard', { replace: true });
      else setError(result.message);
    } finally {
      setLoading(false);
    }
  };

  return <main className="login-page">
    <section className="login-card" aria-labelledby="login-title">
      <header className="login-header">
        <BrandMark />
        <div className="login-brand-name">RankSleuth</div>
        <h1 id="login-title">Sign in to RankSleuth</h1>
        <p>Enter your credentials to access your dashboard</p>
      </header>

      {searchParams.get('registered') === '1' && <div className="login-success" role="status">Account created. You can sign in now.</div>}
      {error && <div className="login-error" role="alert">{error}</div>}

      <form className="login-form" onSubmit={handleSubmit}>
        <label className="login-field" htmlFor="login-email">
          <span className="login-field-label">Email address</span>
          <span className="login-input-wrap">
            <span className="login-input-icon"><Icon name="mail" /></span>
            <input id="login-email" type="email" placeholder="me@example.com" autoComplete="email"
              value={email} onChange={event => setEmail(event.target.value)} required autoFocus />
          </span>
        </label>

        <label className="login-field" htmlFor="login-password">
          <span className="login-field-label">Password</span>
          <span className="login-input-wrap">
            <span className="login-input-icon"><Icon name="lock" /></span>
            <input id="login-password" type={showPassword ? 'text' : 'password'} placeholder="Password"
              autoComplete="current-password" value={password}
              onChange={event => setPassword(event.target.value)} required />
            <button type="button" className="login-password-toggle" onClick={() => setShowPassword(value => !value)}
              aria-label={showPassword ? 'Hide password' : 'Show password'} aria-pressed={showPassword}>
              <Icon name={showPassword ? 'eye' : 'eyeOff'} />
            </button>
          </span>
        </label>

        <div className="login-options">
          <label className="login-remember" htmlFor="login-remember">
            <input id="login-remember" type="checkbox" checked={remember}
              onChange={event => setRemember(event.target.checked)} />
            <span>Remember me</span>
          </label>
          <Link to="/forgot-password">Forgot password?</Link>
        </div>

        <button type="submit" className="login-submit" disabled={loading}>
          {loading ? 'Signing in…' : 'Sign In'}
        </button>
      </form>

      <div className="login-divider"><span>Or continue with</span></div>
      <button type="button" className="login-google" disabled={loading} onClick={handleGoogleSignIn}>
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
          <path fill="currentColor" d="M12.48 10.92v3.28h7.84c-.24 1.84-.853 3.187-1.787 4.133-1.147 1.147-2.933 2.4-6.053 2.4-4.827 0-8.6-3.893-8.6-8.72s3.773-8.72 8.6-8.72c2.6 0 4.507 1.027 5.907 2.347l2.307-2.307C18.747 1.44 16.133 0 12.48 0 5.867 0 .307 5.387.307 12s5.56 12 12.173 12c3.573 0 6.267-1.173 8.373-3.36 2.16-2.16 2.84-5.213 2.84-7.667 0-.76-.053-1.467-.173-2.053H12.48z" />
        </svg>
        Continue with Google
      </button>

      <p className="login-signup">Don't have an account? <Link to="/register">Create an account</Link></p>
    </section>
  </main>;
}
