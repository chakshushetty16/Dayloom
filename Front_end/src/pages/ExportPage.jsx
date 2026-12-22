import { AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';

export function ExportPage() {
  return (
    <section className="page app-page" id="s-export">
      {/* BACKEND: POST /renders {designId, format} → job → GET /renders/:id (PNG url) · ledger: generation +1 · GET /usage · POST /billing/checkout */}
      <Nav active="studio" />
      <main className="wrap">
        <div className="step">
          <span className="on">
            <b>1</b>Pick a design
          </span>
          <span className="on">
            <b>2</b>Make it yours
          </span>
          <span className="on">
            <b>3</b>Export
          </span>
        </div>
        <div className="g2" style={{ alignItems: 'start' }}>
          <div className="phone">
            <div className="tpl t1">
              <div className="ph p1" />
              <h3>
                Slow &amp; <i>sunny.</i>
              </h3>
            </div>
          </div>
          <div>
            <div className="card">
              <h2 style={{ fontSize: 26 }}>Your post is ready</h2>
              <div style={{ margin: '12px 0', lineHeight: 2.1 }}>
                <label>
                  <input type="radio" name="f" defaultChecked /> <b>Story</b>{' '}
                  <span className="dim">1080 × 1920</span>
                </label>
                <br />
                <label>
                  <input type="radio" name="f" /> <b>Post</b>{' '}
                  <span className="dim">1080 × 1350</span>
                </label>
                <br />
                <label>
                  <input type="radio" name="f" /> <b>Square</b>{' '}
                  <span className="dim">1080 × 1080</span>
                </label>
              </div>
              <div className="row">
                <AppLink className="btn" page="export">
                  Download PNG
                </AppLink>
                <AppLink className="btn o" page="export">
                  Copy caption
                </AppLink>
              </div>
            </div>
            <div className="card" style={{ margin: '14px 0' }}>
              <span className="lab">Caption</span>
              <p>
                Slow ride, strong coffee, the whole family outside. Days like this are the point.
              </p>
            </div>
            <div className="lock">
              <span className="lab" style={{ color: 'var(--amber)' }}>
                Free generation used
              </span>
              <h2 style={{ fontSize: 24, margin: '4px 0' }}>Want another design?</h2>
              <p style={{ color: '#c9c8e4', marginBottom: 12 }}>
                First generation was free. More designs are pay-per-template.
              </p>
              <AppLink className="btn" page="plans">
                Generate another design
              </AppLink>
            </div>
          </div>
        </div>
      </main>
    </section>
  );
}
