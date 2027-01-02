const STUDIO_STATE_KEY = 'dayloom_studio_state_v1';

export const TEMPLATE_FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'story', label: 'Story 9:16' },
  { id: 'post', label: 'Post 4:5' },
  { id: 'day', label: 'Day' },
  { id: 'week', label: 'Week' },
  { id: 'month', label: 'Month' },
  { id: 'trip', label: 'Trip' },
];

export const STUDIO_TEMPLATES = [
  {
    id: 't1',
    className: 't1',
    title: 'Slow & sunny.',
    photo: 'p1',
    categories: ['story', 'day'],
    background: 'linear-gradient(155deg, #ff6b5a, #ffb84d)',
    textColor: '#ffffff',
  },
  {
    id: 't2',
    className: 't2',
    title: 'A week of small wins.',
    photo: 'p3',
    categories: ['post', 'week'],
    background: '#fffdf8',
    textColor: '#1a1b2c',
  },
  {
    id: 't3',
    className: 't3',
    title: 'OCTOBER',
    photo: 'p7',
    categories: ['story', 'month'],
    background: 'linear-gradient(160deg, #1b1d3b, #39377a)',
    textColor: '#ffffff',
  },
  {
    id: 't4',
    className: 't4',
    title: 'Away.',
    photo: 'p8',
    categories: ['story', 'trip'],
    background: 'linear-gradient(155deg, #2ec4b6, #166f77)',
    textColor: '#ffffff',
  },
  {
    id: 't5',
    className: 't5',
    title: 'Saturday, sorted.',
    photo: 'p4',
    categories: ['post', 'day'],
    background: 'linear-gradient(155deg, #8e7cc3, #5a4da8)',
    textColor: '#ffffff',
  },
  {
    id: 't6',
    className: 't6',
    title: 'golden hour',
    photo: 'p2',
    categories: ['post', 'trip'],
    background: 'linear-gradient(155deg, #ffe3d3, #f9b8a0)',
    textColor: '#26181c',
  },
];

export const STUDIO_PHOTOS = [
  { id: 'p1', src: '/img/park.jpg', label: 'Park' },
  { id: 'p2', src: '/img/cafe.jpg', label: 'Café' },
  { id: 'p3', src: '/img/food.jpg', label: 'Table' },
  { id: 'p4', src: '/img/friends.jpg', label: 'Friends' },
  { id: 'p5', src: '/img/beach.jpg', label: 'Beach' },
  { id: 'p6', src: '/img/sunrise.jpg', label: 'Sunrise' },
  { id: 'p7', src: '/img/mountain.jpg', label: 'Mountain' },
  { id: 'p8', src: '/img/trip.jpg', label: 'Trip' },
];

export const STUDIO_COLORS = [
  { id: 'coral', label: 'Sunset', bg: 'linear-gradient(155deg, #ff6b5a, #ffb84d)', swatch: 'var(--coral)', text: '#ffffff' },
  { id: 'amber', label: 'Honey', bg: 'linear-gradient(155deg, #ffb703, #fb8500)', swatch: 'var(--amber)', text: '#1b1610' },
  { id: 'teal', label: 'Sea', bg: 'linear-gradient(155deg, #2ec4b6, #166f77)', swatch: 'var(--teal)', text: '#ffffff' },
  { id: 'lav', label: 'Iris', bg: 'linear-gradient(155deg, #8e7cc3, #5a4da8)', swatch: 'var(--lav)', text: '#ffffff' },
  { id: 'ink', label: 'Midnight', bg: 'linear-gradient(160deg, #1b1d3b, #39377a)', swatch: 'var(--ink)', text: '#ffffff' },
];

export const STUDIO_CAPTIONS = [
  {
    id: 'heartfelt',
    label: 'Heartfelt',
    color: 'var(--coral)',
    text: 'Slow ride, strong coffee, the whole family outside. Days like this are the point.',
  },
  {
    id: 'short',
    label: 'Short & sweet',
    color: 'var(--teal)',
    text: 'Sunny. Slow. Perfect.',
  },
  {
    id: 'minimal',
    label: 'Minimal',
    color: 'var(--iris)',
    text: 'Kept this one for later.',
  },
];

export const STUDIO_FORMATS = [
  { id: 'story', label: 'Story', size: '1080 × 1920', ratio: '9 / 16', width: 1080, height: 1920 },
  { id: 'post', label: 'Post', size: '1080 × 1350', ratio: '4 / 5', width: 1080, height: 1350 },
  { id: 'square', label: 'Square', size: '1080 × 1080', ratio: '1 / 1', width: 1080, height: 1080 },
];

export function loadStudioState() {
  const fallback = {
    templateId: 't1',
    photoId: 'p1',
    title: 'Slow & sunny.',
    colorId: null,
    captionId: 'heartfelt',
    formatId: 'story',
  };
  try {
    const raw = globalThis.sessionStorage?.getItem(STUDIO_STATE_KEY);
    if (!raw) return fallback;
    return { ...fallback, ...JSON.parse(raw) };
  } catch {
    return fallback;
  }
}

export function saveStudioState(next) {
  try {
    globalThis.sessionStorage?.setItem(STUDIO_STATE_KEY, JSON.stringify(next));
  } catch {
    // Ignore storage errors.
  }
}

export function getTemplateById(id) {
  return STUDIO_TEMPLATES.find((tpl) => tpl.id === id) || STUDIO_TEMPLATES[0];
}

export function getPhotoById(id) {
  return STUDIO_PHOTOS.find((photo) => photo.id === id) || STUDIO_PHOTOS[0];
}

export function getColorById(id) {
  return STUDIO_COLORS.find((color) => color.id === id) || null;
}

export function getCaptionById(id) {
  return STUDIO_CAPTIONS.find((cap) => cap.id === id) || STUDIO_CAPTIONS[0];
}
