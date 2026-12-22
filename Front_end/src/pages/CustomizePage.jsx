import { AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';

export function CustomizePage() {
  return (
    <section className="page app-page" id="s-edit">
      {/* BACKEND: GET /assets?source=uploads|vault · POST /designs {templateId, slots[], title, colors} · POST /captions {designId|storyId, tone} · autosave PATCH /designs/:id */}
      <Nav active="studio" />
      <main className="wrap">
        <div className="step">
          <span className="on">
            <b>1</b>Pick a design
          </span>
          <span className="on">
            <b>2</b>Make it yours
          </span>
          <span>
            <b>3</b>Export
          </span>
        </div>
        <div className="tri">
          <aside>
            <div className="row" style={{ marginBottom: 10 }}>
              <span className="chip on">Uploads</span>
              <span className="chip">Vault</span>
            </div>
            <div className="g2" style={{ gap: 10 }}>
              <div className="ph p1" style={{ minHeight: 70 }} />
              <div className="ph p2" style={{ minHeight: 70 }} />
              <div className="ph p3" style={{ minHeight: 70 }} />
              <div className="ph p4" style={{ minHeight: 70 }} />
              <div className="ph p5" style={{ minHeight: 70 }} />
              <div className="ph p6" style={{ minHeight: 70 }} />
            </div>
            <p className="dim" style={{ marginTop: 8 }}>
              Tap a photo to place it
            </p>
          </aside>
          <div className="phone">
            <div className="tpl t1">
              <div className="ph p1" />
              <h3>
                Slow &amp; <i>sunny.</i>
              </h3>
            </div>
          </div>
          <aside>
            <div className="row" style={{ marginBottom: 12 }}>
              <span className="chip">Text</span>
              <span className="chip">Style</span>
              <span className="chip on">Captions</span>
            </div>
            <b>Title</b>
            <input defaultValue="Slow & sunny." style={{ margin: '6px 0 12px' }} />
            <b>Colours</b>
            <div className="sw" style={{ margin: '6px 0 12px' }}>
              <i style={{ background: 'var(--coral)' }} />
              <i style={{ background: 'var(--amber)' }} />
              <i style={{ background: 'var(--teal)' }} />
              <i style={{ background: 'var(--lav)' }} />
              <i style={{ background: 'var(--ink)' }} />
            </div>
            <b>Caption ideas</b>
            <div className="cap on" style={{ marginTop: 8 }}>
              <span className="lab">Heartfelt</span>
              <br />
              Slow ride, strong coffee, the whole family outside. Days like this are the point.
            </div>
            <div className="cap">
              <span className="lab" style={{ color: 'var(--teal)' }}>
                Short &amp; sweet
              </span>
              <br />
              Sunny. Slow. Perfect.
            </div>
            <AppLink className="btn w" page="export">
              Continue to export
            </AppLink>
          </aside>
        </div>
      </main>
    </section>
  );
}
