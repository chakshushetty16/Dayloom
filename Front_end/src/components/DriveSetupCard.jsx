export function DriveSetupCard({
  drive,
  allowDisconnect = false,
  compact = false,
}) {
  const statusLabel = drive.loading
    ? 'Checking…'
    : drive.connected
      ? 'Connected'
      : drive.status === 'reconnect_required'
        ? 'Reconnect needed'
        : 'Not connected';

  return (
    <div className="card" style={{ marginBottom: 16 }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div>
          <span className="lab" style={{ color: drive.connected ? 'var(--teal)' : 'var(--coral)' }}>
            Google Drive storage · {statusLabel}
          </span>
          <h2 style={{ fontSize: compact ? 20 : 24, marginTop: 4 }}>
            {drive.connected ? 'Your Dayloom Drive vault is ready' : 'Connect Google Drive for your photos'}
          </h2>
          <p className="mut" style={{ marginTop: 4 }}>
            {drive.connected
              ? 'Photos you upload are stored privately in your own Google Drive and streamed securely for preview.'
              : 'Dayloom uses separate drive.file permission to store only the photos you upload into your own Drive folder.'}
          </p>
        </div>
        <div className="row">
          {!drive.loading && !drive.connected && (
            <button type="button" className="btn" disabled={drive.busy} onClick={drive.connect}>
              {drive.busy
                ? 'Connecting…'
                : drive.status === 'reconnect_required'
                  ? 'Reconnect Google Drive'
                  : 'Connect Google Drive'}
            </button>
          )}
          {!drive.loading && drive.connected && allowDisconnect && (
            <button type="button" className="btn o" disabled={drive.busy} onClick={drive.disconnect}>
              {drive.busy ? 'Disconnecting…' : 'Disconnect Drive'}
            </button>
          )}
        </div>
      </div>

      {drive.notice && (
        <p
          className="dim"
          role="status"
          style={{
            marginTop: 10,
            padding: '8px 12px',
            borderRadius: 10,
            background: drive.isQueryError ? '#ffe9e6' : '#e6f8f5',
            color: drive.isQueryError ? '#8a2318' : '#125c54',
          }}
        >
          {drive.notice}
        </p>
      )}

      {drive.error && (
        <p
          className="dim"
          role="alert"
          style={{
            marginTop: 10,
            padding: '8px 12px',
            borderRadius: 10,
            background: '#ffe9e6',
            color: '#8a2318',
          }}
        >
          {drive.error}
        </p>
      )}
    </div>
  );
}
