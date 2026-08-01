export interface VideoWindowObject {
  id: string;
  file?: File;
  url?: string;
  active: boolean;
}

export function renderVideoWindow(
  windowObj: VideoWindowObject,
  onClose: (id: string) => void,
  onToggleActive: (id: string) => void
): HTMLElement {
  const container = document.createElement('div');
  container.className = 'video-window';
  container.dataset.windowId = windowObj.id;

  const video = document.createElement('video');
  video.preload = 'metadata';
  video.controls = true;
  video.style.width = '100%';
  video.style.height = '100%';
  video.style.display = 'block';
  video.style.objectFit = 'contain';
  video.style.background = '#000';

  if (windowObj.file) {
    const objectUrl = URL.createObjectURL(windowObj.file);
    video.src = objectUrl;
    video.addEventListener('error', () => showError(container, 'Unsupported video format or file error.'));
    container.addEventListener('remove', () => URL.revokeObjectURL(objectUrl));
  } else if (windowObj.url && windowObj.url.trim() !== '') {
    video.src = windowObj.url.trim();
    video.addEventListener('error', () => showError(container, `Failed to load video from URL: ${windowObj.url}`));
  } else {
    showError(container, 'No video source provided.');
  }

  const closeBtn = document.createElement('button');
  closeBtn.className = 'video-window__close';
  closeBtn.setAttribute('aria-label', 'Close video window');
  closeBtn.textContent = '✕';
  closeBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    container.dispatchEvent(new Event('remove'));
    onClose(windowObj.id);
  });

  const overlay = document.createElement('div');
  overlay.className = `video-window__overlay ${windowObj.active ? 'video-window__overlay--active' : 'video-window__overlay--inactive'}`;
  overlay.setAttribute('aria-label', windowObj.active ? 'Active: click to deactivate' : 'Inactive: click to activate');
  overlay.addEventListener('click', () => {
    windowObj.active = !windowObj.active;
    overlay.className = `video-window__overlay ${windowObj.active ? 'video-window__overlay--active' : 'video-window__overlay--inactive'}`;
    overlay.setAttribute('aria-label', windowObj.active ? 'Active: click to deactivate' : 'Inactive: click to activate');
    onToggleActive(windowObj.id);
  });

  container.appendChild(video);
  container.appendChild(closeBtn);
  container.appendChild(overlay);

  return container;
}

function showError(container: HTMLElement, message: string): void {
  const existing = container.querySelector('.video-window__error');
  if (existing) existing.remove();
  const errorEl = document.createElement('div');
  errorEl.className = 'video-window__error';
  errorEl.setAttribute('role', 'alert');
  errorEl.textContent = message;
  container.appendChild(errorEl);
}

export function getVideoElement(container: HTMLElement): HTMLVideoElement | null {
  return container.querySelector('video');
}
