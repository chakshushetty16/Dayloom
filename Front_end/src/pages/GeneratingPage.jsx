import { AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';

export function GeneratingPage() {
  return (
    <section className="page app-page" id="generating">
      {/* BACKEND: POST /stories → {jobId} · GET /jobs/:id (status + progress; poll or SSE) · when done → redirect to /stories/:id */}
      <Nav active="journal" />
      <main className="wrap" style={{ maxWidth: 720, textAlign: 'center' }}>
        <div className="step" style={{ justifyContent: 'center' }}>
          <span className="on">
            <b>1</b>Story type
          </span>
          <span className="on">
            <b>2</b>Add photos
          </span>
          <span className="on">
            <b>3</b>First draft
          </span>
        </div>
        <h1 style={{ fontSize: 40 }}>Writing your first draft…</h1>
        <p className="mut" style={{ margin: '6px 0 18px' }}>
          This usually takes about 20 seconds. You can leave this page — we’ll keep working.
        </p>
        <div className="card" style={{ textAlign: 'left' }}>
          <div
            className="g4"
            style={{ gridTemplateColumns: 'repeat(6,1fr)', gap: 8, marginBottom: 16 }}
          >
            <div className="ph p1" style={{ minHeight: 56 }} />
            <div className="ph p2" style={{ minHeight: 56 }} />
            <div className="ph p3" style={{ minHeight: 56 }} />
            <div className="ph p4" style={{ minHeight: 56 }} />
            <div className="ph p5" style={{ minHeight: 56 }} />
            <div className="ph p6" style={{ minHeight: 56 }} />
          </div>
          <div className="prog">
            <i />
          </div>
          <ul className="chk">
            <li className="done">
              Photos uploaded <span className="dim">6 of 6</span>
            </li>
            <li className="done">Reading time and place from your photos</li>
            <li className="now">Grouping photos into moments</li>
            <li>Writing your story</li>
            <li>Placing your photos in the story</li>
          </ul>
        </div>
        <div className="row" style={{ justifyContent: 'center', marginTop: 20 }}>
          <AppLink className="btn" page="editor">
            Preview the draft
          </AppLink>
          <AppLink className="btn o" page="create">
            Cancel
          </AppLink>
        </div>
      </main>
    </section>
  );
}
