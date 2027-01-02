import { useContext, useEffect, useState } from 'react';
import { useAuth } from '../auth/AuthContext';
import { AmbientField } from '../components/AmbientField';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { MemoryCardScene } from '../components/MemoryCardScene';
import { Nav } from '../components/Nav';
import { Tilt3D } from '../components/Tilt3D';
import { useDriveConnection } from '../hooks/useDriveConnection';
import { isDemoMode, listDemoStories } from '../lib/demoMode';
import { listStories } from '../lib/storiesApi';
import { formatStoryDate } from '../lib/storyOptions';

const MEMORY_CARDS = [
  { title: 'The softest Saturday', meta: 'DAY · 08 NOV', photo: 'p1', scene: 'sun', note: 'Sun on the long way home.' },
  { title: 'Somewhere by the sea', meta: 'TRIP · 3 DAYS', photo: 'p5', scene: 'sea', note: 'Salt air, zero plans.' },
  { title: 'Coffee with Priya', meta: 'DAY · 02 NOV', photo: 'p2', scene: 'coffee', note: 'One more for the road.' },
];

function Sparkle({ className = '' }) {
  return (
    <span className={className ? `sparkle ${className}` : 'sparkle'} aria-hidden="true">
      ✳
    </span>
  );
}

export function HomePage() {
  const isAllPages = useContext(AllPagesContext);
  const { user } = useAuth();
  const drive = useDriveConnection({ enabled: !isAllPages });
  const firstName = user?.full_name?.trim().split(/\s+/)[0];
  const [recentStories, setRecentStories] = useState([]);

  useEffect(() => {
    if (isAllPages) return undefined;
    if (isDemoMode()) {
      const page = listDemoStories();
      setRecentStories((page.items || []).slice(0, 3));
      return undefined;
    }
    let active = true;
    listStories({ page: 1, pageSize: 3 })
      .then((page) => {
        if (active && Array.isArray(page.items)) {
          setRecentStories(page.items);
        }
      })
      .catch(() => {
        // Keep curated sample cards if backend is unavailable or has no stories yet.
      });
    return () => {
      active = false;
    };
  }, [isAllPages]);

  const cardData =
    recentStories.length > 0
      ? recentStories.map((story, idx) => {
          const fallback = MEMORY_CARDS[idx % MEMORY_CARDS.length];
          const excerpt =
            story.content?.subtitle ||
            story.plain_text?.replace(/\s+/g, ' ').trim().slice(0, 72) ||
            'Open to continue shaping this story.';
          return {
            id: story.id,
            title: story.title,
            meta: `${story.story_type.replace(/_/g, ' ').toUpperCase()} · ${formatStoryDate(story.created_at) || story.status.toUpperCase()}`,
            photo: story.photo || fallback.photo,
            scene: story.scene || fallback.scene,
            note: excerpt,
            to:
              story.status === 'generating'
                ? `/generating?storyId=${encodeURIComponent(story.id)}`
                : `/editor?storyId=${encodeURIComponent(story.id)}`,
          };
        })
      : MEMORY_CARDS;

  return (
    <section className="page app-page" id="home">
      {/* BACKEND: GET /api/v1/auth/me · GET /api/v1/integrations/google/drive/status · GET /stories?limit=4 */}
      <AmbientField count={20} disabled={isAllPages} />
      <Nav active="home" />

      <main className="wrap dashboard-wrap">
        <div className="dashboard-heading">
          <div>
            <p className="eyebrow">
              <Sparkle /> YOUR OWN LITTLE MEMORY SPACE
            </p>
            <h1>
              {firstName ? `Hey, ${firstName}.` : 'Hey, you.'}
              <br />
              <em>What’s worth keeping?</em>
            </h1>
            <p className="dashboard-lede">A good day doesn’t need a big reason to be remembered.</p>
          </div>
          <AppLink className="btn dashboard-new-story" page="create">
            <span aria-hidden="true">＋</span> Start a story
          </AppLink>
        </div>

        {!isAllPages && !drive.loading && !drive.connected && (
          <div style={{ marginBottom: 24 }}>
            <DriveSetupCard drive={drive} compact />
          </div>
        )}

        <Tilt3D className="dashboard-hero" maxTilt={2.5} lift={4} style={{ borderRadius: 34 }}>
          <div className="dashboard-hero-copy">
            <span className="hero-kicker">
              <span className="online-dot" aria-hidden="true" /> YOUR NEXT GOOD THING
            </span>
            <h2>
              Make a memory
              <br />
              <span>out of the everyday.</span>
            </h2>
            <p>Pick a few photos. Add what you remember. Dayloom helps the story take shape in depth.</p>
            <div className="hero-actions">
              <AppLink className="btn btn-lime" page="create">
                Start with photos <span aria-hidden="true">↗</span>
              </AppLink>
              <AppLink className="hero-text-link" page="vault">
                Wander through your vault <span aria-hidden="true">→</span>
              </AppLink>
            </div>
            <div className="hero-trust">
              <span aria-hidden="true">✦</span> Private by default. Always yours to edit.
            </div>
          </div>

          <div className="dashboard-hero-art" aria-hidden="true">
            <div className="hero-orbit hero-orbit--one" />
            <div className="hero-orbit hero-orbit--two" />
            <div className="hero-note--back">
              <span>little things</span>
              <b>big feeling</b>
            </div>
            <div className="hero-polaroid hero-polaroid--left">
              <div className="hero-photo p4" />
              <span>the best people</span>
            </div>
            <div className="hero-polaroid hero-polaroid--main">
              <div className="hero-photo p1" />
              <span>outside until golden</span>
            </div>
            <div className="hero-polaroid hero-polaroid--right">
              <div className="hero-photo p2" />
              <span>one more coffee</span>
            </div>
            <span className="hero-sticker">
              keep
              <br />
              this
            </span>
            <Sparkle className="hero-sparkle" />
          </div>
        </Tilt3D>

        <div className="dashboard-section-head">
          <div>
            <p className="eyebrow">PICK YOUR VIBE</p>
            <h2>Two ways to make it yours.</h2>
          </div>
          <span className="section-note">Use one, or make a little magic with both.</span>
        </div>

        <section className="dashboard-tools" aria-label="Choose a Dayloom space">
          <Tilt3D className="tool-card-tilt" maxTilt={5.5} lift={8}>
            <AppLink className="tool-card tool-card--journal" page="create">
              <div className="tool-card-art tool-card-art--journal" aria-hidden="true">
                <div className="mini-frame mini-frame--one p2" />
                <div className="mini-frame mini-frame--two p3" />
                <span className="mini-sticker">a day well kept</span>
              </div>
              <div className="tool-card-copy">
                <span className="tool-tag">01 · YOUR JOURNAL</span>
                <h3>
                  Make a story
                  <br />
                  out of your photos.
                </h3>
                <p>For a day, a week, a month, or somewhere in between.</p>
                <span className="tool-action">
                  Start a journal <b aria-hidden="true">↗</b>
                </span>
              </div>
            </AppLink>
          </Tilt3D>

          <Tilt3D className="tool-card-tilt" maxTilt={5.5} lift={8}>
            <AppLink className="tool-card tool-card--studio" page="templates">
              <div className="tool-card-art tool-card-art--studio" aria-hidden="true">
                <div className="studio-collage studio-collage--one p5" />
                <div className="studio-collage studio-collage--two p7" />
                <div className="studio-collage studio-collage--three p4" />
                <span className="studio-label">NO. 04 / THE GOOD STUFF</span>
              </div>
              <div className="tool-card-copy">
                <span className="tool-tag">02 · TEMPLATE STUDIO</span>
                <h3>
                  Make a little
                  <br />
                  thing of beauty.
                </h3>
                <p>Try a collage, poster, photo card, or something all your own.</p>
                <span className="tool-action">
                  Make a design <b aria-hidden="true">↗</b>
                </span>
              </div>
            </AppLink>
          </Tilt3D>
        </section>

        <section className="memories-section">
          <div className="dashboard-section-head">
            <div>
              <p className="eyebrow">BACK THROUGH THE CAMERA ROLL</p>
              <h2>Little moments, lately.</h2>
            </div>
            <AppLink className="section-link" page="vault">
              See your whole vault <span aria-hidden="true">↗</span>
            </AppLink>
          </div>
          <div className="memory-grid">
            {cardData.map((memory, index) => (
              <Tilt3D key={memory.id || memory.title} className="memory-tile-tilt" maxTilt={6} lift={10}>
                <AppLink className={`memory-tile memory-tile--${index + 1}`} page="editor" to={memory.to}>
                  <div className={`memory-tile-photo memory-tile-photo--${memory.scene}`}>
                    <div className={`memory-tile-bg ${memory.photo}`} aria-hidden="true" />
                    <MemoryCardScene scene={memory.scene} />
                    <span className="memory-tile-index">0{index + 1}</span>
                    <span className="memory-tile-open" aria-hidden="true">↗</span>
                  </div>
                  <div className="memory-tile-copy">
                    <span className="memory-meta">{memory.meta}</span>
                    <h3>{memory.title}</h3>
                    <p>“{memory.note}”</p>
                  </div>
                </AppLink>
              </Tilt3D>
            ))}
          </div>
        </section>

        <section className="dashboard-bottom-note">
          <span className="bottom-flower" aria-hidden="true">✿</span>
          <p>
            Not every day needs a highlight.
            <br />
            <strong>Every day can still be yours.</strong>
          </p>
          <AppLink page="create" className="bottom-note-link">
            Make room for a little story <span aria-hidden="true">↗</span>
          </AppLink>
        </section>
      </main>
    </section>
  );
}
