import { useContext } from 'react';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DrivePhotoSection } from '../components/DrivePhotoSection';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { Nav } from '../components/Nav';
import { useDriveConnection } from '../hooks/useDriveConnection';

export function CreatePage() {
  const isAllPages = useContext(AllPagesContext);
  const drive = useDriveConnection({ enabled: !isAllPages });

  return (
    <section className="page app-page" id="j-create">
      {/* BACKEND: POST /api/v1/media/upload · GET /api/v1/media · GET /api/v1/media/{id}/preview */}
      <Nav active="journal" />
      <main className="wrap">
        <div style={{ maxWidth: 860, margin: 'auto' }}>
          <div className="step">
            <span className="on">
              <b>1</b>Story type
            </span>
            <span className="on">
              <b>2</b>Add photos
            </span>
            <span>
              <b>3</b>First draft
            </span>
          </div>
          {!isAllPages && !drive.connected && (
            <div style={{ marginBottom: 18 }}>
              <DriveSetupCard drive={drive} compact />
            </div>
          )}
          <div className="g4">
            <label className="tile on">
              <b>My day</b>
              <br />
              <span className="dim" style={{ color: '#ffe6e1' }}>
                Today, as a story
              </span>
            </label>
            <label className="tile">
              <b>My week</b>
              <br />
              <span className="dim">A week in rhythm</span>
            </label>
            <label className="tile">
              <b>My month</b>
              <br />
              <span className="dim">In chapters</span>
            </label>
            <label className="tile">
              <b>My trip</b>
              <br />
              <span className="dim">A journey, relived</span>
            </label>
          </div>
          <div className="g2" style={{ margin: '18px 0' }}>
            <input type="date" defaultValue="2026-11-08" />
            <input placeholder="Title (optional)" />
          </div>
          {isAllPages ? (
            <div className="drop">
              <div className="row">
                <b>6 photos added</b>
                <span className="dim">· 1 photo = 1 upload</span>
              </div>
              <div className="g4" style={{ margin: '12px 0' }}>
                <div className="ph p1" />
                <div className="ph p2" />
                <div className="ph p3" />
                <div className="ph p4" />
                <div className="ph p5" />
                <div className="ph p6" />
                <div
                  className="ph"
                  style={{
                    background: 'var(--surface-solid)',
                    border: '2px dashed var(--coral)',
                    display: 'grid',
                    placeItems: 'center',
                    color: 'var(--coral)',
                    fontSize: 28,
                  }}
                >
                  +
                </div>
              </div>
              <p className="dim" style={{ marginBottom: 10 }}>
                Drag more photos here, or paste an album link
              </p>
              <textarea rows={2} placeholder="Add a note or voice memo (optional)" />
            </div>
          ) : (
            <>
              <DrivePhotoSection
                drive={drive}
                heading="Add photos from your device to Google Drive"
                emptyText="Drag & drop photos here or click Upload photos to save them to your Drive vault."
                columnsClass="g4"
              />
              <div className="card" style={{ marginTop: 14 }}>
                <textarea rows={2} placeholder="Add a note or voice memo (optional)" />
              </div>
            </>
          )}
          <div className="row" style={{ marginTop: 18 }}>
            <AppLink className="btn" page="generating">
              Write my first draft
            </AppLink>
            <span className="dim">Takes about 20 seconds</span>
            <span className="pill" style={{ marginLeft: 'auto' }}>
              Free plan · 4 of 10 uploads left
            </span>
          </div>
        </div>
      </main>
    </section>
  );
}
