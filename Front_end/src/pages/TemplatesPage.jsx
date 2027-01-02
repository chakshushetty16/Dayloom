import { useContext, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AllPagesContext, AppLink } from '../components/AppLink';
import { Nav } from '../components/Nav';
import {
  STUDIO_TEMPLATES,
  TEMPLATE_FILTERS,
  loadStudioState,
  saveStudioState,
} from '../lib/studioData';

export function TemplatesPage() {
  const isAllPages = useContext(AllPagesContext);
  const navigate = useNavigate();
  const [activeFilter, setActiveFilter] = useState('all');
  const [selectedId, setSelectedId] = useState(() => loadStudioState().templateId);

  const visibleTemplates =
    activeFilter === 'all'
      ? STUDIO_TEMPLATES
      : STUDIO_TEMPLATES.filter((tpl) => tpl.categories.includes(activeFilter));

  function handleSelectTemplate(tpl, goNext = false) {
    setSelectedId(tpl.id);
    if (!isAllPages) {
      const current = loadStudioState();
      saveStudioState({
        ...current,
        templateId: tpl.id,
        photoId: tpl.photo,
        title: tpl.title,
        colorId: null,
      });
      if (goNext) {
        navigate(`/customize?template=${encodeURIComponent(tpl.id)}`);
      }
    }
  }

  return (
    <section className="page app-page" id="s-pick">
      {/* BACKEND: GET /templates?format&type · POST /reference-requests (file + rights confirmation) · GET /usage (free generations left) */}
      <Nav active="studio" />
      <main className="wrap">
        <div className="step">
          <span className="on">
            <b>1</b>Pick a design
          </span>
          <AppLink page="customize">
            <b>2</b>Make it yours
          </AppLink>
          <AppLink page="export">
            <b>3</b>Export
          </AppLink>
        </div>
        <div className="row" style={{ marginBottom: 16 }}>
          {TEMPLATE_FILTERS.map((filter) => (
            <button
              key={filter.id}
              type="button"
              className={`chip${activeFilter === filter.id ? ' on' : ''}`}
              style={{ cursor: 'pointer' }}
              onClick={() => setActiveFilter(filter.id)}
            >
              {filter.label}
            </button>
          ))}
          <span className="pill" style={{ marginLeft: 'auto', color: 'var(--teal)' }}>
            1 free generation left
          </span>
        </div>
        <div className="g4">
          {visibleTemplates.map((tpl) => {
            const isSelected = tpl.id === selectedId;
            return isAllPages ? (
              <AppLink
                key={tpl.id}
                page="customize"
                className={`tpl ${tpl.className}${isSelected ? ' sel' : ''}`}
              >
                <div className={`ph ${tpl.photo}`} />
                <h3>{tpl.title}</h3>
              </AppLink>
            ) : (
              <button
                key={tpl.id}
                type="button"
                className={`tpl ${tpl.className}${isSelected ? ' sel' : ''}`}
                style={{ border: 'none', textAlign: 'left', cursor: 'pointer', fontFamily: 'inherit' }}
                onClick={() => handleSelectTemplate(tpl, true)}
              >
                <div className={`ph ${tpl.photo}`} />
                <h3>{tpl.title}</h3>
              </button>
            );
          })}
          <AppLink
            page="customize"
            className="drop"
            style={{
              gridColumn: 'span 2',
              display: 'grid',
              placeContent: 'center',
              textAlign: 'center',
            }}
          >
            <b style={{ fontSize: 18 }}>＋ Bring your own reference</b>
            <span className="mut">
              Upload a design you love. We’ll recreate it with your photos.
            </span>
          </AppLink>
        </div>
        <div className="row" style={{ marginTop: 20 }}>
          <AppLink
            className="btn"
            page="customize"
            to={`/customize?template=${encodeURIComponent(selectedId)}`}
          >
            Use this design
          </AppLink>
        </div>
      </main>
    </section>
  );
}
