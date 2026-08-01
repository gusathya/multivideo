import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import React from 'react';
import PlaybackControls, {
  playAll,
  pauseAll,
  stopAll,
  VideoWindow,
} from '../../src/components/PlaybackControls';

function makeVideoWindow(
  id: string,
  activeFlag: boolean,
  overrides: Partial<HTMLVideoElement> = {}
): VideoWindow {
  const el = Object.assign(document.createElement('video'), {
    play: vi.fn().mockResolvedValue(undefined),
    pause: vi.fn(),
    currentTime: 5,
    ...overrides,
  });
  const ref = { current: el } as React.RefObject<HTMLVideoElement>;
  return { id, activeFlag, videoRef: ref };
}

describe('playAll', () => {
  it('calls play() only on active windows', async () => {
    const active = makeVideoWindow('a', true);
    const inactive = makeVideoWindow('b', false);
    await playAll([active, inactive]);
    expect(active.videoRef.current!.play).toHaveBeenCalledTimes(1);
    expect(inactive.videoRef.current!.play).not.toHaveBeenCalled();
  });

  it('skips windows with null videoRef', async () => {
    const nullRef: VideoWindow = { id: 'c', activeFlag: true, videoRef: { current: null } };
    await expect(playAll([nullRef])).resolves.toBeUndefined();
  });
});

describe('pauseAll', () => {
  it('calls pause() only on active windows', () => {
    const active = makeVideoWindow('a', true);
    const inactive = makeVideoWindow('b', false);
    pauseAll([active, inactive]);
    expect(active.videoRef.current!.pause).toHaveBeenCalledTimes(1);
    expect(inactive.videoRef.current!.pause).not.toHaveBeenCalled();
  });
});

describe('stopAll', () => {
  it('pauses and resets currentTime to 0 on active windows', () => {
    const active = makeVideoWindow('a', true);
    stopAll([active]);
    expect(active.videoRef.current!.pause).toHaveBeenCalledTimes(1);
    expect(active.videoRef.current!.currentTime).toBe(0);
  });

  it('does not affect inactive windows', () => {
    const inactive = makeVideoWindow('b', false);
    stopAll([inactive]);
    expect(inactive.videoRef.current!.pause).not.toHaveBeenCalled();
    expect(inactive.videoRef.current!.currentTime).toBe(5);
  });
});

describe('PlaybackControls component', () => {
  let windows: VideoWindow[];

  beforeEach(() => {
    windows = [makeVideoWindow('w1', true), makeVideoWindow('w2', true)];
  });

  it('renders Play button with correct initial label', () => {
    render(<PlaybackControls windows={windows} />);
    expect(screen.getByRole('button', { name: /play all videos/i })).toBeTruthy();
  });

  it('toggles Play button label to Pause after clicking Play', async () => {
    render(<PlaybackControls windows={windows} />);
    const playBtn = screen.getByLabelText('Play all videos');
    fireEvent.click(playBtn);
    await waitFor(() => {
      expect(screen.getByLabelText('Pause all videos')).toBeTruthy();
    });
  });

  it('Stop button resets state and is disabled when already stopped', () => {
    render(<PlaybackControls windows={windows} />);
    const stopBtn = screen.getByLabelText('Stop all videos');
    expect(stopBtn).toBeDisabled();
  });

  it('calls pause and resets currentTime when Stop is clicked after Play', async () => {
    render(<PlaybackControls windows={windows} />);
    fireEvent.click(screen.getByLabelText('Play all videos'));
    await waitFor(() => screen.getByLabelText('Pause all videos'));
    const stopBtn = screen.getByLabelText('Stop all videos');
    fireEvent.click(stopBtn);
    windows.forEach((w) => {
      expect(w.videoRef.current!.pause).toHaveBeenCalled();
      expect(w.videoRef.current!.currentTime).toBe(0);
    });
  });
});
