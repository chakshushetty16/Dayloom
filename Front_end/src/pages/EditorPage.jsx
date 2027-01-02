import { useCallback, useContext, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';
import {
  CONFIGURED_AI_MODEL,
  CONFIGURED_AI_PROVIDER,
  deleteDemoStory,
  getDemoStory,
  improveDemoSection,
  isDemoMode,
  listDemoRevisions,
  regenerateDemoStory,
  restoreDemoRevision,
  updateDemoStory,
} from '../lib/demoMode';
import { listMemoryAnswers, putQuestionAnswer } from '../lib/memoriesApi';
import {
  deleteStory,
  getAiStatus,
  getStory,
  improveStorySection,
  listStoryRevisions,
  regenerateStory,
  restoreStoryRevision,
  updateStory,
} from '../lib/storiesApi';
import {
  NARRATION_STYLES,
  REVISION_LABELS,
  STORY_LENGTHS,
  STORY_TONES,
  formatStoryDateTime,
  labelFor,
} from '../lib/storyOptions';

function normalizeContent(story) {
  const raw = story?.content || {};
  const sections =
    Array.isArray(raw.sections) && raw.sections.length > 0
      ? raw.sections.map((section, idx) => ({
          id: section.id || `sec-${idx + 1}`,
          heading: section.heading || '',
          content: section.content || '',
        }))
      : [{ id: 'sec-1', heading: '', content: story?.plain_text || '' }];

  return {
    title: raw.title || story?.title || 'Untitled story',
    subtitle: raw.subtitle || '',
    sections,
  };
}

function StaticEditorMockup({ showLiveHint }) {
  return (
    <main className="wrap">
      {showLiveHint && (
        <div className="card story-ai-banner" style={{ marginBottom: 14 }}>
          <div className="row" style={{ justifyContent: 'space-between', gap: 12 }}>
            <span className="dim">
              You’re viewing a sample story preview. Create or open a saved story to edit, improve
              sections with AI, regenerate, and browse revision history.
            </span>
            <AppLink className="btn" page="create">
              Create live story
            </AppLink>
          </div>
        </div>
      )}
      <div className="row" style={{ marginBottom: 14 }}>
        <AppLink page="create">
          <b>‹ My day</b>
        </AppLink>
        <span className="dim">Saturday, 8 Nov · sample preview</span>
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
  );
}

export function EditorPage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const storyId = searchParams.get('storyId') || '';

  const [story, setStory] = useState(null);
  const [draft, setDraft] = useState(null);
  const [tone, setTone] = useState('natural');
  const [narrationStyle, setNarrationStyle] = useState('first_person');
  const [length, setLength] = useState('medium');
  const [language, setLanguage] = useState('en');
  const [status, setStatus] = useState('draft');

  const [revisions, setRevisions] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [answerDrafts, setAnswerDrafts] = useState({});
  const [aiStatus, setAiStatus] = useState(null);

  const [loading, setLoading] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [improvingSectionId, setImprovingSectionId] = useState('');
  const [sectionPromptId, setSectionPromptId] = useState('');
  const [sectionInstruction, setSectionInstruction] = useState('');
  const [externalConsent, setExternalConsent] = useState(false);

  const [showRegenerate, setShowRegenerate] = useState(false);
  const [regenInstruction, setRegenInstruction] = useState('');
  const [confirmOverwrite, setConfirmOverwrite] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [restoringId, setRestoringId] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [savingAnswerId, setSavingAnswerId] = useState('');

  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const applyStory = useCallback((loaded) => {
    setStory(loaded);
    setDraft(normalizeContent(loaded));
    setTone(loaded.tone || 'natural');
    setNarrationStyle(loaded.narration_style || 'first_person');
    setLength(loaded.length || 'medium');
    setLanguage(loaded.language || 'en');
    setStatus(loaded.status === 'completed' ? 'completed' : 'draft');
    setDirty(false);
  }, []);

  const demoMode = isDemoMode();
  const loadRevisions = useCallback(async (id) => {
    if (demoMode) {
      setRevisions(listDemoRevisions(id));
      return;
    }
    try {
      const list = await listStoryRevisions(id);
      setRevisions(Array.isArray(list) ? list : []);
    } catch {
      // Revision list failure shouldn't block editing.
    }
  }, [demoMode]);

  useEffect(() => {
    if (isAllPages || !storyId) return undefined;
    if (demoMode) {
      const loadedStory = getDemoStory(storyId);
      if (loadedStory) {
        applyStory(loadedStory);
        setRevisions(listDemoRevisions(storyId));
        setAiStatus({
          configured: true,
          healthy: true,
          provider: `${CONFIGURED_AI_PROVIDER} (preview)`,
          model: CONFIGURED_AI_MODEL,
          consent_required: false,
        });
        setError('');
      } else {
        setStory(null);
        setDraft(null);
        setError('This preview story was not found.');
      }
      setLoading(false);
      return undefined;
    }
    let active = true;
    setLoading(true);
    setError('');
    setNotice('');

    Promise.all([
      getStory(storyId),
      listStoryRevisions(storyId).catch(() => []),
      getAiStatus().catch(() => null),
    ])
      .then(([loadedStory, loadedRevs, loadedAi]) => {
        if (!active) return;
        applyStory(loadedStory);
        setRevisions(Array.isArray(loadedRevs) ? loadedRevs : []);
        setAiStatus(loadedAi);

        if (loadedStory.memory_item_id) {
          listMemoryAnswers(loadedStory.memory_item_id)
            .then((qaList) => {
              if (!active || !Array.isArray(qaList)) return;
              setQuestions(qaList);
              const initial = {};
              qaList.forEach((entry) => {
                initial[entry.question.id] = entry.answer?.answer_text || '';
              });
              setAnswerDrafts(initial);
            })
            .catch(() => {});
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(err?.message || 'Unable to load story.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [applyStory, demoMode, isAllPages, storyId]);

  function updateSection(id, patch) {
    setDraft((prev) => ({
      ...prev,
      sections: prev.sections.map((section) =>
        section.id === id ? { ...section, ...patch } : section
      ),
    }));
    setDirty(true);
  }

  function addSection() {
    const newId = `sec-${Date.now()}`;
    setDraft((prev) => ({
      ...prev,
      sections: [...prev.sections, { id: newId, heading: '', content: '' }],
    }));
    setDirty(true);
  }

  function removeSection(id) {
    setDraft((prev) => {
      if (prev.sections.length <= 1) return prev;
      return {
        ...prev,
        sections: prev.sections.filter((section) => section.id !== id),
      };
    });
    setDirty(true);
  }

  async function handleSave(nextStatus = status) {
    if (!storyId || !draft) return;
    const hasEmptySection = draft.sections.some((section) => !(section.content || '').trim());
    if (hasEmptySection) {
      setError('Each section needs some text before saving (or remove empty sections).');
      return;
    }
    const cleanedSections = draft.sections.map((section, idx) => ({
      id: section.id || `sec-${idx + 1}`,
      heading: section.heading?.trim() || null,
      content: section.content.trim(),
    }));
    const cleanedTitle = (draft.title || '').trim() || 'Untitled story';

    setSaving(true);
    setError('');
    setNotice('');
    if (demoMode) {
      const updated = updateDemoStory(storyId, {
        title: cleanedTitle,
        content: {
          title: cleanedTitle,
          subtitle: draft.subtitle?.trim() || null,
          sections: cleanedSections,
        },
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        status: nextStatus === 'completed' ? 'completed' : 'draft',
      });
      applyStory(updated);
      setRevisions(listDemoRevisions(storyId));
      setNotice('Story saved and added to revision history.');
      setSaving(false);
      return;
    }
    try {
      const updated = await updateStory(storyId, {
        title: cleanedTitle,
        content: {
          title: cleanedTitle,
          subtitle: draft.subtitle?.trim() || null,
          sections: cleanedSections,
        },
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        status: nextStatus === 'completed' ? 'completed' : 'draft',
      });
      applyStory(updated);
      await loadRevisions(storyId);
      setNotice('Story saved and added to revision history.');
    } catch (err) {
      setError(err?.message || 'Could not save story changes.');
    } finally {
      setSaving(false);
    }
  }

  async function handleImproveSection(sectionId) {
    if (!storyId) return;
    if (aiStatus?.consent_required && !externalConsent) {
      setError('Please confirm external AI processing consent in the sidebar before using AI improve.');
      return;
    }

    setImprovingSectionId(sectionId);
    setError('');
    setNotice('');
    if (demoMode) {
      const updated = improveDemoSection(storyId, sectionId, sectionInstruction.trim(), tone);
      applyStory(updated);
      setRevisions(listDemoRevisions(storyId));
      setSectionPromptId('');
      setSectionInstruction('');
      setNotice('Section improved and saved as a new revision.');
      setImprovingSectionId('');
      return;
    }
    try {
      const updated = await improveStorySection(storyId, {
        section_id: sectionId,
        instruction: sectionInstruction.trim() || null,
        tone,
        narration_style: narrationStyle,
        language: language.trim() || 'en',
        external_processing_consent: externalConsent,
      });
      applyStory(updated);
      await loadRevisions(storyId);
      setSectionPromptId('');
      setSectionInstruction('');
      setNotice('Section improved and saved as a new revision.');
    } catch (err) {
      setError(err?.message || 'Could not improve section.');
    } finally {
      setImprovingSectionId('');
    }
  }

  async function handleRegenerate(e) {
    e.preventDefault();
    if (!storyId) return;
    if (!confirmOverwrite) {
      setError('Please check the overwrite confirmation box before regenerating.');
      return;
    }
    if (aiStatus?.consent_required && !externalConsent) {
      setError('Please confirm external AI processing consent before regenerating.');
      return;
    }

    setRegenerating(true);
    setError('');
    setNotice('');
    if (demoMode) {
      const updated = regenerateDemoStory(storyId, {
        tone,
        instructions: regenInstruction.trim() || null,
      });
      applyStory(updated);
      setRevisions(listDemoRevisions(storyId));
      setShowRegenerate(false);
      setConfirmOverwrite(false);
      setRegenInstruction('');
      setNotice('Story regenerated. Your previous version is safely kept in revision history.');
      setRegenerating(false);
      return;
    }
    try {
      const result = await regenerateStory(storyId, {
        tone,
        narration_style: narrationStyle,
        length,
        language: language.trim() || 'en',
        instructions: regenInstruction.trim() || null,
        external_processing_consent: externalConsent,
        confirm_overwrite: true,
      });
      if (result.job_status === 'completed' && result.story) {
        applyStory(result.story);
        await loadRevisions(storyId);
        setShowRegenerate(false);
        setConfirmOverwrite(false);
        setRegenInstruction('');
        setNotice('Story regenerated. Your previous version is safely kept in revision history.');
      } else if (result.job_id) {
        navigate(
          `/generating?storyId=${encodeURIComponent(storyId)}&jobId=${encodeURIComponent(result.job_id)}`
        );
      }
    } catch (err) {
      setError(err?.message || 'Could not regenerate story.');
    } finally {
      setRegenerating(false);
    }
  }

  async function handleRestore(revisionId) {
    if (!storyId) return;
    setRestoringId(revisionId);
    setError('');
    setNotice('');
    if (demoMode) {
      const updated = restoreDemoRevision(storyId, revisionId);
      applyStory(updated);
      setRevisions(listDemoRevisions(storyId));
      setNotice('Revision restored as the current version.');
      setRestoringId('');
      return;
    }
    try {
      const updated = await restoreStoryRevision(storyId, revisionId);
      applyStory(updated);
      await loadRevisions(storyId);
      setNotice('Revision restored as the current version.');
    } catch (err) {
      setError(err?.message || 'Could not restore revision.');
    } finally {
      setRestoringId('');
    }
  }

  async function handleDelete() {
    if (!storyId || !window.confirm('Delete this story and its revision history? Your original Drive media will stay safe.')) {
      return;
    }
    setDeleting(true);
    setError('');
    if (demoMode) {
      deleteDemoStory(storyId);
      navigate('/vault', { replace: true });
      return;
    }
    try {
      await deleteStory(storyId);
      navigate('/vault', { replace: true });
    } catch (err) {
      setError(err?.message || 'Could not delete story.');
      setDeleting(false);
    }
  }

  async function handleSaveAnswer(questionId) {
    const text = (answerDrafts[questionId] || '').trim();
    if (!text) return;
    setSavingAnswerId(questionId);
    setError('');
    try {
      await putQuestionAnswer(questionId, text);
      setNotice('Answer saved.');
    } catch (err) {
      setError(err?.message || 'Could not save answer.');
    } finally {
      setSavingAnswerId('');
    }
  }

  return (
    <section className="page app-page" id="j-editor">
      {/* BACKEND: GET/PATCH/DELETE /api/v1/stories/{id} · GET /revisions · POST /restore · POST /regenerate · POST /improve-section */}
      <Nav active="journal" />
      {isAllPages || !storyId ? (
        <StaticEditorMockup showLiveHint={!isAllPages && !storyId} />
      ) : loading ? (
        <main className="wrap">
          <div className="card" style={{ padding: 36, textAlign: 'center' }}>
            <p className="mut">Loading your story…</p>
          </div>
        </main>
      ) : !story || !draft ? (
        <main className="wrap">
          <div className="card" style={{ padding: 36, textAlign: 'center' }}>
            <h1 style={{ fontSize: 28, marginBottom: 8 }}>Story not found</h1>
            <p className="mut" style={{ marginBottom: 16 }}>
              {error || 'This story may have been deleted or belongs to another account.'}
            </p>
            <AppLink className="btn" page="vault">
              Back to vault
            </AppLink>
          </div>
        </main>
      ) : (
        <main className="wrap">
          <div className="row" style={{ marginBottom: 14, gap: 10 }}>
            <AppLink page="vault">
              <b>‹ Vault</b>
            </AppLink>
            <span className="story-status-badge is-ok" style={{ textTransform: 'capitalize' }}>
              {story.status}
            </span>
            <span className="dim">
              {story.provider ? `${story.provider}${story.model ? ` · ${story.model}` : ''}` : 'Manual draft'}
              {dirty ? ' · Unsaved changes' : story.updated_at ? ` · Updated ${formatStoryDateTime(story.updated_at)}` : ''}
            </span>
            <button
              type="button"
              className="btn o"
              disabled={saving}
              onClick={() => handleSave(status)}
              style={{ marginLeft: 'auto' }}
            >
              {saving ? 'Saving…' : dirty ? 'Save changes' : 'Saved'}
            </button>
            <button
              type="button"
              className="btn o"
              onClick={() => setShowRegenerate((prev) => !prev)}
            >
              Regenerate
            </button>
            <button
              type="button"
              className="btn"
              disabled={saving}
              onClick={() => handleSave('completed')}
            >
              {status === 'completed' ? 'Save & keep completed' : 'Mark completed'}
            </button>
          </div>

          {notice && (
            <p className="story-notice" role="status" style={{ marginBottom: 12 }}>
              {notice}
            </p>
          )}
          {error && (
            <p className="story-alert" role="alert" style={{ marginBottom: 12 }}>
              {error}
            </p>
          )}

          {showRegenerate && (
            <form className="card story-regen-card" onSubmit={handleRegenerate} style={{ marginBottom: 16 }}>
              <div className="row" style={{ justifyContent: 'space-between', marginBottom: 10 }}>
                <b>Regenerate entire story</b>
                <button
                  type="button"
                  className="chip"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setShowRegenerate(false)}
                >
                  Close
                </button>
              </div>
              <p className="dim" style={{ marginBottom: 10 }}>
                Your current draft will be saved automatically in revision history before replacing it.
              </p>
              <input
                placeholder="Optional guidance (e.g. Make the pacing warmer and slightly shorter)"
                value={regenInstruction}
                onChange={(e) => setRegenInstruction(e.target.value)}
                maxLength={1000}
                style={{ marginBottom: 10 }}
              />
              <label className="story-consent-row" style={{ marginBottom: 10 }}>
                <input
                  type="checkbox"
                  checked={confirmOverwrite}
                  onChange={(e) => setConfirmOverwrite(e.target.checked)}
                />
                <span>I confirm replacing the current content with a newly generated revision.</span>
              </label>
              <div className="row" style={{ gap: 10 }}>
                <button type="submit" className="btn" disabled={regenerating || !confirmOverwrite}>
                  {regenerating ? 'Regenerating…' : 'Confirm regenerate'}
                </button>
              </div>
            </form>
          )}

          <div className="g2" style={{ gridTemplateColumns: '2fr 1fr', alignItems: 'start' }}>
            <article className="card" style={{ padding: 28 }}>
              <div className="row" style={{ marginBottom: 12 }}>
                <span className="lab">{story.story_type.replace(/_/g, ' ')}</span>
                <span className="chip" style={{ marginLeft: 'auto' }}>
                  {labelFor(STORY_TONES, tone)} · {labelFor(STORY_LENGTHS, length)}
                </span>
              </div>

              <input
                className="story-title-input"
                value={draft.title}
                onChange={(e) => {
                  setDraft((prev) => ({ ...prev, title: e.target.value }));
                  setDirty(true);
                }}
                aria-label="Story title"
              />
              <input
                className="story-subtitle-input"
                placeholder="Add a subtitle (optional)"
                value={draft.subtitle}
                onChange={(e) => {
                  setDraft((prev) => ({ ...prev, subtitle: e.target.value }));
                  setDirty(true);
                }}
                aria-label="Story subtitle"
              />

              <div className="story-sections-list">
                {draft.sections.map((section, idx) => {
                  const isPromptOpen = sectionPromptId === section.id;
                  const isImproving = improvingSectionId === section.id;
                  return (
                    <div key={section.id} className="story-section-block">
                      <div className="row" style={{ gap: 8, marginBottom: 6 }}>
                        <input
                          className="story-section-heading"
                          placeholder={`Section ${idx + 1} heading (optional)`}
                          value={section.heading}
                          onChange={(e) => updateSection(section.id, { heading: e.target.value })}
                        />
                        <button
                          type="button"
                          className="chip"
                          style={{ cursor: 'pointer', flexShrink: 0 }}
                          onClick={() => {
                            setSectionPromptId(isPromptOpen ? '' : section.id);
                            setSectionInstruction('');
                          }}
                        >
                          {isImproving ? 'Improving…' : 'Improve with AI'}
                        </button>
                        {draft.sections.length > 1 && (
                          <button
                            type="button"
                            className="chip"
                            style={{ cursor: 'pointer', flexShrink: 0 }}
                            onClick={() => removeSection(section.id)}
                            title="Remove section"
                          >
                            Remove
                          </button>
                        )}
                      </div>

                      {isPromptOpen && (
                        <div className="story-improve-bar">
                          <input
                            placeholder="How should AI improve this section? (optional)"
                            value={sectionInstruction}
                            onChange={(e) => setSectionInstruction(e.target.value)}
                            maxLength={1000}
                          />
                          <button
                            type="button"
                            className="btn"
                            disabled={isImproving}
                            onClick={() => handleImproveSection(section.id)}
                          >
                            {isImproving ? 'Working…' : 'Apply'}
                          </button>
                        </div>
                      )}

                      <textarea
                        rows={Math.max(4, Math.ceil((section.content || '').length / 90))}
                        value={section.content}
                        onChange={(e) => updateSection(section.id, { content: e.target.value })}
                        aria-label={`Section ${idx + 1} content`}
                      />
                    </div>
                  );
                })}
              </div>

              <div className="row" style={{ marginTop: 14, gap: 10 }}>
                <button type="button" className="btn o" onClick={addSection}>
                  + Add section
                </button>
                <AppLink className="btn o" page="templates" style={{ marginLeft: 'auto' }}>
                  Make a post from this
                </AppLink>
              </div>
            </article>

            <aside style={{ display: 'grid', gap: 12 }}>
              <div className="card">
                <p className="lab" style={{ marginBottom: 8 }}>
                  Story style
                </p>
                <div style={{ display: 'grid', gap: 10 }}>
                  <label className="story-field">
                    <span className="dim">Tone</span>
                    <select
                      className="story-select"
                      value={tone}
                      onChange={(e) => {
                        setTone(e.target.value);
                        setDirty(true);
                      }}
                    >
                      {STORY_TONES.map((opt) => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </label>
                  <label className="story-field">
                    <span className="dim">Narration</span>
                    <select
                      className="story-select"
                      value={narrationStyle}
                      onChange={(e) => {
                        setNarrationStyle(e.target.value);
                        setDirty(true);
                      }}
                    >
                      {NARRATION_STYLES.map((opt) => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </label>
                  <label className="story-field">
                    <span className="dim">Length</span>
                    <select
                      className="story-select"
                      value={length}
                      onChange={(e) => {
                        setLength(e.target.value);
                        setDirty(true);
                      }}
                    >
                      {STORY_LENGTHS.map((opt) => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </label>
                  {aiStatus?.consent_required && (
                    <label className="story-consent-row">
                      <input
                        type="checkbox"
                        checked={externalConsent}
                        onChange={(e) => setExternalConsent(e.target.checked)}
                      />
                      <span>Allow external AI edits ({aiStatus.provider})</span>
                    </label>
                  )}
                </div>
              </div>

              {questions.length > 0 && (
                <div className="card">
                  <p className="lab" style={{ marginBottom: 8 }}>
                    A few things we can’t know
                  </p>
                  <div style={{ display: 'grid', gap: 10 }}>
                    {questions.map(({ question }) => (
                      <div key={question.id}>
                        <b style={{ display: 'block', fontSize: 13 }}>{question.question_text}</b>
                        <div className="row" style={{ gap: 6, marginTop: 6, flexWrap: 'nowrap' }}>
                          <input
                            value={answerDrafts[question.id] || ''}
                            onChange={(e) =>
                              setAnswerDrafts((prev) => ({ ...prev, [question.id]: e.target.value }))
                            }
                            placeholder="Optional"
                          />
                          <button
                            type="button"
                            className="chip"
                            disabled={savingAnswerId === question.id}
                            style={{ cursor: 'pointer', flexShrink: 0 }}
                            onClick={() => handleSaveAnswer(question.id)}
                          >
                            {savingAnswerId === question.id ? '…' : 'Save'}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="card">
                <div className="row" style={{ justifyContent: 'space-between', marginBottom: 8 }}>
                  <p className="lab">Revision history</p>
                  <span className="dim">{revisions.length}</span>
                </div>
                {revisions.length === 0 ? (
                  <p className="dim">No revisions recorded yet.</p>
                ) : (
                  <div className="story-revision-list">
                    {revisions.map((rev) => (
                      <div key={rev.id} className="story-revision-item">
                        <div style={{ minWidth: 0 }}>
                          <b style={{ fontSize: 13 }}>
                            v{rev.version} · {REVISION_LABELS[rev.change_type] || rev.change_type}
                          </b>
                          <div className="dim" style={{ fontSize: 12 }}>
                            {formatStoryDateTime(rev.created_at)}
                            {rev.provider ? ` · ${rev.provider}` : ''}
                          </div>
                        </div>
                        <button
                          type="button"
                          className="chip"
                          disabled={restoringId === rev.id}
                          style={{ cursor: 'pointer', flexShrink: 0 }}
                          onClick={() => handleRestore(rev.id)}
                        >
                          {restoringId === rev.id ? '…' : 'Restore'}
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <button
                type="button"
                className="btn o"
                disabled={deleting}
                onClick={handleDelete}
                style={{ width: '100%', justifyContent: 'center' }}
              >
                {deleting ? 'Deleting…' : 'Delete story'}
              </button>
            </aside>
          </div>
        </main>
      )}
    </section>
  );
}
