import { AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';

export function EditorPage() {
  return (
    <section className="page app-page" id="j-editor">
      {/* BACKEND: GET/PATCH /stories/:id (autosave + version) · POST /stories/:id/regenerate · PUT /stories/:id/answers · POST /stories/:id/save */}
      <Nav active="journal" />
      <main className="wrap">
        <div className="row" style={{ marginBottom: 14 }}>
          <AppLink page="create">
            <b>‹ My day</b>
          </AppLink>
          <span className="dim">Saturday, 8 Nov · autosaved</span>
          <AppLink className="btn o" page="vault" style={{ marginLeft: 'auto' }}>
            Save to vault
          </AppLink>
          <AppLink className="btn" page="templates">
            Make a post from this
          </AppLink>
        </div>
        <div className="g2" style={{ gridTemplateColumns: '2fr 1fr', alignItems: 'start' }}>
          <article className="card" style={{ padding: 28 }}>
            <div className="row">
              <span className="lab">Saturday · 8 Nov · 12 photos</span>
              <span className="chip" style={{ marginLeft: 'auto' }}>
                Draft · edit anything
              </span>
            </div>
            <h1
              contentEditable
              suppressContentEditableWarning
              style={{ fontSize: 32, margin: '6px 0 10px' }}
            >
              A Saturday of sunshine &amp; strong coffee
            </h1>
            <p contentEditable suppressContentEditableWarning>
              You started the morning with a bike ride along the lake, then stopped for coffee at
              a tiny corner café. The first sip was worth the early alarm.
            </p>
            <div className="ph p2" style={{ minHeight: 190, margin: '14px 0' }} />
            <p contentEditable suppressContentEditableWarning>
              By afternoon the whole family was at the park, and you stayed outside until the light
              turned gold.
            </p>
            <div className="g2" style={{ marginTop: 14 }}>
              <div className="ph p1" style={{ minHeight: 130 }} />
              <div className="ph p3" style={{ minHeight: 130 }} />
            </div>
          </article>
          <aside>
            <p className="lab" style={{ marginBottom: 8 }}>
              A few things we can’t know
            </p>
            <div className="card" style={{ marginBottom: 12 }}>
              <b>Best part of today?</b>
              <input defaultValue="The kids racing down the hill." style={{ marginTop: 8 }} />
            </div>
            <div className="card" style={{ marginBottom: 12 }}>
              <b>What gave you energy?</b>
              <div className="row" style={{ marginTop: 8 }}>
                <span className="chip on">Cycling</span>
                <span className="chip on">Fresh air</span>
                <span className="chip on">Family</span>
                <span className="chip">Coffee</span>
              </div>
            </div>
            <div className="card" style={{ marginBottom: 12 }}>
              <b>Anything you’d skip next time?</b>
              <input placeholder="Optional" style={{ marginTop: 8 }} />
            </div>
            <div className="card">
              <b>Energy today</b>
              <div className="row" style={{ marginTop: 8 }}>
                ●●●●○
              </div>
            </div>
            <p className="dim" style={{ marginTop: 8 }}>
              Every question can be skipped.
            </p>
          </aside>
        </div>
      </main>
    </section>
  );
}
