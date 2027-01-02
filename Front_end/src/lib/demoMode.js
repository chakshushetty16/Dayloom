const DEMO_STORIES_KEY = 'dayloom_demo_stories_v1';
const DEMO_REVISIONS_KEY = 'dayloom_demo_revisions_v1';
const DEMO_MEDIA_KEY = 'dayloom_demo_media_v1';
const DEMO_DRIVE_KEY = 'dayloom_demo_drive_connected_v1';
const DEMO_SESSION_KEY = 'dayloom_demo_signed_out_v1';

export function isDemoMode() {
  return (
    typeof import.meta !== 'undefined' &&
    Boolean(import.meta.env) &&
    import.meta.env.VITE_DEMO_MODE === 'true'
  );
}

export const CONFIGURED_AI_PROVIDER = 'ollama';
export const CONFIGURED_AI_MODEL = 'qwen2.5:3b';

export const DEMO_USER = {
  id: 'demo-user',
  full_name: 'Chakshu',
  email: 'demo@dayloom.app',
  avatar_url: null,
};

const INITIAL_MEDIA = [
  {
    media_id: 'demo-media-1',
    filename: 'golden-hour-park.jpg',
    file_size: 482100,
    processing_status: 'ready',
    preview_url: '/img/park.jpg',
  },
  {
    media_id: 'demo-media-2',
    filename: 'corner-cafe.jpg',
    file_size: 391400,
    processing_status: 'ready',
    preview_url: '/img/cafe.jpg',
  },
  {
    media_id: 'demo-media-3',
    filename: 'friends-table.jpg',
    file_size: 514800,
    processing_status: 'ready',
    preview_url: '/img/friends.jpg',
  },
  {
    media_id: 'demo-media-4',
    filename: 'coastal-morning.jpg',
    file_size: 622300,
    processing_status: 'ready',
    preview_url: '/img/beach.jpg',
  },
  {
    media_id: 'demo-media-5',
    filename: 'ridge-line.jpg',
    file_size: 708900,
    processing_status: 'ready',
    preview_url: '/img/mountain.jpg',
  },
  {
    media_id: 'demo-media-6',
    filename: 'first-light.jpg',
    file_size: 448200,
    processing_status: 'ready',
    preview_url: '/img/sunrise.jpg',
  },
];

const INITIAL_STORIES = [
  {
    id: 'demo-story-1',
    title: 'The softest Saturday',
    story_type: 'personal_memory',
    tone: 'warm',
    narration_style: 'first_person',
    length: 'medium',
    language: 'en',
    status: 'completed',
    provider: 'Dayloom Preview',
    model: 'demo-local',
    memory_item_id: null,
    created_at: '2026-11-08T18:15:00.000Z',
    updated_at: '2026-11-08T19:05:00.000Z',
    tags: ['family', 'cafe'],
    photo: 'p1',
    scene: 'sun',
    content: {
      title: 'The softest Saturday',
      subtitle: 'Sun on the long way home.',
      sections: [
        {
          id: 'sec-1',
          heading: 'Slow morning',
          content:
            'You started the morning with an easy ride along the lake and stopped for coffee at the corner café before the rush hit. The light across the table made it feel like a holiday even though you never left town.',
        },
        {
          id: 'sec-2',
          heading: 'Golden hour at the park',
          content:
            'By late afternoon everyone ended up at the park with no real schedule. You stayed outside until the sky turned warm gold and agreed to take the long way home.',
        },
      ],
    },
    plain_text:
      'You started the morning with an easy ride along the lake and stopped for coffee at the corner café. By late afternoon everyone ended up at the park until the sky turned warm gold.',
  },
  {
    id: 'demo-story-2',
    title: 'Somewhere by the sea',
    story_type: 'trip_story',
    tone: 'nostalgic',
    narration_style: 'first_person',
    length: 'medium',
    language: 'en',
    status: 'completed',
    provider: 'Dayloom Preview',
    model: 'demo-local',
    memory_item_id: null,
    created_at: '2026-10-21T10:30:00.000Z',
    updated_at: '2026-10-22T20:10:00.000Z',
    tags: ['travel'],
    photo: 'p5',
    scene: 'sea',
    content: {
      title: 'Somewhere by the sea',
      subtitle: 'Salt air, zero plans.',
      sections: [
        {
          id: 'sec-1',
          heading: 'Windows down',
          content:
            'Three days away started with bags packed light and nowhere urgent to be. The first view of the coastline reset the pace of the entire weekend.',
        },
        {
          id: 'sec-2',
          heading: 'Early tide',
          content:
            'Morning walks along the water stayed quiet before the town woke up. It was the kind of trip that makes Monday feel softer.',
        },
      ],
    },
    plain_text:
      'Three days away started with bags packed light and nowhere urgent to be. Salt air, early walks by the water, and zero plans.',
  },
  {
    id: 'demo-story-3',
    title: 'Coffee with Priya',
    story_type: 'short_memory',
    tone: 'conversational',
    narration_style: 'first_person',
    length: 'short',
    language: 'en',
    status: 'draft',
    provider: null,
    model: null,
    memory_item_id: null,
    created_at: '2026-11-02T15:20:00.000Z',
    updated_at: '2026-11-02T15:40:00.000Z',
    tags: ['cafe'],
    photo: 'p2',
    scene: 'coffee',
    content: {
      title: 'Coffee with Priya',
      subtitle: 'One more for the road.',
      sections: [
        {
          id: 'sec-1',
          heading: 'Same table, again',
          content:
            'What was supposed to be a quick catch-up turned into two hours at the window seat, trading updates and laughing at old stories.',
        },
      ],
    },
    plain_text:
      'What was supposed to be a quick catch-up turned into two hours at the window seat, trading updates and laughing at old stories.',
  },
];

