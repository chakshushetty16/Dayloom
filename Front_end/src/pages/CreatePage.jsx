import { useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { DrivePhotoSection } from '../components/DrivePhotoSection';
import { DriveSetupCard } from '../components/DriveSetupCard';
import { Nav } from '../components/Nav';
import { useDriveConnection } from '../hooks/useDriveConnection';
import {
  CONFIGURED_AI_MODEL,
  CONFIGURED_AI_PROVIDER,
  createDemoStory,
  isDemoMode,
} from '../lib/demoMode';
import {
  attachMemoryMedia,
  buildCollectionDateRange,
  createCollection,
  createMemory,
  listCollections,
  listMemories,
} from '../lib/memoriesApi';
import {
  createStoryDraft,
  generateStory,
  getAiStatus,
  previewStoryContext,
} from '../lib/storiesApi';
import {
  COLLECTION_KINDS,
  NARRATION_STYLES,
  STORY_LENGTHS,
  STORY_TONES,
  STORY_TYPES,
} from '../lib/storyOptions';

function todayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function CreatePage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();
  const drive = useDriveConnection({ enabled: !isAllPages });

  const [kind, setKind] = useState('day');
  const [memoryDate, setMemoryDate] = useState(todayIso);
  const [endDate, setEndDate] = useState(todayIso);
  const [title, setTitle] = useState('');
  const [locationName, setLocationName] = useState('');
  const [notes, setNotes] = useState('');

  // Phase 4 story generation settings
  const [storyType, setStoryType] = useState('personal_memory');
  const [tone, setTone] = useState('natural');
  const [narrationStyle, setNarrationStyle] = useState('first_person');
  const [length, setLength] = useState('medium');
  const [language, setLanguage] = useState('en');
  const [instructions, setInstructions] = useState('');
  const [externalConsent, setExternalConsent] = useState(false);

  // Drive media selection & existing memories/collections
  const [selectedMediaIds, setSelectedMediaIds] = useState([]);
  const [existingMode, setExistingMode] = useState(false);
  const [existingMemories, setExistingMemories] = useState([]);
  const [existingCollections, setExistingCollections] = useState([]);
  const [selectedTarget, setSelectedTarget] = useState(''); // "memory:<id>" or "collection:<id>"

  // AI provider status & context preview
  const [aiStatus, setAiStatus] = useState(null);
  const [aiStatusError, setAiStatusError] = useState('');
  const [contextPreview, setContextPreview] = useState(null);
  const [previewBusy, setPreviewBusy] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitAction, setSubmitAction] = useState('');
  const [error, setError] = useState('');

  const demoMode = isDemoMode();

  useEffect(() => {
    if (isAllPages) return undefined;
    if (demoMode) {
      setAiStatus({
        configured: true,
        healthy: true,
        provider: CONFIGURED_AI_PROVIDER,
        model: CONFIGURED_AI_MODEL,
        execution_mode: 'preview',
        is_external: false,
        consent_required: false,
        preview_mode: true,
        detail: `Target model: ${CONFIGURED_AI_PROVIDER} · ${CONFIGURED_AI_MODEL}. Vercel cannot run your local PC's Ollama (localhost:11434) directly, so this hosted site uses browser preview drafts until a live backend is connected.`,
      });
      return undefined;
    }
    let active = true;
    getAiStatus()
      .then((status) => {
        if (active) setAiStatus(status);
      })
      .catch((err) => {
        if (active) setAiStatusError(err?.message || '');
      });
    Promise.all([
      listMemories({ page: 1, pageSize: 20 }).catch(() => ({ items: [] })),
      listCollections({ page: 1, pageSize: 20 }).catch(() => ({ items: [] })),
    ]).then(([memPage, colPage]) => {
      if (!active) return;
      setExistingMemories(memPage.items || []);
      setExistingCollections(colPage.items || []);
    });
    return () => {
      active = false;
    };
  }, [demoMode, isAllPages]);

  function handleSelectKind(nextKind) {
    setKind(nextKind);
    const meta = COLLECTION_KINDS.find((item) => item.value === nextKind);
    if (meta) setStoryType(meta.storyType);
  }

  function handleToggleMedia(mediaId) {
    setSelectedMediaIds((prev) =>
      prev.includes(mediaId) ? prev.filter((id) => id !== mediaId) : [...prev, mediaId]
    );
  }

  async function ensureTarget() {
    if (existingMode && selectedTarget) {
      const [type, id] = selectedTarget.split(':');
      if (type === 'collection') {
        return { collection_id: id, title: existingCollections.find((c) => c.id === id)?.title || 'My story' };
      }
      return { memory_item_id: id, title: existingMemories.find((m) => m.id === id)?.title || 'My story' };
    }

    const fallbackTitle =
      title.trim() ||
      `${COLLECTION_KINDS.find((item) => item.value === kind)?.label || 'My memory'} · ${memoryDate}`;

    if (kind === 'day') {
      const memory = await createMemory({
        title: fallbackTitle,
        memory_date: memoryDate,
        location_name: locationName.trim() || null,
        notes: notes.trim() || null,
      });
      if (selectedMediaIds.length) {
        await attachMemoryMedia(memory.id, selectedMediaIds);
      }
      return { memory_item_id: memory.id, title: memory.title };
    }

    const range = buildCollectionDateRange(kind, memoryDate, endDate);
    const collection = await createCollection({
      title: fallbackTitle,
      collection_type: kind,
      description: notes.trim() || null,
      start_date: range.start_date,
      end_date: range.end_date,
    });

    if (notes.trim() || locationName.trim() || selectedMediaIds.length) {
      const memory = await createMemory({
        title: fallbackTitle,
        collection_id: collection.id,
        memory_date: memoryDate,
        location_name: locationName.trim() || null,
        notes: notes.trim() || null,
      });
      if (selectedMediaIds.length) {
        await attachMemoryMedia(memory.id, selectedMediaIds);
      }
    }

    return { collection_id: collection.id, title: collection.title };
  }

  async function handlePreviewContext() {
    if (!existingMode || !selectedTarget) {
      setError('Select an existing memory or collection to preview the exact AI context.');
      return;
    }
    setPreviewBusy(true);
    setError('');
    try {
      const [type, id] = selectedTarget.split(':');
      const data = await previewStoryContext(
        type === 'collection' ? { collectionId: id } : { memoryItemId: id }
      );
      setContextPreview(data);
    } catch (err) {
      setError(err?.message || 'Unable to preview AI context.');
    } finally {
      setPreviewBusy(false);
    }
  }

  async function handleGenerate(e) {
    e.preventDefault();
    if (isAllPages) {
      navigate('/generating');
      return;
    }
    if (demoMode) {
      const story = createDemoStory({
        title: title.trim() || `${COLLECTION_KINDS.find((item) => item.value === kind)?.label || 'My memory'} · ${memoryDate}`,
        notes,
        story_type: storyType,
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        location_name: locationName.trim(),
        kind,
        status: 'completed',
        isManualDraft: false,
        selectedMediaCount: selectedMediaIds.length,
      });
      navigate(`/generating?storyId=${encodeURIComponent(story.id)}&jobId=demo`);
      return;
    }
    if (aiStatus?.consent_required && !externalConsent) {
      setError('Please confirm external AI processing consent before generating with this provider.');
      return;
    }

    setSubmitting(true);
    setSubmitAction('generate');
    setError('');
    try {
      const target = await ensureTarget();
      const payload = {
        ...(target.memory_item_id
          ? { memory_item_id: target.memory_item_id }
          : { collection_id: target.collection_id }),
        story_type: storyType,
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        instructions: instructions.trim() || null,
        external_processing_consent: externalConsent,
      };
      const result = await generateStory(payload);
      const storyId = result.story?.id;
      const jobStatus = result.job_status;

      if (jobStatus === 'completed' && storyId) {
        navigate(`/editor?storyId=${encodeURIComponent(storyId)}`);
      } else if (storyId && result.job_id) {
        navigate(
          `/generating?storyId=${encodeURIComponent(storyId)}&jobId=${encodeURIComponent(result.job_id)}`
        );
      } else if (storyId) {
        navigate(`/editor?storyId=${encodeURIComponent(storyId)}`);
      }
    } catch (err) {
      setError(err?.message || 'Could not generate your story.');
    } finally {
      setSubmitting(false);
      setSubmitAction('');
    }
  }

  async function handleCreateBlankDraft() {
    if (isAllPages) {
      navigate('/editor');
      return;
    }
    if (demoMode) {
      const story = createDemoStory({
        title: title.trim() || `${COLLECTION_KINDS.find((item) => item.value === kind)?.label || 'My memory'} · ${memoryDate}`,
        notes,
        story_type: storyType,
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        location_name: locationName.trim(),
        kind,
        status: 'draft',
        isManualDraft: true,
        selectedMediaCount: selectedMediaIds.length,
      });
      navigate(`/editor?storyId=${encodeURIComponent(story.id)}`);
      return;
    }
    setSubmitting(true);
    setSubmitAction('draft');
    setError('');
    try {
      const target = await ensureTarget();
      const draftTitle = title.trim() || target.title || 'Untitled memory';
      const firstBody = notes.trim() || 'Start writing what you remember about this moment…';
      const story = await createStoryDraft({
        memory_item_id: target.memory_item_id || null,
        collection_id: target.collection_id || null,
        title: draftTitle,
        story_type: storyType,
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        content: {
          title: draftTitle,
          subtitle: locationName.trim() || null,
          sections: [
            {
              id: 'sec-1',
              heading: 'The moment',
              content: firstBody,
            },
          ],
        },
      });
      navigate(`/editor?storyId=${encodeURIComponent(story.id)}`);
    } catch (err) {
      setError(err?.message || 'Could not create a manual draft.');
    } finally {
      setSubmitting(false);
      setSubmitAction('');
    }
  }

  const aiBadgeClass = !aiStatus
    ? 'story-status-badge'
    : aiStatus.preview_mode
      ? 'story-status-badge is-muted'
      : aiStatus.configured && aiStatus.healthy
        ? 'story-status-badge is-ok'
        : aiStatus.configured
          ? 'story-status-badge is-warn'
          : 'story-status-badge is-muted';

  return (
    <section className="page app-page" id="j-create">
      {/* BACKEND: POST /api/v1/memories/* · GET /api/v1/stories/ai/status · GET /api/v1/stories/context · POST /api/v1/stories/generate · POST /api/v1/stories/draft */}
      <Nav active="journal" />
      <main className="wrap">
        <form onSubmit={handleGenerate} style={{ maxWidth: 860, margin: 'auto' }}>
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

          {!isAllPages && (aiStatus || aiStatusError) && (
            <div className="card story-ai-banner" style={{ marginBottom: 18 }}>
              <div className="row" style={{ justifyContent: 'space-between', gap: 12 }}>
                <div style={{ minWidth: 0 }}>
                  <span className={aiBadgeClass}>
                    {aiStatus
                      ? aiStatus.preview_mode
                        ? `Preview · ${aiStatus.model}`
                        : aiStatus.configured && aiStatus.healthy
                          ? 'AI ready'
                          : aiStatus.configured
                            ? 'AI configured · unreachable'
                            : 'Manual draft mode'
                      : 'AI status unavailable'}
                  </span>
                  <span className="dim" style={{ marginLeft: 10 }}>
                    {aiStatus
                      ? aiStatus.provider
                        ? `${aiStatus.provider}${aiStatus.model ? ` · ${aiStatus.model}` : ''} · ${aiStatus.execution_mode}`
                        : aiStatus.detail || 'No AI provider configured — manual drafts still work.'
                      : aiStatusError}
                  </span>
                </div>
                {aiStatus?.is_external && (
                  <span className="chip">External provider</span>
                )}
              </div>
              {aiStatus?.detail && (aiStatus.preview_mode || (aiStatus.configured && !aiStatus.healthy)) && (
                <p className="dim" style={{ marginTop: 8 }}>{aiStatus.detail}</p>
              )}
            </div>
          )}

          {!isAllPages && !drive.connected && (
            <div style={{ marginBottom: 18 }}>
              <DriveSetupCard drive={drive} compact />
            </div>
          )}

          {!isAllPages && (existingMemories.length > 0 || existingCollections.length > 0) && (
            <div className="row" style={{ marginBottom: 14, gap: 8 }}>
              <button
                type="button"
                className={`chip ${!existingMode ? 'on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setExistingMode(false)}
              >
                New memory
              </button>
              <button
                type="button"
                className={`chip ${existingMode ? 'on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setExistingMode(true)}
              >
                Use existing memory or collection
              </button>
            </div>
          )}

          {!existingMode ? (
            <>
              <div className="g4">
                {COLLECTION_KINDS.map((item) => {
                  const active = kind === item.value;
                  return (
                    <button
                      type="button"
                      key={item.value}
                      className={`tile ${active ? 'on' : ''}`}
                      onClick={() => handleSelectKind(item.value)}
                      style={{ textAlign: 'left', cursor: 'pointer' }}
                    >
                      <b>{item.label}</b>
                      <br />
                      <span className="dim" style={active ? { color: '#ffe6e1' } : undefined}>
                        {item.subtitle}
                      </span>
                    </button>
                  );
                })}
              </div>
              <div className="g2" style={{ margin: '18px 0 12px' }}>
                <input
                  type="date"
                  value={memoryDate}
                  onChange={(e) => setMemoryDate(e.target.value)}
                  aria-label="Memory date"
                />
                {kind === 'trip' ? (
                  <input
                    type="date"
                    value={endDate}
                    min={memoryDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    aria-label="Trip end date"
                  />
                ) : (
                  <input
                    placeholder="Title (optional)"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                )}
              </div>
              <div className="g2" style={{ marginBottom: 18 }}>
                {kind === 'trip' && (
                  <input
                    placeholder="Trip title (optional)"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                )}
                <input
                  placeholder="Location (optional)"
                  value={locationName}
                  onChange={(e) => setLocationName(e.target.value)}
                />
              </div>
            </>
          ) : (
            <div className="card" style={{ marginBottom: 18 }}>
              <label className="lab" htmlFor="existing-target" style={{ display: 'block', marginBottom: 8 }}>
                Choose a saved memory or collection
              </label>
              <div className="row" style={{ gap: 10 }}>
                <select
                  id="existing-target"
                  value={selectedTarget}
                  onChange={(e) => {
                    setSelectedTarget(e.target.value);
                    setContextPreview(null);
                  }}
                  className="story-select"
                  style={{ flex: 1 }}
                >
                  <option value="">Select…</option>
                  {existingMemories.length > 0 && (
                    <optgroup label="Memories">
                      {existingMemories.map((m) => (
                        <option key={m.id} value={`memory:${m.id}`}>
                          {m.title} ({m.memory_date})
                        </option>
                      ))}
                    </optgroup>
                  )}
                  {existingCollections.length > 0 && (
                    <optgroup label="Collections">
                      {existingCollections.map((c) => (
                        <option key={c.id} value={`collection:${c.id}`}>
                          {c.title} ({c.collection_type})
                        </option>
                      ))}
                    </optgroup>
                  )}
                </select>
                <button
                  type="button"
                  className="btn o"
                  disabled={!selectedTarget || previewBusy}
                  onClick={handlePreviewContext}
                >
                  {previewBusy ? 'Loading…' : 'Preview AI context'}
                </button>
              </div>
              {contextPreview && (
                <pre className="story-context-preview">
                  {JSON.stringify(contextPreview, null, 2)}
                </pre>
              )}
            </div>
          )}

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
              {!existingMode && (
                <DrivePhotoSection
                  drive={drive}
                  heading="Add & select photos for this memory"
                  emptyText="Drag & drop photos here or click Upload photos to save them to your Drive vault."
                  columnsClass="g4"
                  selectedIds={selectedMediaIds}
                  onToggleSelect={handleToggleMedia}
                  onUploaded={(uploaded) =>
                    setSelectedMediaIds((prev) => [
                      ...prev,
                      ...uploaded.map((item) => item.media_id).filter((id) => !prev.includes(id)),
                    ])
                  }
                />
              )}
              {!existingMode && selectedMediaIds.length > 0 && (
                <p className="dim" style={{ marginTop: 8 }}>
                  {selectedMediaIds.length}{' '}
                  {selectedMediaIds.length === 1 ? 'photo' : 'photos'} selected to attach to this memory.
                </p>
              )}
              {!existingMode && (
                <div className="card" style={{ marginTop: 14 }}>
                  <label className="lab" htmlFor="memory-notes" style={{ display: 'block', marginBottom: 6 }}>
                    Your notes (ground truth for the story)
                  </label>
                  <textarea
                    id="memory-notes"
                    rows={3}
                    placeholder="What happened, who was there, and what stood out? Dayloom only writes from details you share."
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                  />
                </div>
              )}
            </>
          )}

          {!isAllPages && (
            <div className="card story-options-card" style={{ marginTop: 14 }}>
              <div className="row" style={{ justifyContent: 'space-between', marginBottom: 10 }}>
                <b>Story style &amp; options</b>
                <span className="dim">Grounded strictly in your notes &amp; metadata</span>
              </div>
              <div className="g4 story-options-grid">
                <label className="story-field">
                  <span className="lab">Story type</span>
                  <select value={storyType} onChange={(e) => setStoryType(e.target.value)} className="story-select">
                    {STORY_TYPES.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </label>
                <label className="story-field">
                  <span className="lab">Tone</span>
                  <select value={tone} onChange={(e) => setTone(e.target.value)} className="story-select">
                    {STORY_TONES.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </label>
                <label className="story-field">
                  <span className="lab">Narration</span>
                  <select
                    value={narrationStyle}
                    onChange={(e) => setNarrationStyle(e.target.value)}
                    className="story-select"
                  >
                    {NARRATION_STYLES.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </label>
                <label className="story-field">
                  <span className="lab">Length</span>
                  <select value={length} onChange={(e) => setLength(e.target.value)} className="story-select">
                    {STORY_LENGTHS.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="g2" style={{ marginTop: 12 }}>
                <label className="story-field">
                  <span className="lab">Extra guidance (optional)</span>
                  <input
                    placeholder="e.g. Keep it concise and focus on the afternoon walk"
                    value={instructions}
                    onChange={(e) => setInstructions(e.target.value)}
                    maxLength={1000}
                  />
                </label>
                <label className="story-field">
                  <span className="lab">Language</span>
                  <input
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    placeholder="en"
                    maxLength={32}
                  />
                </label>
              </div>
              {aiStatus?.consent_required && (
                <label className="story-consent-row">
                  <input
                    type="checkbox"
                    checked={externalConsent}
                    onChange={(e) => setExternalConsent(e.target.checked)}
                  />
                  <span>
                    I consent to sending this memory’s text context (never raw media files or Drive IDs)
                    to <b>{aiStatus.provider}</b> to generate my story.
                  </span>
                </label>
              )}
            </div>
          )}

          {error && (
            <p className="story-alert" role="alert" style={{ marginTop: 14 }}>
              {error}
            </p>
          )}

          <div className="row" style={{ marginTop: 18, gap: 10 }}>
            <button
              type="submit"
              className="btn"
              disabled={submitting || (existingMode && !selectedTarget)}
            >
              {submitting && submitAction === 'generate'
                ? 'Generating your story…'
                : 'Write my first draft'}
            </button>
            <button
              type="button"
              className="btn o"
              disabled={submitting}
              onClick={handleCreateBlankDraft}
            >
              {submitting && submitAction === 'draft' ? 'Creating draft…' : 'Start blank draft'}
            </button>
            {isAllPages ? (
              <AppLink className="pill" page="generating" style={{ marginLeft: 'auto' }}>
                Preview progress screen
              </AppLink>
            ) : (
              <span className="dim" style={{ marginLeft: 'auto' }}>
                {aiStatus?.execution_mode === 'celery'
                  ? 'Runs in background'
                  : 'Private & editable'}
              </span>
            )}
          </div>
        </form>
      </main>
    </section>
  );
}
