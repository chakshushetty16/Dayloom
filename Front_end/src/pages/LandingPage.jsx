import { useEffect, useMemo, useRef, useState } from 'react';
import { AmbientField } from '../components/AmbientField';
import { AppLink } from '../components/AppLink';
import { ThemeSwitcher } from '../components/ThemeSwitcher';
import { useTheme } from '../theme/ThemeContext';
import './LandingPage.css';

const CHAPTERS = [
  {
    eyebrow: 'A LITTLE MORE MEANING',
    title: ['Your camera roll.', 'Main character energy.'],
    body: 'Dayloom turns the photos you already have into 3D living stories that still feel unmistakably like you.',
    cta: 'Make your first journal',
    scene: '/img/park.jpg',
    photos: ['/img/friends.jpg', '/img/cafe.jpg', '/img/sunrise.jpg'],
    captions: ['golden hour crew', 'one more coffee', 'slow morning'],
    layout: 'cover',
    button: 'lime',
  },
  {
    eyebrow: 'THE MOMENTS BETWEEN',
    title: ['The little things,', 'in their own time.'],
    body: 'Sort a chaotic camera roll into days, weeks, months, and trips—without losing the feeling between the frames.',
    cta: 'Meet your memory vault',
    scene: '/img/sunrise.jpg',
    photos: ['/img/mountain.jpg', '/img/park.jpg', '/img/trip.jpg'],
    captions: ['above the clouds', 'sunday walk', 'packed & ready'],
    layout: 'right',
    button: 'dark',
  },
  {
    eyebrow: 'YOUR JOURNAL, YOUR VOICE',
    title: ['Not just what', 'happened.'],
    body: 'A luminous starting point for your story, with room for your notes, your mood, and everything a photo cannot say.',
    cta: 'Start a journal',
    scene: '/img/cafe.jpg',
    photos: ['/img/food.jpg', '/img/friends.jpg', '/img/park.jpg'],
    captions: ['worth the wait', 'best table', 'stay till dusk'],
    layout: 'journal',
    button: 'coral',
  },
  {
    eyebrow: 'THE STUDIO',
    title: ['Make a thing', 'you’ll want to keep.'],
    body: 'Transform favorite memories into editable posters, collages, and stories ready for your feed—or your wall.',
    cta: 'Explore the studio',
    scene: '/img/trip.jpg',
    photos: ['/img/beach.jpg', '/img/mountain.jpg', '/img/cafe.jpg'],
    captions: ['salt & sky', 'ridge line', 'quiet break'],
    layout: 'studio',
    button: 'dark',
  },
  {
    eyebrow: 'PRIVATE BY DEFAULT',
    title: ['Keep the feeling,', 'not just the file.'],
    body: 'Your memories stay private in your own vault. Shape them freely, switch moods anytime, and share only what you choose.',
    cta: 'Come on in',
    scene: '/img/beach.jpg',
    photos: ['/img/friends.jpg', '/img/sunrise.jpg', '/img/park.jpg'],
    captions: ['saved with love', 'first light', 'ours to keep'],
    layout: 'finale',
    button: 'lime',
  },
];

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const smoothstep = (value) => {
  const t = clamp(value, 0, 1);
  return t * t * (3 - 2 * t);
};

function readQuerySettings() {
  if (typeof window === 'undefined') {
    return { forcedProgress: null, screenshot: false, requestedReducedMotion: false };
  }
  const params = new URLSearchParams(window.location.search);
  const rawP = params.get('p');
  const parsedP = rawP === null ? null : Number(rawP);
  return {
    forcedProgress:
      parsedP !== null && Number.isFinite(parsedP) ? clamp(parsedP, 0, 1) : null,
    screenshot: params.get('screenshot') === '1',
    requestedReducedMotion: params.get('reducedMotion') === '1',
  };
}

