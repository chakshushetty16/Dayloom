import { createContext, useContext, useEffect, useMemo, useState } from 'react';

export const THEMES = [
  {
    id: 'atelier',
    name: 'Atelier',
    swatch: ['#ff6557', '#d9ff74', '#5653d9'],
    isDark: false,
  },
  {
    id: 'midnight',
    name: 'Midnight',
    swatch: ['#7c78ff', '#d5ff66', '#ff7a6b'],
    isDark: true,
  },
  {
    id: 'sunset',
    name: 'Sunset',
    swatch: ['#ef5b4c', '#ffd166', '#7b4b94'],
    isDark: false,
  },
];

const THEME_STORAGE_KEY = 'dayloom-theme';
const USER_STORAGE_KEY = 'dayloom-demo-user';

const ThemeContext = createContext({
  theme: 'atelier',
  themeMeta: THEMES[0],
  setTheme: () => {},
  cycleTheme: () => {},
  user: null,
  signInDemo: () => {},
  signOutDemo: () => {},
});

function readStoredTheme() {
  try {
    const params = new URLSearchParams(window.location.search);
    const fromUrl = params.get('theme');
    if (fromUrl && THEMES.some((t) => t.id === fromUrl)) return fromUrl;
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (saved && THEMES.some((t) => t.id === saved)) return saved;
  } catch {
    // Ignore storage access errors.
  }
  return 'atelier';
}

function readStoredUser() {
  try {
    const raw = window.localStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(readStoredTheme);
  const [user, setUser] = useState(readStoredUser);

  const themeMeta = useMemo(
    () => THEMES.find((t) => t.id === theme) || THEMES[0],
    [theme]
  );

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage access errors.
    }
  }, [theme]);

  const setTheme = (next) => {
    if (THEMES.some((t) => t.id === next)) setThemeState(next);
  };

  const cycleTheme = () => {
    const idx = THEMES.findIndex((t) => t.id === theme);
    setThemeState(THEMES[(idx + 1) % THEMES.length].id);
  };

  const signInDemo = (profile) => {
    const nextUser = {
      full_name: profile?.full_name?.trim() || 'Dayloom Explorer',
      email: profile?.email?.trim() || 'explorer@dayloom.app',
      plan: 'Free space',
    };
    setUser(nextUser);
    try {
      window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(nextUser));
    } catch {
      // Ignore storage access errors.
    }
  };

  const signOutDemo = () => {
    setUser(null);
    try {
      window.localStorage.removeItem(USER_STORAGE_KEY);
    } catch {
      // Ignore storage access errors.
    }
  };

  const value = useMemo(
    () => ({ theme, themeMeta, setTheme, cycleTheme, user, signInDemo, signOutDemo }),
    [theme, themeMeta, user]
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}
