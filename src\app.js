/**
 * Centralized in-memory state manager for MultiPlay.
 * Manages video windows, layout preset, and global playback status.
 */

const LAYOUT_PRESETS = ['1x1', '1x2', '2x2', '2x3', '3x3'];
const PLAYBACK_STATUSES = ['idle', 'playing', 'paused', 'stopped'];

let state = {
  windows: [],
  layoutPreset: '1x1',
  playbackStatus: 'idle',
};

const subscribers = new Set();

function notify() {
  const snapshot = getSnapshot();
  subscribers.forEach((fn) => fn(snapshot));
}

export function getSnapshot() {
  return {
    windows: state.windows.map((w) => ({ ...w })),
    layoutPreset: state.layoutPreset,
    playbackStatus: state.playbackStatus,
  };
}

export function subscribe(fn) {
  if (typeof fn !== 'function') throw new TypeError('Subscriber must be a function');
  subscribers.add(fn);
  return () => subscribers.delete(fn);
}

export function addWindow({ id, source, element }) {
  if (!id || typeof id !== 'string') throw new Error('Window id must be a non-empty string');
  if (!source || typeof source !== 'string') throw new Error('Window source must be a non-empty string');
  if (state.windows.length >= 9) throw new Error('Maximum of 9 video windows allowed');
  if (state.windows.some((w) => w.id === id)) throw new Error(`Window with id "${id}" already exists`);
  state.windows = [...state.windows, { id, source, activeFlag: true, element: element ?? null }];
  notify();
}

export function removeWindow(id) {
  const exists = state.windows.some((w) => w.id === id);
  if (!exists) throw new Error(`Window with id "${id}" not found`);
  state.windows = state.windows.filter((w) => w.id !== id);
  notify();
}

export function toggleActive(id) {
  const win = state.windows.find((w) => w.id === id);
  if (!win) throw new Error(`Window with id "${id}" not found`);
  state.windows = state.windows.map((w) => w.id === id ? { ...w, activeFlag: !w.activeFlag } : w);
  notify();
}

export function getWindow(id) {
  const win = state.windows.find((w) => w.id === id);
  return win ? { ...win } : null;
}

export function getActiveWindows() {
  return state.windows.filter((w) => w.activeFlag).map((w) => ({ ...w }));
}

export function setLayoutPreset(preset) {
  if (!LAYOUT_PRESETS.includes(preset)) {
    throw new Error(`Invalid layout preset "${preset}". Valid: ${LAYOUT_PRESETS.join(', ')}`);
  }
  state.layoutPreset = preset;
  notify();
}

export function setPlaybackStatus(status) {
  if (!PLAYBACK_STATUSES.includes(status)) {
    throw new Error(`Invalid playback status "${status}". Valid: ${PLAYBACK_STATUSES.join(', ')}`);
  }
  state.playbackStatus = status;
  notify();
}

export function computeFitLayout(windowCount) {
  if (windowCount <= 0) return '1x1';
  for (const preset of LAYOUT_PRESETS) {
    const [cols, rows] = preset.split('x').map(Number);
    if (cols * rows >= windowCount) return preset;
  }
  return '3x3';
}

export function resetState() {
  state = { windows: [], layoutPreset: '1x1', playbackStatus: 'idle' };
  notify();
}
