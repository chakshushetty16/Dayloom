import { useContext, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';
import {
  STUDIO_CAPTIONS,
  STUDIO_COLORS,
  STUDIO_PHOTOS,
  getColorById,
  getTemplateById,
  loadStudioState,
  saveStudioState,
} from '../lib/studioData';

export function CustomizePage() {
  const isAllPages = useContext(AllPagesContext);
  const [searchParams] = useSearchParams();
  const queryTemplateId = searchParams.get('template');

  const [studio, setStudio] = useState(() => {
    const saved = loadStudioState();
    if (queryTemplateId && queryTemplateId !== saved.templateId) {
      const tpl = getTemplateById(queryTemplateId);
      return {
        ...saved,
        templateId: tpl.id,
        photoId: tpl.photo,
        title: tpl.title,
        colorId: null,
      };
    }
    return saved;
  });
  const [photoTab, setPhotoTab] = useState('uploads');
  const [panelTab, setPanelTab] = useState('captions');

  useEffect(() => {
    if (!isAllPages) {
      saveStudioState(studio);
    }
  }, [isAllPages, studio]);

  const template = getTemplateById(studio.templateId);
  const activeColor = getColorById(studio.colorId);
  const previewStyle = activeColor
    ? { background: activeColor.bg, color: activeColor.text }
    : undefined;

  const displayedPhotos =
    photoTab === 'uploads' ? STUDIO_PHOTOS.slice(0, 6) : STUDIO_PHOTOS.slice(2, 8);

  return (
    <section className="page app-page" id="s-edit">
      {/* BACKEND: GET /assets?source=uploads|vault · POST /designs {templateId, slots[], title, colors} · POST /captions {designId|storyId, tone} · autosave PATCH /designs/:id */}
      <Nav active="studio" />
      <main className="wrap">
        <div className="step">
          <AppLink className="on" page="templates">
            <b>1</b>Pick a design
          </AppLink>
          <span className="on">
            <b>2</b>Make it yours
          </span>
          <AppLink page="export">
            <b>3</b>Export
          </AppLink>
        </div>
        <div className="tri">
          <aside>
            <div className="row" style={{ marginBottom: 10 }}>
              <button
                type="button"
                className={`chip${photoTab === 'uploads' ? ' on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setPhotoTab('uploads')}
              >
                Uploads
              </button>
              <button
                type="button"
                className={`chip${photoTab === 'vault' ? ' on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setPhotoTab('vault')}
              >
                Vault
              </button>
            </div>
            <div className="g2" style={{ gap: 10 }}>
              {displayedPhotos.map((photo) => {
                const isSelected = studio.photoId === photo.id;
                return (
                  <button
                    key={photo.id}
                    type="button"
                    aria-label={`Use ${photo.label} photo`}
                    className={`ph ${photo.id}`}
                    style={{
                      minHeight: 70,
                      border: 'none',
                      cursor: 'pointer',
                      outline: isSelected ? '3px solid var(--coral)' : undefined,
                      outlineOffset: isSelected ? 2 : undefined,
                    }}
                    onClick={() => setStudio((prev) => ({ ...prev, photoId: photo.id }))}
                  />
                );
              })}
            </div>
            <p className="dim" style={{ marginTop: 8 }}>
              Tap a photo to place it
            </p>
          </aside>
          <div className="phone">
            <div className={`tpl ${template.className}`} style={previewStyle}>
              <div className={`ph ${studio.photoId}`} />
              <h3>{studio.title || 'Untitled memory'}</h3>
            </div>
          </div>
          <aside>
            <div className="row" style={{ marginBottom: 12 }}>
              <button
                type="button"
                className={`chip${panelTab === 'text' ? ' on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setPanelTab('text')}
              >
                Text
              </button>
              <button
                type="button"
                className={`chip${panelTab === 'style' ? ' on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setPanelTab('style')}
              >
                Style
              </button>
              <button
                type="button"
                className={`chip${panelTab === 'captions' ? ' on' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setPanelTab('captions')}
              >
                Captions
              </button>
            </div>

            {panelTab !== 'style' && (
              <>
                <b>Title</b>
                <input
                  value={studio.title}
                  onChange={(e) => setStudio((prev) => ({ ...prev, title: e.target.value }))}
                  style={{ margin: '6px 0 12px' }}
                />
              </>
            )}

            {panelTab !== 'text' && (
              <>
                <b>Colours</b>
                <div className="sw" style={{ margin: '6px 0 12px' }}>
                  {STUDIO_COLORS.map((color) => {
                    const isSelected = studio.colorId === color.id;
                    return (
                      <button
                        key={color.id}
                        type="button"
                        aria-label={`Use ${color.label} colour`}
                        onClick={() => setStudio((prev) => ({ ...prev, colorId: color.id }))}
                        style={{
                          background: 'transparent',
                          border: 'none',
                          padding: 0,
                          cursor: 'pointer',
                        }}
                      >
                        <i
                          style={{
                            background: color.swatch,
                            outline: isSelected ? '2px solid var(--ink)' : undefined,
                            outlineOffset: isSelected ? 2 : undefined,
                          }}
                        />
                      </button>
                    );
                  })}
                </div>
              </>
            )}

            {panelTab !== 'style' && (
              <>
                <b>Caption ideas</b>
                <div style={{ marginTop: 8 }}>
                  {STUDIO_CAPTIONS.map((cap) => {
                    const isSelected = studio.captionId === cap.id;
                    return (
                      <button
                        key={cap.id}
                        type="button"
                        className={`cap${isSelected ? ' on' : ''}`}
                        style={{
                          width: '100%',
                          textAlign: 'left',
                          cursor: 'pointer',
                          fontFamily: 'inherit',
                          fontSize: 'inherit',
                          color: 'inherit',
                        }}
                        onClick={() => setStudio((prev) => ({ ...prev, captionId: cap.id }))}
                      >
                        <span className="lab" style={{ color: cap.color }}>
                          {cap.label}
                        </span>
                        <br />
                        {cap.text}
                      </button>
                    );
                  })}
                </div>
              </>
            )}

            <AppLink className="btn w" page="export" style={{ marginTop: 10 }}>
              Continue to export
            </AppLink>
          </aside>
        </div>
      </main>
    </section>
  );
}
