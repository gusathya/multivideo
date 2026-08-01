import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderVideoWindow, getVideoElement, VideoWindowObject } from '../../src/components/videoWindow';

beforeEach(() => {
  (globalThis as any).URL.createObjectURL = vi.fn(() => 'blob:mock-url-123');
  (globalThis as any).URL.revokeObjectURL = vi.fn();
});

describe('renderVideoWindow', () => {
  it('renders a container with a video element set to preload=metadata', () => {
    const windowObj: VideoWindowObject = { id: 'w1', url: 'http://example.com/video.mp4', active: true };
    const container = renderVideoWindow(windowObj, vi.fn(), vi.fn());
    const video = getVideoElement(container);
    expect(video).not.toBeNull();
    expect(video!.preload).toBe('metadata');
    expect(video!.src).toContain('http://example.com/video.mp4');
  });

  it('uses createObjectURL when a File is provided', () => {
    const file = new File(['dummy'], 'test.mp4', { type: 'video/mp4' });
    const windowObj: VideoWindowObject = { id: 'w2', file, active: false };
    const container = renderVideoWindow(windowObj, vi.fn(), vi.fn());
    const video = getVideoElement(container);
    expect(URL.createObjectURL).toHaveBeenCalledWith(file);
    expect(video!.src).toBe('blob:mock-url-123');
  });

  it('renders a close button that calls onClose with the window id', () => {
    const onClose = vi.fn();
    const windowObj: VideoWindowObject = { id: 'w3', url: 'http://example.com/v.mp4', active: true };
    const container = renderVideoWindow(windowObj, onClose, vi.fn());
    const closeBtn = container.querySelector('.video-window__close') as HTMLButtonElement;
    expect(closeBtn).not.toBeNull();
    closeBtn.click();
    expect(onClose).toHaveBeenCalledWith('w3');
  });

  it('renders overlay with active class when windowObj.active is true', () => {
    const windowObj: VideoWindowObject = { id: 'w4', url: 'http://example.com/v.mp4', active: true };
    const container = renderVideoWindow(windowObj, vi.fn(), vi.fn());
    const overlay = container.querySelector('.video-window__overlay');
    expect(overlay!.classList.contains('video-window__overlay--active')).toBe(true);
    expect(overlay!.classList.contains('video-window__overlay--inactive')).toBe(false);
  });

  it('toggles active state and calls onToggleActive when overlay is clicked', () => {
    const onToggleActive = vi.fn();
    const windowObj: VideoWindowObject = { id: 'w5', url: 'http://example.com/v.mp4', active: true };
    const container = renderVideoWindow(windowObj, vi.fn(), onToggleActive);
    const overlay = container.querySelector('.video-window__overlay') as HTMLElement;
    overlay.click();
    expect(onToggleActive).toHaveBeenCalledWith('w5');
    expect(overlay.classList.contains('video-window__overlay--inactive')).toBe(true);
    expect(windowObj.active).toBe(false);
  });

  it('shows an error element when no source is provided', () => {
    const windowObj: VideoWindowObject = { id: 'w6', active: true };
    const container = renderVideoWindow(windowObj, vi.fn(), vi.fn());
    const errorEl = container.querySelector('.video-window__error');
    expect(errorEl).not.toBeNull();
    expect(errorEl!.textContent).toContain('No video source provided');
  });
});
