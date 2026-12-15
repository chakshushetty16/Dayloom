import { useContext, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { getGoogleSignInUrl } from '../lib/authApi';

const AUTH_ERROR_MESSAGES = {
  google_sign_in_failed: 'Google sign-in was cancelled or could not be completed. Please try again.',
};

export function LoginPage() {
  const isAllPages = useContext(AllPagesContext);
  const [searchParams] = useSearchParams();
  const { error: authCheckError } = useAuth();
  const [email, setEmail] = useState('');
  const [agreed, setAgreed] = useState(false);
  const [formNotice, setFormNotice] = useState('');

  const authErrorCode = searchParams.get('auth_error');
  const errorMessage =
    (authErrorCode && (AUTH_ERROR_MESSAGES[authErrorCode] || 'Authentication failed. Please try again.')) ||
    authCheckError ||
    '';

  function handleGoogleSignIn() {
    setFormNotice('');
    window.location.assign(getGoogleSignInUrl());
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (isAllPages) {
      window.location.hash = '#home';
      return;
    }

    if (!email.trim()) {
      setFormNotice('Please enter your email address.');
      return;
    }
    if (!agreed) {
      setFormNotice('Please confirm you are 18 or older and agree to the Terms & Privacy Policy.');
      return;
    }
    setFormNotice('Email sign-in links are not enabled yet. Please continue with Google.');
  }

  return (
    <section className="page" id="login">
      {/* BACKEND: GET /api/v1/auth/google · GET /api/v1/auth/me · POST /api/v1/auth/refresh · POST /api/v1/auth/logout */}
      <div className="split">
        <div className="dark">
          <div className="logo">
            <i />
            Dayloom
          </div>
          <div className="g2" style={{ gap: 12 }}>
            <div className="ph p2" style={{ minHeight: 150 }} />
            <div className="ph p4" style={{ minHeight: 150 }} />
            <div className="ph p8" style={{ gridColumn: 'span 2', minHeight: 120 }} />
          </div>
          <h2 style={{ fontSize: 32 }}>
            A year from now, you’ll want to remember an ordinary Tuesday.
          </h2>
        </div>
        <form
          className="form"
          action={isAllPages ? '#home' : undefined}
          onSubmit={handleSubmit}
        >
          <h1 style={{ fontSize: 38 }}>Welcome back</h1>
          <p className="mut">Sign in to see your memories on any device.</p>
          {errorMessage && (
            <p
              role="alert"
              style={{
                padding: '10px 12px',
                borderRadius: 12,
                background: '#ffe9e6',
                border: '1px solid #f5b4ac',
                color: '#8a2318',
                fontSize: 13,
              }}
            >
              {errorMessage}
            </p>
          )}
          {isAllPages ? (
            <AppLink className="btn o w" page="home">
              Continue with Google
            </AppLink>
          ) : (
            <button type="button" className="btn o w" onClick={handleGoogleSignIn}>
              Continue with Google
            </button>
          )}
          <p className="dim" style={{ textAlign: 'center' }}>
            or
          </p>
          <label>
            Email
            <input
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label className="row" style={{ fontSize: 12 }}>
            <input
              type="checkbox"
              checked={agreed}
              onChange={(e) => setAgreed(e.target.checked)}
            />{' '}
            I’m 18 or older and agree to the Terms &amp; Privacy Policy
          </label>
          {formNotice && (
            <p className="dim" role="status" style={{ color: '#8a2318' }}>
              {formNotice}
            </p>
          )}
          {isAllPages ? (
            <AppLink className="btn w" page="home">
              Email me a sign-in link
            </AppLink>
          ) : (
            <button type="submit" className="btn w">
              Email me a sign-in link
            </button>
          )}
          <p className="dim">
            No password. New here? Your private vault is created automatically.
          </p>
        </form>
      </div>
    </section>
  );
}
