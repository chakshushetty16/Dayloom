import { useContext } from 'react';
import { useAuth } from '../auth/AuthContext';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { Nav } from '../components/Nav';
import { useDriveConnection } from '../hooks/useDriveConnection';

export function HomePage() {
  const isAllPages = useContext(AllPagesContext);
  const { user } = useAuth();
  const drive = useDriveConnection({ enabled: !isAllPages });
  const firstName = user?.full_name?.trim().split(/\s+/)[0];

  return (
    <section className="page" id="home">
      {/* BACKEND: GET /api/v1/auth/me · GET /api/v1/integrations/google/drive/status · GET /stories?limit=4 */}
      <Nav active="home" />
      <main className="wrap">
        <p className="lab">{!isAllPages && firstName ? `Good evening, ${firstName}` : 'Good evening'}</p>
        <h1 style={{ fontSize: 40 }}>What would you like to do today?</h1>
        {!isAllPages && (
          <div style={{ marginTop: 18 }}>
            <DriveSetupCard drive={drive} compact />
          </div>
        )}
        <div className="g2" style={{ margin: '20px 0' }}>
          <AppLink className="card" page="create">
            <div className="ph p1" style={{ minHeight: 150 }} />
            <h2 style={{ fontSize: 26, marginTop: 12 }}>My Journal</h2>
            <p className="mut">
              Turn your photos into a story you keep — day, week, month or trip.
            </p>
            <div className="row" style={{ margin: '10px 0' }}>
              <span className="chip">Day</span>
              <span className="chip">Week</span>
              <span className="chip">Month</span>
              <span className="chip">Trip</span>
            </div>
            <span className="btn">Start a story</span>
          </AppLink>
          <AppLink className="card" page="templates">
            <div className="g3" style={{ gap: 8, height: 150 }}>
              <div className="tpl t1" style={{ aspectRatio: 'auto' }}>
                <h3 style={{ fontSize: 16 }}>Slow &amp; sunny.</h3>
              </div>
              <div className="tpl t3" style={{ aspectRatio: 'auto' }}>
                <h3 style={{ fontSize: 16 }}>OCTOBER</h3>
              </div>
              <div className="tpl t4" style={{ aspectRatio: 'auto' }}>
                <h3 style={{ fontSize: 16 }}>Away.</h3>
              </div>
            </div>
            <h2 style={{ fontSize: 26, marginTop: 12 }}>Template Studio</h2>
            <p className="mut">
              Make a post-ready design for your feed or story, with caption ideas.
            </p>
            <div className="row" style={{ margin: '10px 0' }}>
              <span className="chip">Post</span>
              <span className="chip">Story</span>
              <span className="chip">Collage</span>
            </div>
            <span className="btn k">Design a post</span>
          </AppLink>
        </div>
        <p className="dim" style={{ textAlign: 'center', marginBottom: 18 }}>
          Two independent spaces — use either one, or both.
        </p>
        <p className="lab">Recent stories</p>
        <div className="g4" style={{ marginTop: 8 }}>
          <AppLink className="card" page="editor" style={{ padding: 8 }}>
            <div className="ph p1" style={{ minHeight: 100 }} />
            <b style={{ display: 'block', marginTop: 8 }}>Slow &amp; sunny Saturday</b>
            <span className="dim">Day · 8 Nov</span>
          </AppLink>
          <AppLink className="card" page="editor" style={{ padding: 8 }}>
            <div className="ph p8" style={{ minHeight: 100 }} />
            <b style={{ display: 'block', marginTop: 8 }}>Weekend away</b>
            <span className="dim">Trip · 3 days</span>
          </AppLink>
          <AppLink className="card" page="editor" style={{ padding: 8 }}>
            <div className="ph p7" style={{ minHeight: 100 }} />
            <b style={{ display: 'block', marginTop: 8 }}>October in 31 days</b>
            <span className="dim">Month · Oct</span>
          </AppLink>
          <AppLink className="card" page="editor" style={{ padding: 8 }}>
            <div className="ph p2" style={{ minHeight: 100 }} />
            <b style={{ display: 'block', marginTop: 8 }}>Coffee with Priya</b>
            <span className="dim">Day · 2 Nov</span>
          </AppLink>
        </div>
        <div className="drop" style={{ marginTop: 20 }}>
          <div className="row">
            <b>Have a reference design?</b>
            <span className="mut">Send it — we’ll make it yours with your photos.</span>
            <AppLink className="btn" page="templates" style={{ marginLeft: 'auto' }}>
              Upload reference
            </AppLink>
          </div>
        </div>
      </main>
    </section>
  );
}