function getInitialReducedMotion(requested) {
  if (requested) return true;
  if (typeof window === 'undefined') return false;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function LandingPage() {
  const { themeMeta } = useTheme();
  const settings = useMemo(readQuerySettings, []);
  const [reducedMotion, setReducedMotion] = useState(() =>
    getInitialReducedMotion(settings.requestedReducedMotion)
  );
  const [activeIndex, setActiveIndex] = useState(0);
  const [progressReadout, setProgressReadout] = useState(0);

  const trackRef = useRef(null);
  const footerRef = useRef(null);
  const headerRef = useRef(null);
  const sceneRefs = useRef([]);
  const copyRefs = useRef([]);

  useEffect(() => {
    const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const syncMotion = () =>
      setReducedMotion(settings.requestedReducedMotion || motionQuery.matches);
    syncMotion();
    motionQuery.addEventListener?.('change', syncMotion);
    return () => motionQuery.removeEventListener?.('change', syncMotion);
  }, [settings.requestedReducedMotion]);

  useEffect(() => {
    let raf = 0;
    let pointerX = 0;
    let pointerY = 0;
    let targetX = 0;
    let targetY = 0;
    let lastActive = -1;

    const applyFrame = (p) => {
      const chapterProgress = p * (CHAPTERS.length - 1);
      const nextActive = Math.min(CHAPTERS.length - 1, Math.round(chapterProgress));

      if (headerRef.current) {
        const headerAlpha = settings.forcedProgress !== null && p > 0 ? 1 : clamp((p - 0.012) / 0.075, 0, 1);
        headerRef.current.style.setProperty('--header-alpha', headerAlpha.toFixed(3));
        headerRef.current.style.visibility = headerAlpha < 0.02 ? 'hidden' : 'visible';
        headerRef.current.style.pointerEvents = headerAlpha < 0.02 ? 'none' : 'auto';
      }

      const parallaxOn = !reducedMotion && !settings.screenshot;
      const px = parallaxOn ? pointerX : 0;
      const py = parallaxOn ? pointerY : 0;

      for (let i = 0; i < CHAPTERS.length; i += 1) {
        const local = clamp(chapterProgress - i, 0, 1);
        // Zero background bleed: base layer stays opaque while incoming scene dissolves in on top.
        const alpha = i === 0 ? 1 : smoothstep(chapterProgress - i + 1);
        const exitFade = i === CHAPTERS.length - 1 ? 1 : 1 - smoothstep(chapterProgress - i);
        const copyAlpha = clamp((i === 0 ? 1 : alpha) * exitFade, 0, 1);
        const sceneVisible = alpha > 0.01 && (i === CHAPTERS.length - 1 || smoothstep(chapterProgress - (i + 1) + 1) < 0.999);

        const sceneEl = sceneRefs.current[i];
        if (sceneEl) {
          sceneEl.style.opacity = alpha.toFixed(3);
          sceneEl.style.visibility = sceneVisible ? 'visible' : 'hidden';
          sceneEl.style.setProperty('--scene-scale', (1.06 + local * 0.09).toFixed(3));
          sceneEl.style.setProperty('--arch-scale', (1 + local * 0.16).toFixed(3));
          sceneEl.style.setProperty('--mid-scale', (1 + local * 0.24).toFixed(3));
          sceneEl.style.setProperty('--near-scale', (1 + local * 0.44).toFixed(3));
          sceneEl.style.setProperty('--scene-x', `${(-px * 0.6).toFixed(2)}%`);
          sceneEl.style.setProperty('--scene-y', `${(-py * 0.45).toFixed(2)}%`);
          sceneEl.style.setProperty('--arch-x', `${(px * 0.7).toFixed(2)}%`);
          sceneEl.style.setProperty('--arch-y', `${(py * 0.5).toFixed(2)}%`);
          sceneEl.style.setProperty('--mid-x', `${(px * 1.45).toFixed(2)}%`);
          sceneEl.style.setProperty('--mid-y', `${(py * 1.1).toFixed(2)}%`);
          sceneEl.style.setProperty('--near-x', `${(px * 2.9).toFixed(2)}%`);
          sceneEl.style.setProperty('--near-y', `${(py * 2.1).toFixed(2)}%`);
        }

        const copyEl = copyRefs.current[i];
        if (copyEl) {
          copyEl.style.setProperty('--copy-alpha', copyAlpha.toFixed(3));
          const hidden = copyAlpha < 0.2;
          copyEl.style.visibility = hidden ? 'hidden' : 'visible';
          copyEl.setAttribute('aria-hidden', hidden ? 'true' : 'false');
        }
      }

      if (nextActive !== lastActive) {
        lastActive = nextActive;
        setActiveIndex(nextActive);
        setProgressReadout(p);
      }
    };

    const getProgress = () => {
      if (settings.forcedProgress !== null) return settings.forcedProgress;
      const trackHeight = trackRef.current?.offsetHeight || window.innerHeight * CHAPTERS.length;
      const beatHeight = trackHeight / CHAPTERS.length;
      const span = Math.max(1, beatHeight * (CHAPTERS.length - 1));
      return clamp(window.scrollY / span, 0, 1);
    };

    const tick = () => {
      pointerX += (targetX - pointerX) * 0.1;
      pointerY += (targetY - pointerY) * 0.1;
      applyFrame(getProgress());
      if (
        !reducedMotion &&
        !settings.screenshot &&
        (Math.abs(targetX - pointerX) > 0.002 || Math.abs(targetY - pointerY) > 0.002)
      ) {
        raf = requestAnimationFrame(tick);
      } else {
        raf = 0;
      }
    };

    const schedule = () => {
      if (!raf) raf = requestAnimationFrame(tick);
    };

    const onPointer = (event) => {
      if (settings.screenshot || reducedMotion || !window.matchMedia('(pointer:fine)').matches) {
        return;
      }
      targetX = clamp((event.clientX / window.innerWidth - 0.5) * 2, -1, 1);
      targetY = clamp((event.clientY / window.innerHeight - 0.5) * 2, -1, 1);
      schedule();
    };

    applyFrame(getProgress());
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    window.addEventListener('pointermove', onPointer, { passive: true });

    return () => {
      if (raf) cancelAnimationFrame(raf);
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
      window.removeEventListener('pointermove', onPointer);
    };
  }, [settings, reducedMotion]);

  function goToChapter(index) {
    const trackHeight = trackRef.current?.offsetHeight || window.innerHeight * CHAPTERS.length;
    const beatHeight = trackHeight / CHAPTERS.length;
    window.scrollTo({ top: beatHeight * index, behavior: 'smooth' });
  }

  function handleNextOrFooter() {
    if (activeIndex >= CHAPTERS.length - 1) {
      footerRef.current?.scrollIntoView({ behavior: 'smooth' });
    } else {
      goToChapter(activeIndex + 1);
    }
  }

  const isDarkScene = activeIndex === CHAPTERS.length - 1 || themeMeta.isDark;

  return (
    <main
      className={`landing-page${reducedMotion ? ' is-reduced-motion' : ''}${settings.screenshot ? ' is-screenshot' : ''}${isDarkScene ? ' is-dark-scene' : ''}`}
      data-progress={progressReadout.toFixed(2)}
    >
      <AmbientField
        className="landing-particles"
        count={28}
        disabled={reducedMotion || settings.screenshot}
      />

      <div className="parallax-stage" aria-label="Dayloom 3D memory story">
        <div className="parallax-frame">
          {CHAPTERS.map((chapter, index) => (
            <div
              key={chapter.eyebrow}
              ref={(el) => { sceneRefs.current[index] = el; }}
              className={`parallax-layer parallax-scene--${chapter.layout}`}
              style={{ zIndex: index + 1 }}
            >
              <img className="parallax-layer parallax-layer--far" src={chapter.scene} alt="" />
              <div className="parallax-layer parallax-layer--wash" />

              <div className="parallax-layer parallax-layer--arch" aria-hidden="true">
                <div className="scene-arch-wrap">
                  <div className={`arch-glass arch-glass--${chapter.layout}`} />
                  <div className={`gyro-ring gyro-ring--${chapter.layout}`} />
                  <div className={`ceramic-sphere ceramic-sphere--${chapter.layout}`} />
                </div>
              </div>

              <div className="parallax-layer parallax-layer--mid" aria-hidden="true">
                <div className={`scene-photo-stack scene-photo-stack--${chapter.layout}`}>
                  {chapter.photos.map((photo, pIndex) => (
                    <figure className={`depth-print depth-print--${pIndex + 1}`} key={photo}>
                      <img src={photo} alt="" />
                      <figcaption>{chapter.captions[pIndex]}</figcaption>
                    </figure>
                  ))}
                  <span className="depth-tape depth-tape--one" />
                  <span className="depth-tape depth-tape--two" />
                </div>
              </div>

              <div className="parallax-layer parallax-layer--near" aria-hidden="true">
                <div className={`scene-near-object scene-near-object--${chapter.layout}`}>
                  <span className="near-object-orb" />
                  <span className="near-object-loop" />
                  <span className="near-object-leaf" />
                </div>
              </div>
            </div>
          ))}
          <div className="stage-grain" aria-hidden="true" />
        </div>

        {/* Viewport-anchored copy & UI chrome (never clipped on ultrawide!) */}
        <div className="stage-copy-stack">
          {CHAPTERS.map((chapter, index) => {
            const Heading = index === 0 ? 'h1' : 'h2';
            return (
              <section
                key={chapter.eyebrow}
                ref={(el) => { copyRefs.current[index] = el; }}
                className={`scene-copy scene-copy--${chapter.layout}`}
                aria-hidden={index !== 0}
              >
                <span className="scene-eyebrow">{chapter.eyebrow}</span>
                <Heading className="scene-title">
                  {chapter.title.map((line) => (
                    <span key={line}>{line}</span>
                  ))}
                </Heading>
                <p className="scene-body">{chapter.body}</p>
                <div className="scene-cta-row">
                  <AppLink className={`scene-cta scene-cta--${chapter.button}`} page="login">
                    {chapter.cta}
                    <span aria-hidden="true">↗</span>
                  </AppLink>
                  {index === 0 && (
                    <button type="button" className="scene-cta-ghost" onClick={() => goToChapter(1)}>
                      Take the tour <span aria-hidden="true">↓</span>
                    </button>
                  )}
                </div>
              </section>
            );
          })}
        </div>

        <header
          ref={headerRef}
          className="stage-header"
          style={{ '--header-alpha': 0, visibility: 'hidden', pointerEvents: 'none' }}
        >
          <AppLink className="landing-brand" page="login" aria-label="Dayloom home">
            <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
            <span>dayloom</span>
          </AppLink>
          <div className="stage-header-actions">
            <ThemeSwitcher />
            <button type="button" className="header-about" onClick={() => goToChapter(1)}>
              The little things
            </button>
            <AppLink className="header-cta" page="login">
              Open your space <span aria-hidden="true">↗</span>
            </AppLink>
          </div>
        </header>

        <nav className="stage-progress" aria-label="Story chapters">
          <span>{String(activeIndex + 1).padStart(2, '0')}</span>
          <div className="stage-dots">
            {CHAPTERS.map((chapter, index) => (
              <button
                key={chapter.eyebrow}
                type="button"
                className={`stage-dot${index === activeIndex ? ' is-active' : ''}`}
                onClick={() => goToChapter(index)}
                aria-label={`Jump to chapter ${index + 1}: ${chapter.eyebrow}`}
                aria-current={index === activeIndex ? 'step' : undefined}
              />
            ))}
          </div>
          <span>{String(CHAPTERS.length).padStart(2, '0')}</span>
        </nav>

        <button
          type="button"
          className="stage-scroll-hint"
          onClick={handleNextOrFooter}
          aria-label={
            activeIndex >= CHAPTERS.length - 1 ? 'Scroll to footer' : 'Scroll to the next chapter'
          }
        >
          <i aria-hidden="true">↓</i>
          <span>{activeIndex >= CHAPTERS.length - 1 ? 'CONTINUE BELOW' : 'SCROLL TO FEEL IT'}</span>
        </button>
      </div>

      <div ref={trackRef} className="parallax-track" id="story-beats" aria-hidden="true">
        {CHAPTERS.map((chapter) => (
          <div className="parallax-beat" key={chapter.eyebrow} />
        ))}
      </div>

      <div className="landing-mobile" id="story-mobile">
        <header className="mobile-brandbar">
          <AppLink className="landing-brand" page="login">
            <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
            <span>dayloom</span>
          </AppLink>
          <ThemeSwitcher />
          <AppLink className="header-cta" page="login">
            Start <span aria-hidden="true">↗</span>
          </AppLink>
        </header>
        {CHAPTERS.map((chapter, index) => {
          const Heading = index === 0 ? 'h1' : 'h2';
          return (
            <section className={`mobile-chapter mobile-chapter--${chapter.layout}`} key={chapter.eyebrow}>
              <div className="mobile-chapter-art">
                <img className="mobile-scene-img" src={chapter.scene} alt="" />
                <div className="mobile-photo-stack">
                  <img src={chapter.photos[0]} alt="" />
                  <img src={chapter.photos[1]} alt="" />
                </div>
              </div>
              <div className="mobile-chapter-copy">
                <span className="scene-eyebrow">0{index + 1} / {chapter.eyebrow}</span>
                <Heading>
                  {chapter.title.map((line) => (
                    <span key={line}>{line}</span>
                  ))}
                </Heading>
                <p>{chapter.body}</p>
                <div className="scene-cta-row">
                  <AppLink className={`scene-cta scene-cta--${chapter.button}`} page="login">
                    {chapter.cta}
                    <span aria-hidden="true">↗</span>
                  </AppLink>
                </div>
              </div>
            </section>
          );
        })}
      </div>

      <footer ref={footerRef} className="landing-footer">
        <div className="footer-mark">
          <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
          dayloom
        </div>
        <p>Make a little room for the moments that made you.</p>
        <AppLink className="footer-link" page="login">
          Your space, whenever you’re ready <span aria-hidden="true">↗</span>
        </AppLink>
        <span className="footer-note">Private by default · Yours to shape · 3D Atelier Experience</span>
      </footer>
    </main>
  );
}