const INITIAL_REVISIONS = {
  'demo-story-1': [
    {
      id: 'demo-rev-1-2',
      version: 2,
      change_type: 'manual_edit',
      provider: null,
      created_at: '2026-11-08T19:05:00.000Z',
      title: INITIAL_STORIES[0].title,
      content: INITIAL_STORIES[0].content,
    },
    {
      id: 'demo-rev-1-1',
      version: 1,
      change_type: 'generated',
      provider: 'Dayloom Preview',
      created_at: '2026-11-08T18:15:00.000Z',
      title: INITIAL_STORIES[0].title,
      content: INITIAL_STORIES[0].content,
    },
  ],
  'demo-story-2': [
    {
      id: 'demo-rev-2-1',
      version: 1,
      change_type: 'generated',
      provider: 'Dayloom Preview',
      created_at: '2026-10-21T10:30:00.000Z',
      title: INITIAL_STORIES[1].title,
      content: INITIAL_STORIES[1].content,
    },
  ],
  'demo-story-3': [
    {
      id: 'demo-rev-3-1',
      version: 1,
      change_type: 'manual_edit',
      provider: null,
      created_at: '2026-11-02T15:40:00.000Z',
      title: INITIAL_STORIES[2].title,
      content: INITIAL_STORIES[2].content,
    },
  ],
};

