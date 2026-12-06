import { useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { AllPagesContext, AppLink } from '../components/AppLink';

export function LoginPage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();

  function handleSubmit(e) {
    e.preventDefault();
    if (isAllPages) {
      window.location.hash = '#home';
    } else {
      navigate('/home');
    }
  }

  return (
    <section className="page" id="login">
      {/* BACKEND: POST /auth/magic-link · GET /auth/google · POST /auth/session · age confirmation stored on user */}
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
          action={isAllPages ? '#home' : '/home'}
          onSubmit={handleSubmit}
        >
          <h1 style={{ fontSize: 38 }}>Welcome back</h1>
          <p className="mut">Sign in to see your memories on any device.</p>
          <AppLink className="btn o w" page="home">
            Continue with Google
          </AppLink>
          <p className="dim" style={{ textAlign: 'center' }}>
            or
          </p>
          <label>
            Email
            <input type="email" placeholder="you@example.com" />
          </label>
          <label className="row" style={{ fontSize: 12 }}>
            <input type="checkbox" /> I’m 18 or older and agree to the Terms &amp; Privacy Policy
          </label>
          <AppLink className="btn w" page="home">
            Email me a sign-in link
          </AppLink>
          <p className="dim">
            No password. New here? Your private vault is created automatically.
          </p>
        </form>
      </div>
    </section>
  );
}
