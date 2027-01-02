import { useContext, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';
import {
  CONFIGURED_AI_MODEL,
  CONFIGURED_AI_PROVIDER,
  isDemoMode,
} from '../lib/demoMode';
import { getStoryJob } from '../lib/storiesApi';

export function GeneratingPage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const storyId = searchParams.get('storyId') || '';
  const jobId = searchParams.get('jobId') || '';

  const [job, setJob] = useState(null);
  const [error, setError] = useState('');
  const isDemoJob = isDemoMode() && jobId === 'demo' && Boolean(storyId);

  useEffect(() => {
    if (isAllPages || !isDemoJob) return undefined;
    setJob({
      id: 'demo-preview',
      status: 'queued',
      provider: `${CONFIGURED_AI_PROVIDER} (preview)`,
      model: CONFIGURED_AI_MODEL,
    });
    const t1 = window.setTimeout(() => {
      setJob({
        id: 'demo-preview',
        status: 'running',
        provider: `${CONFIGURED_AI_PROVIDER} (preview)`,
        model: CONFIGURED_AI_MODEL,
      });
    }, 650);
    const t2 = window.setTimeout(() => {
      setJob({
        id: 'demo-preview',
        status: 'completed',
        provider: `${CONFIGURED_AI_PROVIDER} (preview)`,
        model: CONFIGURED_AI_MODEL,
      });
    }, 1500);
    const t3 = window.setTimeout(() => {
      navigate(`/editor?storyId=${encodeURIComponent(storyId)}`, { replace: true });
    }, 1950);
    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
      window.clearTimeout(t3);
    };
  }, [isAllPages, isDemoJob, navigate, storyId]);

  useEffect(() => {
    if (isAllPages || !jobId || isDemoJob) return undefined;
    let active = true;
    let timerId = null;

    async function poll() {
      try {
        const data = await getStoryJob(jobId);
        if (!active) return;
        setJob(data);
        setError('');

        if (data.status === 'completed') {
          const targetStoryId = storyId || data.result?.story_id;
          if (targetStoryId) {
            navigate(`/editor?storyId=${encodeURIComponent(targetStoryId)}`, { replace: true });
          }
          return;
        }
        if (data.status === 'failed') {
          return;
        }
        timerId = window.setTimeout(poll, 2000);
      } catch (err) {
        if (!active) return;
        setError(err?.message || 'Could not check generation progress.');
        timerId = window.setTimeout(poll, 4000);
      }
    }

    poll();

    return () => {
      active = false;
      if (timerId) window.clearTimeout(timerId);
    };
  }, [isAllPages, isDemoJob, jobId, navigate, storyId]);

  const isLive = !isAllPages && Boolean(jobId);
  const status = job?.status || 'queued';
  const isFailed = status === 'failed';
  const isRunning = status === 'running';
  const isDone = status === 'completed';

  return (
    <section className="page app-page" id="generating">
      {/* BACKEND: POST /api/v1/stories/generate → {story, job_id, job_status} · GET /api/v1/stories/jobs/{job_id} */}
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

        <h1 style={{ fontSize: 40 }}>
          {isFailed
            ? 'Generation hit a snag'
            : isDone
              ? 'Your story is ready'
              : 'Writing your first draft…'}
        </h1>
        <p className="mut" style={{ margin: '6px 0 18px' }}>
          {isLive
            ? isFailed
              ? job?.error_message || 'The AI provider could not complete this draft.'
              : job?.provider
                ? `Using ${job.provider}${job.model ? ` · ${job.model}` : ''}. Status: ${status}.`
                : `Job status: ${status}. This page updates automatically.`
            : 'This usually takes about 20 seconds. You can leave this page — we’ll keep working.'}
        </p>

        {error && (
          <p className="story-alert" role="alert" style={{ marginBottom: 14, textAlign: 'left' }}>
            {error}
          </p>
        )}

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
          {!isFailed && (
            <div className="prog">
              <i style={isLive ? { width: isDone ? '100%' : isRunning ? '68%' : '32%' } : undefined} />
            </div>
          )}
          {isLive ? (
            <ul className="chk">
              <li className="done">Memory context collected (no raw files sent)</li>
              <li className={status === 'queued' ? 'now' : 'done'}>
                Job queued{job?.id ? ` · ${job.id.slice(0, 8)}` : ''}
              </li>
              <li className={isRunning ? 'now' : isDone ? 'done' : isFailed ? '' : ''}>
                Generating structured story with truthfulness rules
              </li>
              <li className={isDone ? 'done' : ''}>Validating &amp; saving revision</li>
            </ul>
          ) : (
            <ul className="chk">
              <li className="done">
                Photos uploaded <span className="dim">6 of 6</span>
              </li>
              <li className="done">Reading time and place from your photos</li>
              <li className="now">Grouping photos into moments</li>
              <li>Writing your story</li>
              <li>Placing your photos in the story</li>
            </ul>
          )}
        </div>

        <div className="row" style={{ justifyContent: 'center', marginTop: 20 }}>
          <AppLink
            className="btn"
            page="editor"
            to={storyId ? `/editor?storyId=${encodeURIComponent(storyId)}` : '/editor'}
          >
            {isFailed ? 'Open draft anyway' : 'Preview the draft'}
          </AppLink>
          <AppLink className="btn o" page="create">
            {isFailed ? 'Back to create' : 'Cancel'}
          </AppLink>
        </div>
      </main>
    </section>
  );
}
