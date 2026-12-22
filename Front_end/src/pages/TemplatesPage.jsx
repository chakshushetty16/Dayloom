import { AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';

export function TemplatesPage() {
  return (
    <section className="page app-page" id="s-pick">
      {/* BACKEND: GET /templates?format&type · POST /reference-requests (file + rights confirmation) · GET /usage (free generations left) */}
      <Nav active="studio" />
      <main className="wrap">
        <div className="step">
          <span className="on">
            <b>1</b>Pick a design
          </span>
          <span>
            <b>2</b>Make it yours
          </span>
          <span>
            <b>3</b>Export
          </span>
        </div>
        <div className="row" style={{ marginBottom: 16 }}>
          <span className="chip on">All</span>
          <span className="chip">Story 9:16</span>
          <span className="chip">Post 4:5</span>
          <span className="chip">Day</span>
          <span className="chip">Week</span>
          <span className="chip">Month</span>
          <span className="chip">Trip</span>
          <span className="pill" style={{ marginLeft: 'auto', color: 'var(--teal)' }}>
            1 free generation left
          </span>
        </div>
        <div className="g4">
          <AppLink page="customize" className="tpl t1 sel">
            <div className="ph p1" />
            <h3>
              Slow &amp; <i>sunny.</i>
            </h3>
          </AppLink>
          <AppLink page="customize" className="tpl t2 ">
            <div className="ph p3" />
            <h3>A week of small wins.</h3>
          </AppLink>
          <AppLink page="customize" className="tpl t3 ">
            <div className="ph p7" />
            <h3>OCTOBER</h3>
          </AppLink>
          <AppLink page="customize" className="tpl t4 ">
            <div className="ph p8" />
            <h3>Away.</h3>
          </AppLink>
          <AppLink page="customize" className="tpl t5 ">
            <div className="ph p4" />
            <h3>Saturday, sorted.</h3>
          </AppLink>
          <AppLink page="customize" className="tpl t6 ">
            <div className="ph p2" />
            <h3>golden hour</h3>
          </AppLink>
          <AppLink
            page="customize"
            className="drop"
            style={{
              gridColumn: 'span 2',
              display: 'grid',
              placeContent: 'center',
              textAlign: 'center',
            }}
          >
            <b style={{ fontSize: 18 }}>＋ Bring your own reference</b>
            <span className="mut">
              Upload a design you love. We’ll recreate it with your photos.
            </span>
          </AppLink>
        </div>
        <div className="row" style={{ marginTop: 20 }}>
          <AppLink className="btn" page="customize">
            Use this design
          </AppLink>
        </div>
      </main>
    </section>
  );
}
