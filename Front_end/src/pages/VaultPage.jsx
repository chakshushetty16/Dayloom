import { useCallback, useContext, useEffect, useState } from 'react';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DrivePhotoSection } from '../components/DrivePhotoSection';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { Nav } from '../components/Nav';
import { useDriveConnection } from '../hooks/useDriveConnection';
import { deleteDemoStory, isDemoMode, listDemoStories } from '../lib/demoMode';
import { deleteStory, listStories } from '../lib/storiesApi';
import { formatStoryDate } from '../lib/storyOptions';

const STATUS_FILTERS = [
  { value: '', label: 'All' },
  { value: 'completed', label: 'Completed' },
  { value: 'draft', label: 'Drafts' },
  { value: 'generating', label: 'Generating' },
  { value: 'failed', label: 'Failed' },
];

export function VaultPage() {
  const isAllPages = useContext(AllPagesContext);
  const drive = useDriveConnection({ enabled: !isAllPages });

  const [stories, setStories] = useState([]);
  const [storyTotal, setStoryTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [tagFilter, setTagFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [storiesLoading, setStoriesLoading] = useState(false);
  const [storiesError, setStoriesError] = useState('');
  const [deletingStoryId, setDeletingStoryId] = useState('');
  const demoMode = isDemoMode();

  const loadStories = useCallback(async (statusValue) => {
    setStoriesLoading(true);
    setStoriesError('');
    if (demoMode) {
      const page = listDemoStories({ status: statusValue || '' });
      setStories(page.items || []);
      setStoryTotal(page.total || 0);
      setStoriesLoading(false);
      return;
    }
    try {
      const page = await listStories({
        status: statusValue || undefined,
        page: 1,
        pageSize: 24,
      });
      setStories(page.items || []);
      setStoryTotal(page.total || 0);
    } catch (err) {
      setStoriesError(err?.message || 'Unable to load stories.');
    } finally {
      setStoriesLoading(false);
    }
  }, [demoMode]);

  useEffect(() => {
    if (isAllPages) return;
    loadStories(statusFilter);
  }, [isAllPages, loadStories, statusFilter]);

  async function handleDeleteStory(e, storyId) {
    e.preventDefault();
    e.stopPropagation();
    if (!window.confirm('Delete this story and its revisions? Original Drive media stays safe.')) {
      return;
    }
    setDeletingStoryId(storyId);
    if (demoMode) {
      deleteDemoStory(storyId);
      setStories((prev) => prev.filter((item) => item.id !== storyId));
      setStoryTotal((prev) => Math.max(0, prev - 1));
      setDeletingStoryId('');
      return;
    }
    try {
      await deleteStory(storyId);
      setStories((prev) => prev.filter((item) => item.id !== storyId));
      setStoryTotal((prev) => Math.max(0, prev - 1));
    } catch (err) {
      setStoriesError(err?.message || 'Could not delete story.');
    } finally {
      setDeletingStoryId('');
    }
  }

  const normalizedQuery = searchQuery.trim().toLowerCase();
  const visibleStories = stories.filter((story) => {
    if (normalizedQuery) {
      const match =
        story.title?.toLowerCase().includes(normalizedQuery) ||
        story.plain_text?.toLowerCase().includes(normalizedQuery);
      if (!match) return false;
    }
    if (categoryFilter === 'day' && !['personal_memory', 'short_memory'].includes(story.story_type)) return false;
    if (categoryFilter === 'week' && story.story_type !== 'recap') return false;
    if (categoryFilter === 'month' && story.story_type !== 'detailed_journal') return false;
    if (categoryFilter === 'trip' && story.story_type !== 'trip_story') return false;
    if (categoryFilter === 'favourites' && story.status !== 'completed') return false;
    if (tagFilter && Array.isArray(story.tags) && !story.tags.includes(tagFilter)) return false;
    return true;
  });

  return (
    <section className="page app-page" id="vault">
      {/* BACKEND: GET /api/v1/stories · DELETE /api/v1/stories/{id} · GET /api/v1/media · GET /api/v1/integrations/google/drive/status */}
      <Nav active="vault" />
      <main className="wrap">
        <div className="side">
          <aside className="card" style={{ alignSelf: 'start' }}>
            <input
              placeholder="Search stories…"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <div style={{ margin: '12px 0', display: 'grid', gap: 4 }}>
              {[
                { id: 'all', label: 'All memories' },
                { id: 'day', label: 'Days' },
                { id: 'week', label: 'Weeks' },
                { id: 'month', label: 'Months' },
                { id: 'trip', label: 'Trips' },
                { id: 'favourites', label: 'Favourites' },
              ].map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setCategoryFilter(cat.id)}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    textAlign: 'left',
                    padding: '4px 0',
                    cursor: 'pointer',
                    color: categoryFilter === cat.id ? 'var(--coral)' : 'inherit',
                    fontWeight: categoryFilter === cat.id ? 700 : 400,
                    fontFamily: 'inherit',
                    fontSize: 'inherit',
                  }}
                >
                  {cat.label}
                </button>
              ))}
            </div>
            <p className="lab">Tags</p>
            <div className="row" style={{ marginTop: 6 }}>
              {['family', 'cafe', 'travel'].map((tag) => (
                <button
                  key={tag}
                  type="button"
                  className={`chip ${tagFilter === tag ? 'on' : ''}`}
                  style={{ cursor: 'pointer' }}
                  onClick={() => setTagFilter((prev) => (prev === tag ? '' : tag))}
                >
                  #{tag}
                </button>
              ))}
            </div>
          </aside>
          <div>
            <div className="row" style={{ marginBottom: 14 }}>
              <h1 style={{ fontSize: 36 }}>Your vault</h1>
              <AppLink className="btn" page="create" style={{ marginLeft: 'auto' }}>
                + New story
              </AppLink>
            </div>

            {!isAllPages && (
              <div className="card" style={{ marginBottom: 16 }}>
                <div className="row" style={{ justifyContent: 'space-between', marginBottom: 12, gap: 10 }}>
                  <div>
                    <b>Your stories</b>
                    <span className="dim" style={{ marginLeft: 8 }}>
                      · {storyTotal} saved
                    </span>
                  </div>
                  <div className="row" style={{ gap: 6 }}>
                    {STATUS_FILTERS.map((filter) => (
                      <button
                        key={filter.value || 'all'}
                        type="button"
                        className={`chip ${statusFilter === filter.value ? 'on' : ''}`}
                        style={{ cursor: 'pointer' }}
                        onClick={() => setStatusFilter(filter.value)}
                      >
                        {filter.label}
                      </button>
                    ))}
                  </div>
                </div>

                {storiesError && (
                  <p className="story-alert" role="alert" style={{ marginBottom: 10 }}>
                    {storiesError}
                  </p>
                )}

                {storiesLoading ? (
                  <p className="dim">Loading your stories…</p>
                ) : visibleStories.length === 0 ? (
                  <div className="row" style={{ justifyContent: 'space-between', gap: 12 }}>
                    <span className="dim">
                      {normalizedQuery
                        ? 'No stories match that search.'
                        : 'No stories yet. Write your first AI-assisted story or manual draft.'}
                    </span>
                    <AppLink className="btn o" page="create">
                      Start a story
                    </AppLink>
                  </div>
                ) : (
                  <div className="g3">
                    {visibleStories.map((story) => {
                      const targetUrl =
                        story.status === 'generating'
                          ? `/generating?storyId=${encodeURIComponent(story.id)}${
                              story.generation_metadata?.job_id
                                ? `&jobId=${encodeURIComponent(story.generation_metadata.job_id)}`
                                : ''
                            }`
                          : `/editor?storyId=${encodeURIComponent(story.id)}`;
                      const badgeClass =
                        story.status === 'completed'
                          ? 'story-status-badge is-ok'
                          : story.status === 'failed'
                            ? 'story-status-badge is-warn'
                            : 'story-status-badge is-muted';

                      return (
                        <AppLink
                          key={story.id}
                          className="card story-vault-card"
                          page="editor"
                          to={targetUrl}
                        >
                          <div className="row" style={{ justifyContent: 'space-between', marginBottom: 6 }}>
                            <span className={badgeClass} style={{ textTransform: 'capitalize' }}>
                              {story.status}
                            </span>
                            <button
                              type="button"
                              className="chip"
                              disabled={deletingStoryId === story.id}
                              style={{ cursor: 'pointer' }}
                              onClick={(e) => handleDeleteStory(e, story.id)}
                            >
                              {deletingStoryId === story.id ? '…' : 'Delete'}
                            </button>
                          </div>
                          <b style={{ display: 'block', marginBottom: 4 }}>{story.title}</b>
                          <p className="dim story-vault-excerpt">
                            {story.content?.subtitle ||
                              story.plain_text?.replace(/\s+/g, ' ').trim().slice(0, 96) ||
                              'Open to edit this story.'}
                          </p>
                          <span className="dim" style={{ fontSize: 12, marginTop: 8, display: 'block' }}>
                            {formatStoryDate(story.updated_at || story.created_at)}
                            {story.provider ? ` · ${story.provider}` : ' · Manual'}
                          </span>
                        </AppLink>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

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
              <AppLink className="card" page="editor" to={demoMode ? '/editor?storyId=demo-story-1' : undefined} style={{ padding: 10 }}>
                <div className="ph p1" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Slow &amp; sunny Saturday</b>
                <span className="dim">Day · 8 Nov</span>
              </AppLink>
              <AppLink className="card" page="editor" to={demoMode ? '/editor?storyId=demo-story-2' : undefined} style={{ padding: 10 }}>
                <div className="ph p8" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Weekend away</b>
                <span className="dim">Trip · 3 days</span>
              </AppLink>
              <AppLink className="card" page="editor" to={demoMode ? '/editor?storyId=demo-story-2' : undefined} style={{ padding: 10 }}>
                <div className="ph p7" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>October in 31 days</b>
                <span className="dim">Month · Oct</span>
              </AppLink>
              <AppLink className="card" page="editor" to={demoMode ? '/editor?storyId=demo-story-3' : undefined} style={{ padding: 10 }}>
                <div className="ph p2" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>Coffee with Priya</b>
                <span className="dim">Day · 2 Nov</span>
              </AppLink>
              <AppLink className="card" page="editor" to={demoMode ? '/editor?storyId=demo-story-1' : undefined} style={{ padding: 10 }}>
                <div className="ph p3" style={{ minHeight: 110 }} />
                <b style={{ display: 'block', marginTop: 10 }}>A week of small wins</b>
                <span className="dim">Week · 27 Oct</span>
              </AppLink>
              <AppLink className="card" page="editor" to={demoMode ? '/editor?storyId=demo-story-2' : undefined} style={{ padding: 10 }}>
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