function readJson(storage, key, fallback) {
  try {
    const raw = storage?.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function writeJson(storage, key, value) {
  try {
    storage?.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore storage quota errors in restricted browsers.
  }
}

export function isDemoSignedOut() {
  try {
    return globalThis.sessionStorage?.getItem(DEMO_SESSION_KEY) === '1';
  } catch {
    return false;
  }
}

export function setDemoSignedIn() {
  try {
    globalThis.sessionStorage?.removeItem(DEMO_SESSION_KEY);
  } catch {
    // Ignore storage errors.
  }
}

export function setDemoSignedOut() {
  try {
    globalThis.sessionStorage?.setItem(DEMO_SESSION_KEY, '1');
  } catch {
    // Ignore storage errors.
  }
}

export function isDemoDriveConnected() {
  try {
    const raw = globalThis.localStorage?.getItem(DEMO_DRIVE_KEY);
    return raw === null ? true : raw === '1';
  } catch {
    return true;
  }
}

export function setDemoDriveConnected(connected) {
  try {
    globalThis.localStorage?.setItem(DEMO_DRIVE_KEY, connected ? '1' : '0');
  } catch {
    // Ignore storage errors.
  }
}

export function listDemoMedia() {
  const stored = readJson(globalThis.localStorage, DEMO_MEDIA_KEY, null);
  const items = Array.isArray(stored) && stored.length > 0 ? stored : INITIAL_MEDIA;
  return { items, total: items.length };
}

export function addDemoMediaFiles(files) {
  const { items } = listDemoMedia();
  const created = files.map((file, idx) => ({
    media_id: `demo-media-${Date.now()}-${idx}`,
    filename: file.name || `photo-${idx + 1}.jpg`,
    file_size: file.size || 256000,
    processing_status: 'ready',
    preview_url: URL.createObjectURL(file),
  }));
  // Persist metadata only for non-blob URLs so refresh won't keep revoked blob URLs.
  const persistable = [...items.filter((item) => !String(item.preview_url).startsWith('blob:'))];
  writeJson(globalThis.localStorage, DEMO_MEDIA_KEY, persistable);
  return created;
}

export function deleteDemoMediaItem(mediaId) {
  const { items } = listDemoMedia();
  const next = items.filter((item) => item.media_id !== mediaId);
  const persistable = next.filter((item) => !String(item.preview_url).startsWith('blob:'));
  writeJson(globalThis.localStorage, DEMO_MEDIA_KEY, persistable);
  return next;
}

function getAllStories() {
  const stored = readJson(globalThis.localStorage, DEMO_STORIES_KEY, null);
  if (Array.isArray(stored) && stored.length > 0) return stored;
  return INITIAL_STORIES;
}

function saveAllStories(stories) {
  writeJson(globalThis.localStorage, DEMO_STORIES_KEY, stories);
}

function getAllRevisions() {
  const stored = readJson(globalThis.localStorage, DEMO_REVISIONS_KEY, null);
  if (stored && typeof stored === 'object') return stored;
  return INITIAL_REVISIONS;
}

function saveAllRevisions(revs) {
  writeJson(globalThis.localStorage, DEMO_REVISIONS_KEY, revs);
}

function toPlainText(content) {
  return (content?.sections || [])
    .map((section) => [section.heading, section.content].filter(Boolean).join('\n'))
    .join('\n\n')
    .trim();
}

export function listDemoStories({ status = '' } = {}) {
  const all = getAllStories();
  const filtered = status ? all.filter((story) => story.status === status) : all;
  return { items: filtered, total: filtered.length };
}

export function getDemoStory(storyId) {
  return getAllStories().find((story) => story.id === storyId) || null;
}

export function createDemoStory({
  title,
  subtitle = '',
  notes = '',
  story_type = 'personal_memory',
  tone = 'natural',
  narration_style = 'first_person',
  length = 'medium',
  language = 'en',
  location_name = '',
  kind = 'day',
  status = 'completed',
  isManualDraft = false,
  selectedMediaCount = 0,
}) {
  const now = new Date().toISOString();
  const id = `demo-story-${Date.now()}`;
  const cleanTitle = title?.trim() || `My ${kind} memory`;
  const cleanNotes = notes?.trim() || '';
  const photoMap = { day: 'p1', week: 'p3', month: 'p7', trip: 'p8' };
  const sceneMap = { day: 'sun', week: 'coffee', month: 'sea', trip: 'sea' };

  const sections = isManualDraft
    ? [
        {
          id: 'sec-1',
          heading: 'The moment',
          content: cleanNotes || 'Start writing what you remember about this moment…',
        },
      ]
    : [
        {
          id: 'sec-1',
          heading: 'How it began',
          content:
            cleanNotes ||
            `A quiet ${kind} worth holding onto${location_name ? ` around ${location_name}` : ''}. ${
              selectedMediaCount > 0
                ? `${selectedMediaCount} ${selectedMediaCount === 1 ? 'photo was' : 'photos were'} gathered to frame this memory.`
                : 'Add a few photos or personal notes anytime to make it even more specific.'
            }`,
        },
        {
          id: 'sec-2',
          heading: 'What stayed with you',
          content: location_name
            ? `Even the small details around ${location_name} felt easy to remember. Edit this section in your own voice — nothing here is locked.`
            : 'Every paragraph here is a starting point. Edit the phrasing, add another section, or restore an earlier revision whenever you like.',
        },
      ];

  const content = {
    title: cleanTitle,
    subtitle: subtitle || location_name || (isManualDraft ? '' : `Drafted in a ${tone} voice`),
    sections,
  };

  const story = {
    id,
    title: cleanTitle,
    story_type,
    tone,
    narration_style,
    length,
    language,
    status: isManualDraft ? 'draft' : status,
    provider: isManualDraft ? null : 'ollama (preview)',
    model: isManualDraft ? null : CONFIGURED_AI_MODEL,
    memory_item_id: null,
    created_at: now,
    updated_at: now,
    tags: [kind === 'trip' ? 'travel' : 'family'],
    photo: photoMap[kind] || 'p1',
    scene: sceneMap[kind] || 'sun',
    content,
    plain_text: toPlainText(content),
  };

  const stories = [story, ...getAllStories()];
  saveAllStories(stories);

  const revs = getAllRevisions();
  revs[id] = [
    {
      id: `demo-rev-${Date.now()}`,
      version: 1,
      change_type: isManualDraft ? 'manual_edit' : 'generated',
      provider: story.provider,
      created_at: now,
      title: story.title,
      content: story.content,
    },
  ];
  saveAllRevisions(revs);
  return story;
}

export function updateDemoStory(storyId, patch, changeType = 'manual_edit', provider = null) {
  const stories = getAllStories();
  const idx = stories.findIndex((story) => story.id === storyId);
  if (idx === -1) throw new Error('Story not found.');

  const now = new Date().toISOString();
  const nextContent = patch.content || stories[idx].content;
  const updated = {
    ...stories[idx],
    ...patch,
    title: patch.title || nextContent?.title || stories[idx].title,
    content: nextContent,
    plain_text: toPlainText(nextContent),
    updated_at: now,
  };

  stories[idx] = updated;
  saveAllStories(stories);

  const revs = getAllRevisions();
  const list = Array.isArray(revs[storyId]) ? revs[storyId] : [];
  const nextVersion = list.reduce((max, rev) => Math.max(max, rev.version || 0), 0) + 1;
  revs[storyId] = [
    {
      id: `demo-rev-${Date.now()}`,
      version: nextVersion,
      change_type: changeType,
      provider,
      created_at: now,
      title: updated.title,
      content: updated.content,
    },
    ...list,
  ];
  saveAllRevisions(revs);
  return updated;
}

export function deleteDemoStory(storyId) {
  const next = getAllStories().filter((story) => story.id !== storyId);
  saveAllStories(next);
  const revs = getAllRevisions();
  delete revs[storyId];
  saveAllRevisions(revs);
}

export function listDemoRevisions(storyId) {
  const revs = getAllRevisions();
  return Array.isArray(revs[storyId]) ? revs[storyId] : [];
}

export function restoreDemoRevision(storyId, revisionId) {
  const list = listDemoRevisions(storyId);
  const target = list.find((rev) => rev.id === revisionId);
  if (!target) throw new Error('Revision not found.');
  return updateDemoStory(
    storyId,
    { title: target.title, content: target.content },
    'restored',
    target.provider || null
  );
}

export function improveDemoSection(storyId, sectionId, instruction, tone) {
  const story = getDemoStory(storyId);
  if (!story) throw new Error('Story not found.');
  const suffix = instruction
    ? ` (Refined with note: ${instruction.replace(/\.$/, '')}.)`
    : ` (Polished in a ${tone || story.tone} voice.)`;
  const nextSections = (story.content?.sections || []).map((section) =>
    section.id === sectionId
      ? {
          ...section,
          content: `${section.content.trim()}${suffix}`,
        }
      : section
  );
  return updateDemoStory(
    storyId,
    {
      content: { ...story.content, sections: nextSections },
    },
    'section_improved',
    'Dayloom Preview'
  );
}

export function regenerateDemoStory(storyId, { tone, instructions }) {
  const story = getDemoStory(storyId);
  if (!story) throw new Error('Story not found.');
  const nextContent = {
    ...story.content,
    subtitle: instructions
      ? `Regenerated · ${instructions.slice(0, 60)}`
      : `Regenerated in a ${tone || story.tone} voice`,
    sections: (story.content?.sections || []).map((section, idx) => ({
      ...section,
      content:
        idx === 0
          ? `${section.content.trim()} Looking back, it felt even clearer in a ${tone || story.tone} tone.`
          : section.content,
    })),
  };
  return updateDemoStory(
    storyId,
    {
      tone: tone || story.tone,
      content: nextContent,
      provider: 'Dayloom Preview',
      status: 'completed',
    },
    'regenerated',
    'Dayloom Preview'
  );
}

export function exportDemoDataJson() {
  return JSON.stringify(
    {
      exported_at: new Date().toISOString(),
      mode: 'demo-preview',
      user: DEMO_USER,
      stories: getAllStories(),
      revisions: getAllRevisions(),
    },
    null,
    2
  );
}
