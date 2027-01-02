import { useContext, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { Nav } from '../components/Nav';
import { UserAvatar } from '../components/UserAvatar';
import { useDriveConnection } from '../hooks/useDriveConnection';
import { exportDemoDataJson, isDemoMode } from '../lib/demoMode';

export function PlansPage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();
  const { user, signOut } = useAuth();
  const drive = useDriveConnection({ enabled: !isAllPages });
  const [notice, setNotice] = useState('');

  async function handleSignOut() {
    await signOut();
    navigate('/login', { replace: true });
  }

  function handleExportData() {
    if (!isDemoMode()) {
      setNotice('Full account data export is available when connected to the backend API.');
      return;
    }
    const blob = new Blob([exportDemoDataJson()], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'dayloom-preview-export.json';
    link.click();
    URL.revokeObjectURL(url);
    setNotice('Exported your preview stories and revisions as JSON.');
  }

  return (
    <section className="page app-page" id="plans">
      {/* BACKEND: GET /api/v1/auth/me · POST /api/v1/auth/logout · GET/POST /api/v1/integrations/google/drive/* */}
      <Nav active="home" />
      <main className="wrap">
        <p className="lab">Plan &amp; account</p>
        <h1 style={{ fontSize: 40, marginTop: 6 }}>Start free. Pay as you grow.</h1>
        <div className="g3" style={{ margin: '20px 0' }}>
          <div className="card">
            <span className="lab" style={{ color: 'var(--teal)' }}>
              Free
            </span>
            <h2 style={{ fontSize: 28, marginTop: 6 }}>10 uploads</h2>
            <p className="mut">+ 1 template generation, caption ideas included.</p>
          </div>
          <div className="card">
            <span className="lab">Storage</span>
            <h2 style={{ fontSize: 28, marginTop: 6 }}>Pay for storage</h2>
            <p className="mut">
              After 10 uploads, a minimal fee keeps your photos safe on any device.
            </p>
          </div>
          <div className="card">
            <span className="lab" style={{ color: 'var(--lav)' }}>
              Templates
            </span>
            <h2 style={{ fontSize: 28, marginTop: 6 }}>Pay per design</h2>
            <p className="mut">Only when you generate another design.</p>
          </div>
        </div>
        {!isAllPages && (
          <div style={{ marginBottom: 18 }}>
            <DriveSetupCard drive={drive} allowDisconnect />
          </div>
        )}
        <div className="card" style={{ marginBottom: 18 }}>
          <b>Your usage</b>
          <div className="row" style={{ marginTop: 10 }}>
            <span>Uploads 6 / 10</span>
            <span>Template generations 1 / 1</span>
            <AppLink className="btn" style={{ marginLeft: 'auto' }} page="templates">
              Explore templates
            </AppLink>
          </div>
        </div>
        {notice && (
          <p className="story-notice" role="status" style={{ marginBottom: 14 }}>
            {notice}
          </p>
        )}
        <div className="card">
          <b>Account</b>
          {!isAllPages && user && (
            <div className="row" style={{ marginTop: 12 }}>
              <UserAvatar user={user} size={42} />
              <div>
                {user.full_name && <b style={{ display: 'block' }}>{user.full_name}</b>}
                <span className="dim">{user.email}</span>
              </div>
            </div>
          )}
          <div className="row" style={{ marginTop: 14 }}>
            {isAllPages ? (
              <AppLink className="btn o" page="plans">
                Export all my data
              </AppLink>
            ) : (
              <button type="button" className="btn o" onClick={handleExportData}>
                Export all my data
              </button>
            )}
            <button
              type="button"
              className="btn o"
              onClick={() =>
                setNotice(
                  isDemoMode()
                    ? 'Account deletion is disabled in preview mode.'
                    : 'Account deletion requires confirming through the backend account API.'
                )
              }
            >
              Delete account
            </button>
            {isAllPages ? (
              <AppLink className="btn o" page="login">
                Sign out
              </AppLink>
            ) : (
              <button type="button" className="btn o" onClick={handleSignOut}>
                Sign out
              </button>
            )}
          </div>
          <p className="dim" style={{ marginTop: 10 }}>
            Private by default. Nothing is public unless you export it.
          </p>
        </div>
      </main>
    </section>
  );
}
