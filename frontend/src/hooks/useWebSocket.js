/**
 * useWebSocket — Custom hook for real-time pipeline progress.
 *
 * Connects to /ws/meetings/{meetingId} and accumulates events.
 * Returns { events, currentStage, currentStatus, lastDetail, isConnected }.
 * Automatically reconnects on disconnect with exponential backoff.
 * Cleans up on unmount.
 */

import { useEffect, useRef, useState, useCallback } from 'react';

/**
 * Determine the WebSocket URL from the current location.
 * In development, Vite proxies /ws to the backend.
 */
function getWsUrl(meetingId) {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}/ws/meetings/${meetingId}`;
}

/**
 * @param {number|null} meetingId — pass null/undefined to skip connection
 * @param {Object} options
 * @param {number} options.maxReconnectAttempts — default 5
 * @param {Function} options.onComplete — called when stage is 'complete'
 * @returns {{ events: Array, currentStage: string, currentStatus: string, lastDetail: string|null, isConnected: boolean }}
 */
export function useWebSocket(meetingId, options = {}) {
  const { maxReconnectAttempts = 5, onComplete } = options;

  const [events, setEvents] = useState([]);
  const [currentStage, setCurrentStage] = useState('');
  const [currentStatus, setCurrentStatus] = useState('');
  const [lastDetail, setLastDetail] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  const wsRef = useRef(null);
  const reconnectAttempts = useRef(0);
  const reconnectTimer = useRef(null);
  const onCompleteRef = useRef(onComplete);

  /* Keep the callback ref current without re-triggering the effect */
  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  const connect = useCallback(() => {
    if (!meetingId) return;

    const ws = new WebSocket(getWsUrl(meetingId));
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      reconnectAttempts.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setEvents((prev) => [...prev, data]);
        setCurrentStage(data.stage || '');
        setCurrentStatus(data.status || '');
        setLastDetail(data.detail || null);

        /* Notify parent when pipeline completes */
        if (data.stage === 'complete' && data.status === 'done') {
          onCompleteRef.current?.();
        }

        /* Also notify on failure so UI can react */
        if (data.status === 'error') {
          /* stage will be 'failed' or 'error' */
        }
      } catch {
        /* ignore non-JSON messages */
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
      wsRef.current = null;

      /* Don't reconnect if we're already complete or hit max attempts */
      if (
        reconnectAttempts.current < maxReconnectAttempts &&
        currentStage !== 'complete' &&
        currentStatus !== 'error'
      ) {
        const delay = Math.min(1000 * 2 ** reconnectAttempts.current, 16000);
        reconnectAttempts.current += 1;
        reconnectTimer.current = setTimeout(connect, delay);
      }
    };

    ws.onerror = () => {
      /* onclose will fire after onerror — reconnect handled there */
    };
  }, [meetingId, maxReconnectAttempts, currentStage, currentStatus]);

  useEffect(() => {
    /* Reset state when meeting changes */
    setEvents([]);
    setCurrentStage('');
    setCurrentStatus('');
    setLastDetail(null);
    setIsConnected(false);
    reconnectAttempts.current = 0;

    connect();

    return () => {
      clearTimeout(reconnectTimer.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [meetingId]); // eslint-disable-line react-hooks/exhaustive-deps

  return { events, currentStage, currentStatus, lastDetail, isConnected };
}
