import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { isDemoDriveConnected, isDemoMode, setDemoDriveConnected } from '../lib/demoMode';
import { disconnectDrive, getDriveStatus, prepareDriveConnectUrl } from '../lib/driveApi';

export function useDriveConnection({ enabled = true } = {}) {
  const demoMode = isDemoMode();
  const [searchParams] = useSearchParams();
  const [state, setState] = useState(() => {
    if (demoMode) {
      const connected = isDemoDriveConnected();
      return {
        loading: false,
        connected,
        status: connected ? 'connected' : 'disconnected',
        connectedAt: connected ? new Date().toISOString() : null,
        error: '',
        busy: false,
      };
    }
    return {
      loading: enabled,
      connected: false,
      status: 'disconnected',
      connectedAt: null,
      error: '',
      busy: false,
    };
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
    if (demoMode) {
      const connected = isDemoDriveConnected();
      setState((prev) => ({
        ...prev,
        loading: false,
        connected,
        status: connected ? 'connected' : 'disconnected',
        connectedAt: connected ? prev.connectedAt || new Date().toISOString() : null,
        error: '',
      }));
      return;
    }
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
  }, [demoMode, enabled]);

  useEffect(() => {
    if (!enabled || demoMode) return undefined;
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
  }, [demoMode, enabled]);

  const connect = useCallback(async () => {
    if (demoMode) {
      setDemoDriveConnected(true);
      setState((prev) => ({
        ...prev,
        busy: false,
        connected: true,
        status: 'connected',
        connectedAt: new Date().toISOString(),
        error: '',
      }));
      return;
    }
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
  }, [demoMode]);

  const disconnect = useCallback(async () => {
    if (demoMode) {
      setDemoDriveConnected(false);
      setState((prev) => ({
        ...prev,
        busy: false,
        connected: false,
        status: 'disconnected',
        error: '',
      }));
      return;
    }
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
  }, [demoMode]);

  return {
    ...state,
    notice,
    isQueryError: Boolean(driveError),
    refreshStatus,
    connect,
    disconnect,
  };
}
