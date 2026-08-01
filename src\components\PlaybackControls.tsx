import React, { useState, useCallback } from 'react';

export interface VideoWindow {
  id: string;
  activeFlag: boolean;
  videoRef: React.RefObject<HTMLVideoElement>;
}

interface PlaybackControlsProps {
  windows: VideoWindow[];
}

type PlaybackState = 'playing' | 'paused' | 'stopped';

function getActiveVideoElements(windows: VideoWindow[]): HTMLVideoElement[] {
  return windows
    .filter((w) => w.activeFlag && w.videoRef.current !== null)
    .map((w) => w.videoRef.current as HTMLVideoElement);
}

export async function playAll(windows: VideoWindow[]): Promise<void> {
  const elements = getActiveVideoElements(windows);
  await Promise.all(
    elements.map((el) => {
      try {
        return el.play();
      } catch (err) {
        console.error(`Failed to play video:`, err);
        return Promise.resolve();
      }
    })
  );
}

export function pauseAll(windows: VideoWindow[]): void {
  getActiveVideoElements(windows).forEach((el) => {
    try {
      el.pause();
    } catch (err) {
      console.error(`Failed to pause video:`, err);
    }
  });
}

export function stopAll(windows: VideoWindow[]): void {
  getActiveVideoElements(windows).forEach((el) => {
    try {
      el.pause();
      el.currentTime = 0;
    } catch (err) {
      console.error(`Failed to stop video:`, err);
    }
  });
}

const PlaybackControls: React.FC<PlaybackControlsProps> = ({ windows }) => {
  const [playbackState, setPlaybackState] = useState<PlaybackState>('stopped');

  const handlePlay = useCallback(async () => {
    if (playbackState === 'playing') {
      pauseAll(windows);
      setPlaybackState('paused');
    } else {
      await playAll(windows);
      setPlaybackState('playing');
    }
  }, [playbackState, windows]);

  const handlePause = useCallback(() => {
    pauseAll(windows);
    setPlaybackState('paused');
  }, [windows]);

  const handleStop = useCallback(() => {
    stopAll(windows);
    setPlaybackState('stopped');
  }, [windows]);

  const playLabel = playbackState === 'playing' ? '⏸ Pause' : '▶ Play';

  return (
    <div className="playback-controls" role="toolbar" aria-label="Global Playback Controls">
      <button
        className={`ctrl-btn play-btn ${playbackState === 'playing' ? 'active' : ''}`}
        onClick={handlePlay}
        aria-label={playbackState === 'playing' ? 'Pause all videos' : 'Play all videos'}
        aria-pressed={playbackState === 'playing'}
      >
        {playLabel}
      </button>
      <button
        className="ctrl-btn pause-btn"
        onClick={handlePause}
        aria-label="Pause all videos"
        disabled={playbackState !== 'playing'}
      >
        ⏸ Pause
      </button>
      <button
        className="ctrl-btn stop-btn"
        onClick={handleStop}
        aria-label="Stop all videos"
        disabled={playbackState === 'stopped'}
      >
        ⏹ Stop
      </button>
    </div>
  );
};

export default PlaybackControls;
