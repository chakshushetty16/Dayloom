import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { disconnectDrive, getDriveStatus, prepareDriveConnectUrl } from '../lib/driveApi';

export function useDriveConnection({ enabled = true } = {}) {
  const [searchParams] = useSearchParams();
  const [state, setState] = useState({
    loading: enabled,
    connected: false,
    status: 'disconnected',
    connectedAt: null,
    error: '',
    busy: false,
  });

  const driveQuery = searchParams.get('drive');
  const driveError = searchParams.get('drive_error');

  const notice =
    driveQuery === 'connected'
      ? 'Google Drive is connected and your Dayloom folders are ready.'
      : driveError
        ? 'Google Drive authorization was cancelled or failed. Please try again.'
        : '';

  const refreshStatus = useCallback(async () => {
    if (!enabled) return;
    setState((prev) => ({ ...prev, loading: true, error: '' }));
    try {
      const data = await getDriveStatus();
      setState((prev) => ({
        ...prev,
        loading: false,
        connected: Boolean(data.connected),
        status: data.status || (data.connected ? 'connected' : 'disconnected'),
        connectedAt: data.connected_at || null,
        error: '',
      }));
    } catch (err) {
      setState((prev) => ({
        ...prev,
        loading: false,
        error: err?.message || 'Unable to check Google Drive connection.',
      }));
    }
  }, [enabled]);

  useEffect(() => {
    if (!enabled) return undefined;
    let active = true;
    getDriveStatus()
      .then((data) => {
        if (!active) return;
        setState((prev) => ({
          ...prev,
          loading: false,
          connected: Boolean(data.connected),
          status: data.status || (data.connected ? 'connected' : 'disconnected'),
          connectedAt: data.connected_at || null,
          error: '',
        }));
      })
      .catch((err) => {
        if (!active) return;
        setState((prev) => ({
          ...prev,
          loading: false,
          error: err?.message || 'Unable to check Google Drive connection.',
        }));
      });
    return () => {
      active = false;
    };
  }, [enabled]);

  const connect = useCallback(async () => {
    setState((prev) => ({ ...prev, busy: true, error: '' }));
    try {
      const url = await prepareDriveConnectUrl();
      window.location.assign(url);
    } catch (err) {
      setState((prev) => ({
        ...prev,
        busy: false,
        error: err?.message || 'Unable to start Google Drive setup.',
      }));
    }
  }, []);

  const disconnect = useCallback(async () => {
    setState((prev) => ({ ...prev, busy: true, error: '' }));
    try {
      await disconnectDrive();
      setState((prev) => ({
        ...prev,
        busy: false,
        connected: false,
        status: 'disconnected',
      }));
    } catch (err) {
      setState((prev) => ({
        ...prev,
        busy: false,
        error: err?.message || 'Unable to disconnect Google Drive.',
      }));
    }
  }, []);

  return {
    ...state,
    notice,
    isQueryError: Boolean(driveError),
    refreshStatus,
    connect,
    disconnect,
  };
}
