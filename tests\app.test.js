import { describe, it, expect, beforeEach, vi } from 'vitest';
import {
  addWindow, removeWindow, toggleActive, getWindow,
  getActiveWindows, setLayoutPreset, setPlaybackStatus,
  computeFitLayout, subscribe, getSnapshot, resetState,
} from '../src/app.js';

beforeEach(() => resetState());

describe('addWindow', () => {
  it('adds a window and notifies subscribers', () => {
    const cb = vi.fn();
    const unsub = subscribe(cb);
    addWindow({ id: 'w1', source: 'video.mp4', element: null });
    expect(getSnapshot().windows).toHaveLength(1);
    expect(cb).toHaveBeenCalledOnce();
    unsub();
  });

  it('throws when adding duplicate window id', () => {
    addWindow({ id: 'w1', source: 'a.mp4' });
    expect(() => addWindow({ id: 'w1', source: 'b.mp4' })).toThrow('already exists');
  });

  it('throws when exceeding 9 windows', () => {
    for (let i = 1; i <= 9; i++) addWindow({ id: `w${i}`, source: `v${i}.mp4` });
    expect(() => addWindow({ id: 'w10', source: 'v10.mp4' })).toThrow('Maximum of 9');
  });

  it('throws on missing or invalid id', () => {
    expect(() => addWindow({ id: '', source: 'a.mp4' })).toThrow('id must be a non-empty string');
  });
});

describe('removeWindow', () => {
  it('removes an existing window', () => {
    addWindow({ id: 'w1', source: 'a.mp4' });
    removeWindow('w1');
    expect(getSnapshot().windows).toHaveLength(0);
  });

  it('throws when removing non-existent window', () => {
    expect(() => removeWindow('ghost')).toThrow('not found');
  });
});

describe('toggleActive', () => {
  it('toggles activeFlag from true to false', () => {
    addWindow({ id: 'w1', source: 'a.mp4' });
    toggleActive('w1');
    expect(getWindow('w1').activeFlag).toBe(false);
  });

  it('toggles activeFlag back to true', () => {
    addWindow({ id: 'w1', source: 'a.mp4' });
    toggleActive('w1');
    toggleActive('w1');
    expect(getWindow('w1').activeFlag).toBe(true);
  });

  it('throws on unknown id', () => {
    expect(() => toggleActive('nope')).toThrow('not found');
  });
});

describe('getActiveWindows', () => {
  it('returns only active windows', () => {
    addWindow({ id: 'w1', source: 'a.mp4' });
    addWindow({ id: 'w2', source: 'b.mp4' });
    toggleActive('w2');
    expect(getActiveWindows()).toHaveLength(1);
    expect(getActiveWindows()[0].id).toBe('w1');
  });
});

describe('setLayoutPreset', () => {
  it('sets a valid layout preset', () => {
    setLayoutPreset('2x2');
    expect(getSnapshot().layoutPreset).toBe('2x2');
  });

  it('throws on invalid preset', () => {
    expect(() => setLayoutPreset('4x4')).toThrow('Invalid layout preset');
  });
});

describe('setPlaybackStatus', () => {
  it('sets a valid playback status', () => {
    setPlaybackStatus('playing');
    expect(getSnapshot().playbackStatus).toBe('playing');
  });

  it('throws on invalid status', () => {
    expect(() => setPlaybackStatus('rewinding')).toThrow('Invalid playback status');
  });
});

describe('computeFitLayout', () => {
  it('returns 1x1 for 1 window', () => expect(computeFitLayout(1)).toBe('1x1'));
  it('returns 2x2 for 4 windows', () => expect(computeFitLayout(4)).toBe('2x2'));
  it('returns 2x3 for 5 windows', () => expect(computeFitLayout(5)).toBe('2x3'));
  it('returns 3x3 for 9 windows', () => expect(computeFitLayout(9)).toBe('3x3'));
  it('returns 1x1 for 0 windows', () => expect(computeFitLayout(0)).toBe('1x1'));
});

describe('subscribe', () => {
  it('unsubscribe stops notifications', () => {
    const cb = vi.fn();
    const unsub = subscribe(cb);
    unsub();
    addWindow({ id: 'w1', source: 'a.mp4' });
    expect(cb).not.toHaveBeenCalled();
  });

  it('throws if subscriber is not a function', () => {
    expect(() => subscribe('not-a-fn')).toThrow('Subscriber must be a function');
  });
});
