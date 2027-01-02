import { useContext, useEffect, useState } from 'react';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';
import {
  STUDIO_FORMATS,
  getCaptionById,
  getColorById,
  getPhotoById,
  getTemplateById,
  loadStudioState,
  saveStudioState,
} from '../lib/studioData';

async function renderDesignToPng({ title, photoSrc, bgStyle, textColor, width, height }) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Canvas not supported.');

  const colorMatches = bgStyle.match(/#[0-9a-fA-F]{3,8}/g) || ['#ff6b5a', '#ffb84d'];
  const grad = ctx.createLinearGradient(0, 0, width, height);
  grad.addColorStop(0, colorMatches[0]);
  grad.addColorStop(1, colorMatches[1] || colorMatches[0]);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, width, height);

  const img = new Image();
  img.crossOrigin = 'anonymous';
  await new Promise((resolve, reject) => {
    img.onload = resolve;
    img.onerror = reject;
    img.src = photoSrc;
  });

  const pad = Math.round(width * 0.065);
  const frameW = width - pad * 2;
  const frameH = Math.round(height * 0.58);
  const scale = Math.max(frameW / img.width, frameH / img.height);
  const drawW = img.width * scale;
  const drawH = img.height * scale;
  const offsetX = pad + (frameW - drawW) / 2;
  const offsetY = pad + (frameH - drawH) / 2;

  ctx.save();
  const radius = 36;
  ctx.beginPath();
  ctx.roundRect(pad, pad, frameW, frameH, radius);
  ctx.clip();
  ctx.drawImage(img, offsetX, offsetY, drawW, drawH);
  ctx.restore();

  ctx.fillStyle = textColor || '#ffffff';
  ctx.font = `600 ${Math.round(width * 0.085)}px Georgia, serif`;
  ctx.fillText(title || 'Dayloom memory', pad, pad + frameH + Math.round(height * 0.12), frameW);

  ctx.globalAlpha = 0.72;
  ctx.font = `500 ${Math.round(width * 0.028)}px sans-serif`;
  ctx.fillText('made with dayloom', pad, height - pad);

  return canvas.toDataURL('image/png');
}

export function ExportPage() {
  const isAllPages = useContext(AllPagesContext);
  const [studio, setStudio] = useState(loadStudioState);
  const [notice, setNotice] = useState('');
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (!isAllPages) {
      saveStudioState(studio);
    }
  }, [isAllPages, studio]);

  const template = getTemplateById(studio.templateId);
  const activeColor = getColorById(studio.colorId);
  const activePhoto = getPhotoById(studio.photoId);
  const activeCaption = getCaptionById(studio.captionId);
  const activeFormat =
    STUDIO_FORMATS.find((fmt) => fmt.id === studio.formatId) || STUDIO_FORMATS[0];

  const previewStyle = activeColor
    ? { background: activeColor.bg, color: activeColor.text, aspectRatio: activeFormat.ratio }
    : { aspectRatio: activeFormat.ratio };

  async function handleDownloadPng() {
    setDownloading(true);
    setNotice('');
    try {
      const dataUrl = await renderDesignToPng({
        title: studio.title,
        photoSrc: activePhoto.src,
        bgStyle: activeColor?.bg || template.background,
        textColor: activeColor?.text || template.textColor,
        width: activeFormat.width,
        height: activeFormat.height,
      });
      const link = document.createElement('a');
      link.href = dataUrl;
      link.download = `dayloom-${activeFormat.id}.png`;
      link.click();
      setNotice(`Downloaded ${activeFormat.label} PNG (${activeFormat.size}).`);
    } catch {
      setNotice('Could not generate the PNG in this browser.');
    } finally {
      setDownloading(false);
    }
  }

  async function handleCopyCaption() {
    try {
      await navigator.clipboard.writeText(activeCaption.text);
      setNotice('Caption copied to clipboard.');
    } catch {
      setNotice('Select the caption text below to copy it.');
    }
  }

  return (
    <section className="page app-page" id="s-export">
      {/* BACKEND: POST /renders {designId, format} → job → GET /renders/:id (PNG url) · ledger: generation +1 · GET /usage · POST /billing/checkout */}
      <Nav active="studio" />
      <main className="wrap">
        <div className="step">
          <AppLink className="on" page="templates">
            <b>1</b>Pick a design
          </AppLink>
          <AppLink className="on" page="customize">
            <b>2</b>Make it yours
          </AppLink>
          <span className="on">
            <b>3</b>Export
          </span>
        </div>
        <div className="g2" style={{ alignItems: 'start' }}>
          <div className="phone">
            <div className={`tpl ${template.className}`} style={previewStyle}>
              <div className={`ph ${studio.photoId}`} />
              <h3>{studio.title || 'Untitled memory'}</h3>
            </div>
          </div>
          <div>
            <div className="card">
              <h2 style={{ fontSize: 26 }}>Your post is ready</h2>
              <div style={{ margin: '12px 0', lineHeight: 2.1 }}>
                {STUDIO_FORMATS.map((fmt) => (
                  <label key={fmt.id} style={{ display: 'block', cursor: 'pointer' }}>
                    <input
                      type="radio"
                      name="f"
                      checked={studio.formatId === fmt.id}
                      onChange={() => setStudio((prev) => ({ ...prev, formatId: fmt.id }))}
                    />{' '}
                    <b>{fmt.label}</b> <span className="dim">{fmt.size}</span>
                  </label>
                ))}
              </div>
              <div className="row">
                {isAllPages ? (
                  <>
                    <AppLink className="btn" page="export">
                      Download PNG
                    </AppLink>
                    <AppLink className="btn o" page="export">
                      Copy caption
                    </AppLink>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      className="btn"
                      disabled={downloading}
                      onClick={handleDownloadPng}
                    >
                      {downloading ? 'Rendering…' : 'Download PNG'}
                    </button>
                    <button type="button" className="btn o" onClick={handleCopyCaption}>
                      Copy caption
                    </button>
                  </>
                )}
              </div>
              {notice && (
                <p className="story-notice" role="status" style={{ marginTop: 12 }}>
                  {notice}
                </p>
              )}
            </div>
            <div className="card" style={{ margin: '14px 0' }}>
              <span className="lab">Caption</span>
              <p>{activeCaption.text}</p>
            </div>
            <div className="lock">
              <span className="lab" style={{ color: 'var(--amber)' }}>
                Free generation used
              </span>
              <h2 style={{ fontSize: 24, margin: '4px 0' }}>Want another design?</h2>
              <p style={{ color: '#c9c8e4', marginBottom: 12 }}>
                First generation was free. More designs are pay-per-template.
              </p>
              <AppLink className="btn" page="plans">
                Generate another design
              </AppLink>
            </div>
          </div>
        </div>
      </main>
    </section>
  );
}
