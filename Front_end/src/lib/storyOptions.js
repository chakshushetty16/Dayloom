export const STORY_TYPES = [
  { value: 'personal_memory', label: 'Personal memory' },
  { value: 'short_memory', label: 'Short memory' },
  { value: 'detailed_journal', label: 'Detailed journal' },
  { value: 'trip_story', label: 'Trip story' },
  { value: 'recap', label: 'Recap' },
];

export const STORY_TONES = [
  { value: 'natural', label: 'Natural' },
  { value: 'warm', label: 'Warm' },
  { value: 'nostalgic', label: 'Nostalgic' },
  { value: 'conversational', label: 'Conversational' },
  { value: 'reflective', label: 'Reflective' },
  { value: 'simple', label: 'Simple' },
  { value: 'descriptive', label: 'Descriptive' },
];

export const NARRATION_STYLES = [
  { value: 'first_person', label: 'First person (I / we)' },
  { value: 'third_person', label: 'Third person' },
];

export const STORY_LENGTHS = [
  { value: 'short', label: 'Short' },
  { value: 'medium', label: 'Medium' },
  { value: 'long', label: 'Long' },
];

export const COLLECTION_KINDS = [
  { value: 'day', label: 'My day', subtitle: 'Today, as a story', storyType: 'personal_memory' },
  { value: 'week', label: 'My week', subtitle: 'A week in rhythm', storyType: 'recap' },
  { value: 'month', label: 'My month', subtitle: 'In chapters', storyType: 'detailed_journal' },
  { value: 'trip', label: 'My trip', subtitle: 'A journey, relived', storyType: 'trip_story' },
];

export const REVISION_LABELS = {
  generated: 'AI generated',
  manual_edit: 'Manual edit',
  regenerated: 'Regenerated',
  section_improved: 'Section improved',
  restored: 'Restored',
};

export function labelFor(list, value) {
  return list.find((item) => item.value === value)?.label || value;
}

export function formatStoryDate(isoString) {
  if (!isoString) return '';
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return '';
  return dt.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatStoryDateTime(isoString) {
  if (!isoString) return '';
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return '';
  return dt.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}
