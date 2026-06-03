/**
 * Vitest setup — registers jest-dom matchers (toBeInTheDocument etc.) on
 * Vitest's expect and provides browser API shims that jsdom doesn't ship with.
 */

import '@testing-library/jest-dom/vitest';

// jsdom doesn't implement matchMedia; some components query it for responsive checks.
if (typeof window !== 'undefined' && !window.matchMedia) {
  window.matchMedia = (query) => ({
    matches: false,
    media: query,
    onchange: null,
    addEventListener: () => {},
    removeEventListener: () => {},
    addListener: () => {},
    removeListener: () => {},
    dispatchEvent: () => false,
  });
}

// MediaRecorder is referenced by MeetingUpload's Recorder component on import.
if (typeof window !== 'undefined' && !window.MediaRecorder) {
  window.MediaRecorder = class {
    static isTypeSupported() {
      return true;
    }
    start() {}
    stop() {}
    pause() {}
    resume() {}
  };
}
