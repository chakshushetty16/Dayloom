import { THEMES, useTheme } from '../theme/ThemeContext';

export function ThemeSwitcher({ className = '' }) {
  const { theme, setTheme } = useTheme();

  return (
    <div
      className={`theme-switcher${className ? ` ${className}` : ''}`}
      role="group"
      aria-label="Color theme"
    >
      {THEMES.map((item) => {
        const active = item.id === theme;
        return (
          <button
            key={item.id}
            type="button"
            className={`theme-dot${active ? ' is-active' : ''}`}
            onClick={() => setTheme(item.id)}
            aria-pressed={active}
            aria-label={`${item.name} theme`}
            title={`${item.name} theme`}
            style={{
              '--sw-a': item.swatch[0],
              '--sw-b': item.swatch[1],
              '--sw-c': item.swatch[2],
            }}
          >
            <span className="theme-dot-core" aria-hidden="true" />
            <span className="theme-dot-label">{item.name}</span>
          </button>
        );
      })}
    </div>
  );
}
