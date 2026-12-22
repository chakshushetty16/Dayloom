import { useContext } from 'react';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DrivePhotoSection } from '../components/DrivePhotoSection';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { Nav } from '../components/Nav';
import { useDriveConnection } from '../hooks/useDriveConnection';

export function VaultPage() {
  const isAllPages = useContext(AllPagesContext);
  const drive = useDriveConnection({ enabled: !isAllPages });

  return (
    <section className="page app-page" id="vault">
      {/* BACKEND: GET /api/v1/media · GET /api/v1/media/{id}/preview · GET /api/v1/integrations/google/drive/status */}
      <Nav active="vault" />
      <main className="wrap">
        <div className="side">
          <aside className="card" style={{ alignSelf: 'start' }}>
            <input placeholder="Search…" />
            <div style={{ margin: '12px 0', lineHeight: 2.2 }}>
              <b>All memories</b>
              <br />
              Days
              <br />
              Weeks
              <br />
              Months
              <br />
              Trips
              <br />
              Favourites
            </div>
            <p className="lab">Tags</p>
            <div className="row" style={{ marginTop: 6 }}>
              <span className="chip">#family</span>
              <span className="chip">#cafe</span>
              <span className="chip">#travel</span>
            </div>
          </aside>
          <div>
            <div className="row" style={{ marginBottom: 14 }}>
              <h1 style={{ fontSize: 36 }}>Your vault</h1>
              <span className="chip on" style={{ marginLeft: 'auto' }}>
                Timeline
              </span>
              <span className="chip">Calendar</span>
            </div>
            {!isAllPages && (
              <div style={{ display: 'grid', gap: 14 }}>
                <DriveSetupCard drive={drive} compact />
                <DrivePhotoSection
                  drive={drive}
                  heading="Drive photo previews"
                  emptyText="Upload a photo to see live authenticated previews streamed from Google Drive."
                  columnsClass="g3"
                />
              </div>
            )}
            <div
              className="card"
              style={{ display: 'flex', gap: 16, alignItems: 'center', marginTop: 16, marginBottom: 16 }}
            >
              <div className="ph p6" style={{ width: 120, minHeight: 80 }} />
              <div>
                <span className="lab">On this day · 1 year ago</span>
                <h2 style={{ fontSize: 24 }}>A slow Saturday by the lake</h2>
                <span className="dim">You wrote: “The kids raced down the hill.”</span>
              </div>
            </div>
            <div className="g3">
              <AppLink className="card" page="editor" style={{ padding: 10 }}>
                <div className="ph p1" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Slow &amp; sunny Saturday</b>
                <span className="dim">Day · 8 Nov</span>
              </AppLink>
              <AppLink className="card" page="editor" style={{ padding: 10 }}>
                <div className="ph p8" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Weekend away</b>
                <span className="dim">Trip · 3 days</span>
              </AppLink>
              <AppLink className="card" page="editor" style={{ padding: 10 }}>
                <div className="ph p7" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>October in 31 days</b>
                <span className="dim">Month · Oct</span>
              </AppLink>
              <AppLink className="card" page="editor" style={{ padding: 10 }}>
                <div className="ph p2" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Coffee with Priya</b>
                <span className="dim">Day · 2 Nov</span>
              </AppLink>
              <AppLink className="card" page="editor" style={{ padding: 10 }}>
                <div className="ph p3" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>A week of small wins</b>
                <span className="dim">Week · 27 Oct</span>
              </AppLink>
              <AppLink className="card" page="editor" style={{ padding: 10 }}>
                <div className="ph p5" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Beach morning</b>
                <span className="dim">Day · 19 Oct</span>
              </AppLink>
            </div>
            <div className="card" style={{ marginTop: 16 }}>
              <b>This week</b> <span className="dim">· most energy: Saturday</span>
              <div className="bar" style={{ marginTop: 12 }}>
                <i style={{ height: '45%' }} />
                <i style={{ height: '65%' }} />
                <i style={{ height: '35%' }} />
                <i style={{ height: '55%' }} />
                <i style={{ height: '80%' }} />
                <i className="h" style={{ height: '100%' }} />
                <i style={{ height: '70%' }} />
              </div>
            </div>
          </div>
        </div>
      </main>
    </section>
  );
}
