/**
 * Thematic ambient motion layers rendered inside each "Little moments, lately."
 * memory card on the dashboard. Pure GPU-accelerated CSS + lightweight inline SVG.
 */
export function MemoryCardScene({ scene }) {
  if (scene === 'sun') {
    return (
      <div className="mem-scene mem-scene--sun" aria-hidden="true">
        <div className="mem-sun-orb" />
        <div className="mem-sun-rays" />
        <div className="mem-sun-horizon" />

        <svg className="mem-leaf mem-leaf--1" viewBox="0 0 32 32" fill="none">
          <path
            d="M27 5C15 6 7 13 5 27c14-2 21-10 22-22Z"
            fill="currentColor"
            fillOpacity="0.88"
          />
          <path
            d="M6 26C12 20 19 13 26 6"
            stroke="rgba(255,244,214,0.65)"
            strokeWidth="1.2"
            strokeLinecap="round"
          />
        </svg>
        <svg className="mem-leaf mem-leaf--2" viewBox="0 0 32 32" fill="none">
          <path
            d="M27 5C15 6 7 13 5 27c14-2 21-10 22-22Z"
            fill="currentColor"
            fillOpacity="0.78"
          />
          <path
            d="M6 26C12 20 19 13 26 6"
            stroke="rgba(255,244,214,0.55)"
            strokeWidth="1.2"
            strokeLinecap="round"
          />
        </svg>
        <svg className="mem-leaf mem-leaf--3" viewBox="0 0 32 32" fill="none">
          <path
            d="M27 5C15 6 7 13 5 27c14-2 21-10 22-22Z"
            fill="currentColor"
            fillOpacity="0.7"
          />
        </svg>

        <span className="mem-mote mem-mote--1" />
        <span className="mem-mote mem-mote--2" />
        <span className="mem-mote mem-mote--3" />
        <span className="mem-mote mem-mote--4" />
        <span className="mem-mote mem-mote--5" />
      </div>
    );
  }

  if (scene === 'sea') {
    return (
      <div className="mem-scene mem-scene--sea" aria-hidden="true">
        <div className="mem-sea-glow" />

        <div className="mem-gull mem-gull--1">
          <svg viewBox="0 0 36 14" fill="none">
            <path
              d="M2 10c5-7 11-7 16 1 5-8 11-8 16-1"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        <div className="mem-gull mem-gull--2">
          <svg viewBox="0 0 36 14" fill="none">
            <path
              d="M2 10c5-7 11-7 16 1 5-8 11-8 16-1"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>

        <div className="mem-shimmer-group">
          <span className="mem-shimmer mem-shimmer--1" />
          <span className="mem-shimmer mem-shimmer--2" />
          <span className="mem-shimmer mem-shimmer--3" />
        </div>

        <div className="mem-waves">
          <svg
            className="mem-wave mem-wave--back"
            viewBox="0 0 1200 120"
            preserveAspectRatio="none"
          >
            <path d="M0 56 C100 24, 200 24, 300 56 C400 88, 500 88, 600 56 C700 24, 800 24, 900 56 C1000 88, 1100 88, 1200 56 L1200 120 L0 120 Z" />
          </svg>
          <svg
            className="mem-wave mem-wave--mid"
            viewBox="0 0 1200 120"
            preserveAspectRatio="none"
          >
            <path d="M0 68 C100 96, 200 96, 300 68 C400 40, 500 40, 600 68 C700 96, 800 96, 900 68 C1000 40, 1100 40, 1200 68 L1200 120 L0 120 Z" />
          </svg>
          <svg
            className="mem-wave mem-wave--front"
            viewBox="0 0 1200 120"
            preserveAspectRatio="none"
          >
            <path d="M0 80 C100 56, 200 56, 300 80 C400 104, 500 104, 600 80 C700 56, 800 56, 900 80 C1000 104, 1100 104, 1200 80 L1200 120 L0 120 Z" />
          </svg>
        </div>

        <span className="mem-spray mem-spray--1" />
        <span className="mem-spray mem-spray--2" />
        <span className="mem-spray mem-spray--3" />
      </div>
    );
  }

  if (scene === 'coffee') {
    return (
      <div className="mem-scene mem-scene--coffee" aria-hidden="true">
        <div className="mem-cafe-glow" />
        <div className="mem-cafe-ring" />
        <div className="mem-cafe-ring mem-cafe-ring--inner" />

        <div className="mem-steam-wrap">
          <svg className="mem-steam mem-steam--1" viewBox="0 0 40 90" fill="none">
            <path
              d="M20 84 C8 66, 32 50, 18 32 C8 18, 22 10, 20 4"
              stroke="currentColor"
              strokeWidth="2.4"
              strokeLinecap="round"
            />
          </svg>
          <svg className="mem-steam mem-steam--2" viewBox="0 0 40 90" fill="none">
            <path
              d="M20 84 C32 64, 10 48, 22 30 C30 16, 16 10, 20 4"
              stroke="currentColor"
              strokeWidth="2.1"
              strokeLinecap="round"
            />
          </svg>
          <svg className="mem-steam mem-steam--3" viewBox="0 0 40 90" fill="none">
            <path
              d="M20 84 C10 68, 28 52, 16 36 C8 22, 24 12, 18 4"
              stroke="currentColor"
              strokeWidth="1.9"
              strokeLinecap="round"
            />
          </svg>
        </div>

        <span className="mem-aroma mem-aroma--1" />
        <span className="mem-aroma mem-aroma--2" />
        <span className="mem-aroma mem-aroma--3" />
        <span className="mem-aroma mem-aroma--4" />
      </div>
    );
  }

  return null;
}
