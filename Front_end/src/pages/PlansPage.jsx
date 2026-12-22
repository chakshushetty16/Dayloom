import { AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';
import { useTheme } from '../theme/ThemeContext';

export function PlansPage() {
  const { signOutDemo } = useTheme();

  return (
    <section className="page app-page" id="plans">
      {/* BACKEND: GET /me · GET /usage · GET /billing/portal · POST /billing/checkout · POST /account/export · DELETE /account */}
      <Nav active="home" />
      <main className="wrap">
        <p className="lab">Plan &amp; account</p>
        <h1 style={{ fontSize: 38 }}>Start free. Pay as you grow.</h1>
        <div className="g3" style={{ margin: '18px 0' }}>
          <div className="card">
            <span className="lab" style={{ color: 'var(--teal)' }}>
              Free
            </span>
            <h2 style={{ fontSize: 26 }}>10 uploads</h2>
            <p className="mut">+ 1 template generation, caption ideas included.</p>
          </div>
          <div className="card">
            <span className="lab">Storage</span>
            <h2 style={{ fontSize: 26 }}>Pay for storage</h2>
            <p className="mut">
              After 10 uploads, a minimal fee keeps your photos safe on any device.
            </p>
          </div>
          <div className="card">
            <span className="lab" style={{ color: 'var(--lav)' }}>
              Templates
            </span>
            <h2 style={{ fontSize: 26 }}>Pay per design</h2>
            <p className="mut">Only when you generate another design.</p>
          </div>
        </div>
        <div className="card" style={{ marginBottom: 16 }}>
          <b>Your usage</b>
          <div className="row" style={{ marginTop: 8 }}>
            <span>Uploads 6 / 10</span>
            <span>Template generations 1 / 1</span>
            <AppLink className="btn" style={{ marginLeft: 'auto' }} page="plans">
              Add storage
            </AppLink>
          </div>
        </div>
        <div className="card">
          <b>Account</b>
          <div className="row" style={{ marginTop: 10 }}>
            <AppLink className="btn o" page="plans">
              Export all my data
            </AppLink>
            <AppLink className="btn o" page="plans">
              Delete account
            </AppLink>
            <AppLink className="btn o" page="login" onClick={signOutDemo}>
              Sign out
            </AppLink>
          </div>
          <p className="dim" style={{ marginTop: 8 }}>
            Private by default. Nothing is public unless you export it.
          </p>
        </div>
      </main>
    </section>
  );
}
