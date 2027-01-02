import { useContext, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { AmbientField } from '../components/AmbientField';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { ThemeSwitcher } from '../components/ThemeSwitcher';
import { Tilt3D } from '../components/Tilt3D';
import { getGoogleSignInUrl } from '../lib/authApi';

const AUTH_ERROR_MESSAGES = {
  google_sign_in_failed: 'Google sign-in was cancelled or could not be completed. Please try again.',
};

const POLICY_COPY = {
  terms: {
    eyebrow: 'TERMS OF USE',
    title: 'Your space, your rules.',
    body: 'By signing in with Google you agree to use Dayloom lawfully and respect the rights of any photos you upload to your private Drive vault.',
  },
  privacy: {
    eyebrow: 'PRIVACY POLICY',
    title: 'Private by default.',
    body: 'Nothing you upload or create is ever public unless you choose to export or share it. Color theme preferences are saved locally in your browser.',
  },
};

export function LoginPage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { error: authCheckError, demoMode, signInDemo } = useAuth();
  const [email, setEmail] = useState('');
  const [agreed, setAgreed] = useState(false);
  const [formNotice, setFormNotice] = useState('');
  const [emailInvalid, setEmailInvalid] = useState(false);
  const [redirecting, setRedirecting] = useState(false);
  const [policyModal, setPolicyModal] = useState(null);

  const authErrorCode = searchParams.get('auth_error');
  const errorMessage =
    (authErrorCode && (AUTH_ERROR_MESSAGES[authErrorCode] || 'Authentication failed. Please try again.')) ||
    authCheckError ||
    '';

  function clearNotice() {
    if (formNotice) setFormNotice('');
    if (emailInvalid) setEmailInvalid(false);
  }

  function handleGoogleSignIn() {
    clearNotice();
    if (demoMode) {
      signInDemo();
      navigate('/home', { replace: true });
      return;
    }
    if (!agreed) {
      setFormNotice('Please confirm you are 18 or older and agree to the Terms & Privacy Policy.');
      return;
    }
    setRedirecting(true);
    window.location.assign(getGoogleSignInUrl());
  }

  function handleSubmit(event) {
    event.preventDefault();
    if (isAllPages) {
      window.location.hash = '#home';
      return;
    }
    const trimmed = email.trim();
    if (!trimmed || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      setEmailInvalid(true);
      setFormNotice('Please enter a valid email address to continue.');
      return;
    }
    if (!agreed) {
      setFormNotice('Please confirm you are 18 or older and agree to the Terms & Privacy Policy.');
      return;
    }
    if (demoMode) {
      signInDemo(trimmed);
      navigate('/home', { replace: true });
      return;
    }
    setFormNotice('Email sign-in links are not enabled yet. Please continue with Google.');
  }

  const activePolicy = policyModal ? POLICY_COPY[policyModal] : null;

  return (
    <section className="page login-page" id="login">
      {/* BACKEND: GET /api/v1/auth/google · GET /api/v1/auth/me · POST /api/v1/auth/refresh · POST /api/v1/auth/logout */}
      <AmbientField count={22} disabled={isAllPages} />

      <div className="login-topbar">
        {isAllPages ? (
          <AppLink className="logo" page="login" aria-label="Dayloom">
            <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
            <span>dayloom</span>
          </AppLink>
        ) : (
          <Link className="logo" to="/" aria-label="Dayloom landing">
            <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
            <span>dayloom</span>
          </Link>
        )}
        <div className="login-topbar-right">
          <span className="login-top-note">A little more meaning, in your own space.</span>
          <ThemeSwitcher />
        </div>
      </div>

      <div className="login-layout">
        <Tilt3D className="login-visual" maxTilt={4} lift={6} aria-label="A few moments worth keeping">
          <div className="login-visual-glow" aria-hidden="true" />
          <div>
            <span className="login-label">
              <span className="online-dot" aria-hidden="true" /> YOUR PRIVATE 3D MEMORY SPACE
            </span>
            <h1>
              Keep the days<br />that <em>feel like you.</em>
            </h1>
            <p>Photos are the start. The story—and the feeling—are yours.</p>
          </div>

          <div className="login-photo-stack" aria-hidden="true">
            <div className="login-orbit" />
            <div className="login-polaroid login-polaroid--one">
              <div className="login-photo p5" />
              <span>somewhere, slowly</span>
            </div>
            <div className="login-polaroid login-polaroid--two">
              <div className="login-photo p4" />
              <span>my favorite people</span>
            </div>
            <div className="login-polaroid login-polaroid--three">
              <div className="login-photo p2" />
              <span>same table, again</span>
            </div>
            <div className="login-label-tag">saved<br />with love</div>
          </div>

          <div className="login-privacy-note">
            <span aria-hidden="true">✳</span> Only you decide what to share.
          </div>
        </Tilt3D>

        <div className="login-form-wrap">
          <Tilt3D className="login-form-tilt" maxTilt={3.5} lift={4} glare={false}>
            <form className="login-form" noValidate onSubmit={handleSubmit}>
              <span className="form-step">WELCOME TO YOUR SPACE</span>
              <h2>Come on in.</h2>
              <p className="form-intro">
                {demoMode
                  ? 'Live preview mode — click below to explore every page and feature.'
                  : 'Sign in and pick up right where your memories left off.'}
              </p>

              {errorMessage && (
                <p className="form-alert" role="alert">
                  {errorMessage}
                </p>
              )}

              {isAllPages ? (
                <AppLink className="google-button" page="home">
                  <span className="google-g" aria-hidden="true">G</span>
                  Continue with Google
                  <span className="button-arrow" aria-hidden="true">↗</span>
                </AppLink>
              ) : (
                <button
                  type="button"
                  className="google-button"
                  onClick={handleGoogleSignIn}
                  disabled={redirecting}
                >
                  <span className="google-g" aria-hidden="true">G</span>
                  {redirecting ? 'Redirecting to Google…' : 'Continue with Google'}
                  <span className="button-arrow" aria-hidden="true">↗</span>
                </button>
              )}

              <div className="form-divider" role="separator">
                <span aria-hidden="true" />OR<span aria-hidden="true" />
              </div>

              <label className="form-label" htmlFor="dayloom-email">
                Email address
              </label>
              <input
                id="dayloom-email"
                type="email"
                autoComplete="email"
                autoCapitalize="none"
                spellCheck={false}
                placeholder="you@example.com"
                value={email}
                aria-invalid={emailInvalid || undefined}
                aria-describedby={formNotice ? 'login-form-notice' : undefined}
                onChange={(event) => {
                  setEmail(event.target.value);
                  clearNotice();
                }}
              />

              <label className="consent-row">
                <input
                  type="checkbox"
                  checked={agreed}
                  onChange={(event) => {
                    setAgreed(event.target.checked);
                    clearNotice();
                  }}
                />
                <span>
                  I’m 18 or older and agree to the{' '}
                  <button
                    type="button"
                    className="inline-link-btn"
                    onClick={() => setPolicyModal('terms')}
                  >
                    Terms
                  </button>{' '}
                  &amp;{' '}
                  <button
                    type="button"
                    className="inline-link-btn"
                    onClick={() => setPolicyModal('privacy')}
                  >
                    Privacy Policy
                  </button>
                  .
                </span>
              </label>

              {formNotice && (
                <p id="login-form-notice" className="form-notice" role="status">
                  {formNotice}
                </p>
              )}

              {isAllPages ? (
                <AppLink className="email-button" page="home">
                  Email me a sign-in link <span aria-hidden="true">→</span>
                </AppLink>
              ) : (
                <button type="submit" className="email-button">
                  Email me a sign-in link <span aria-hidden="true">→</span>
                </button>
              )}

              <p className="form-footnote">
                No password to remember. New here? Your private vault is created automatically.
              </p>
            </form>
          </Tilt3D>

          <p className="login-made-for">
            A soft place to land, <span>and keep the good bits.</span>
          </p>
        </div>
      </div>

      {activePolicy && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="policy-modal-title"
          onClick={() => setPolicyModal(null)}
        >
          <div className="modal-card" onClick={(event) => event.stopPropagation()}>
            <span className="lab">{activePolicy.eyebrow}</span>
            <h3 id="policy-modal-title">{activePolicy.title}</h3>
            <p>{activePolicy.body}</p>
            <button type="button" className="btn" onClick={() => setPolicyModal(null)}>
              Got it
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
