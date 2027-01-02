import { useCallback, useEffect, useRef, useState } from 'react';
import {
  addDemoMediaFiles,
  deleteDemoMediaItem,
  isDemoMode,
  listDemoMedia,
} from '../lib/demoMode';
import {
  deleteDriveMedia,
  getDriveMediaPreviewUrl,
  listDriveMedia,
  uploadDriveMedia,
} from '../lib/driveApi';

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function DrivePreviewTile({ item, onDelete, deleting, selectable, selected, onToggleSelect }) {
  const [previewFailed, setPreviewFailed] = useState(false);

  return (
    <div
      className={`card ${selectable ? 'drive-tile-selectable' : ''} ${selected ? 'is-selected' : ''}`}
      style={{
        padding: 10,
        position: 'relative',
        outline: selected ? '2px solid var(--coral)' : undefined,
        cursor: selectable ? 'pointer' : undefined,
      }}
      onClick={selectable && onToggleSelect ? () => onToggleSelect(item.media_id) : undefined}
    >
      {selectable && (
        <span
          className={`drive-select-badge ${selected ? 'is-selected' : ''}`}
          aria-hidden="true"
        >
          {selected ? '✓' : '+'}
        </span>
      )}
      <div
        style={{
          borderRadius: 12,
          overflow: 'hidden',
          background: 'var(--soft)',
          aspectRatio: '4 / 3',
          display: 'grid',
          placeItems: 'center',
        }}
      >
        {previewFailed ? (
          <span className="dim" style={{ padding: 8, textAlign: 'center' }}>
            Preview unavailable
          </span>
        ) : (
          <img
            src={item.preview_url || getDriveMediaPreviewUrl(item.media_id)}
            alt={item.filename}
            loading="lazy"
            style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
            onError={() => setPreviewFailed(true)}
          />
        )}
      </div>
      <div className="row" style={{ marginTop: 8, justifyContent: 'space-between', flexWrap: 'nowrap' }}>
        <div style={{ minWidth: 0 }}>
          <b
            title={item.filename}
            style={{
              display: 'block',
              fontSize: 13,
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            {item.filename}
          </b>
          <span className="dim">
            {formatBytes(item.file_size)} · {item.processing_status}
          </span>
        </div>
        {onDelete && (
          <button
            type="button"
            className="chip"
            disabled={deleting}
            onClick={(e) => {
              e.stopPropagation();
              onDelete(item.media_id);
            }}
            title="Remove photo"
            style={{ cursor: 'pointer', flexShrink: 0 }}
          >
            {deleting ? '…' : 'Remove'}
          </button>
        )}
      </div>
    </div>
  );
}

export function DrivePhotoSection({
  drive,
  heading = 'Google Drive photos',
  emptyText = 'No photos uploaded to your Drive vault yet.',
  columnsClass = 'g3',
  selectedIds = null,
  onToggleSelect = null,
  onUploaded = null,
}) {
  const fileInputRef = useRef(null);
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState('');
  const [error, setError] = useState('');
  const [dragging, setDragging] = useState(false);

  const demoMode = isDemoMode();
  const loadMedia = useCallback(async () => {
    setLoading(true);
    setError('');
    if (demoMode) {
      const page = listDemoMedia();
      setItems(page.items || []);
      setTotal(page.total || 0);
      setLoading(false);
      return;
    }
    try {
      const page = await listDriveMedia({ category: 'photo', page: 1, pageSize: 24 });
      setItems(page.items || []);
      setTotal(page.total || 0);
    } catch (err) {
      setError(err?.message || 'Unable to load Drive photos.');
    } finally {
      setLoading(false);
    }
  }, [demoMode]);

  useEffect(() => {
    loadMedia();
  }, [loadMedia]);

  async function handleFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    if (!drive.connected) {
      setError('Connect Google Drive before uploading photos.');
      return;
    }

    setUploading(true);
    setError('');
    if (demoMode) {
      const uploaded = addDemoMediaFiles(files);
      setItems((prev) => [...uploaded, ...prev]);
      setTotal((prev) => prev + uploaded.length);
      if (onUploaded && uploaded.length) {
        onUploaded(uploaded);
      }
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      return;
    }
    const uploaded = [];
    try {
      for (const file of files) {
        const asset = await uploadDriveMedia(file);
        uploaded.push(asset);
      }
      setItems((prev) => {
        const seen = new Set(uploaded.map((item) => item.media_id));
        return [...uploaded, ...prev.filter((item) => !seen.has(item.media_id))];
      });
      setTotal((prev) => prev + uploaded.length);
      if (onUploaded && uploaded.length) {
        onUploaded(uploaded);
      }
    } catch (err) {
      setError(err?.message || 'Failed to upload one or more photos.');
      await loadMedia();
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  }

  async function handleDelete(mediaId) {
    setDeletingId(mediaId);
    setError('');
    if (demoMode) {
      const next = deleteDemoMediaItem(mediaId);
      setItems(next);
      setTotal(next.length);
      setDeletingId('');
      return;
    }
    try {
      await deleteDriveMedia(mediaId);
      setItems((prev) => prev.filter((item) => item.media_id !== mediaId));
      setTotal((prev) => Math.max(0, prev - 1));
    } catch (err) {
      setError(err?.message || 'Failed to delete photo.');
    } finally {
      setDeletingId('');
    }
  }

  return (
    <div
      className="drop"
      style={{
        marginTop: 16,
        background: dragging ? '#fff4e5' : undefined,
      }}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        handleFiles(e.dataTransfer.files);
      }}
    >
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div>
          <b>{heading}</b>
          <span className="dim" style={{ marginLeft: 8 }}>
            · {total} {total === 1 ? 'photo' : 'photos'} in Drive
          </span>
        </div>
        <div className="row">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp,image/heic"
            multiple
            style={{ display: 'none' }}
            onChange={(e) => handleFiles(e.target.files)}
          />
          {drive.connected ? (
            <button
              type="button"
              className="btn"
              disabled={uploading}
              onClick={() => fileInputRef.current?.click()}
            >
              {uploading ? 'Uploading to Drive…' : 'Upload photos'}
            </button>
          ) : (
            <button
              type="button"
              className="btn o"
              disabled={drive.busy || drive.loading}
              onClick={drive.connect}
            >
              {drive.busy ? 'Connecting…' : 'Connect Drive to upload'}
            </button>
          )}
        </div>
      </div>

      {error && (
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
          {error}
        </p>
      )}

      {loading ? (
        <p className="dim" style={{ marginTop: 14 }}>
          Loading photos from Google Drive…
        </p>
      ) : items.length === 0 ? (
        <p className="dim" style={{ marginTop: 14 }}>
          {emptyText}
        </p>
      ) : (
        <div className={columnsClass} style={{ marginTop: 14 }}>
          {items.map((item) => (
            <DrivePreviewTile
              key={item.media_id}
              item={item}
              deleting={deletingId === item.media_id}
              onDelete={handleDelete}
              selectable={Boolean(onToggleSelect)}
              selected={Array.isArray(selectedIds) && selectedIds.includes(item.media_id)}
              onToggleSelect={onToggleSelect}
            />
          ))}
        </div>
      )}
    </div>
  );
}
