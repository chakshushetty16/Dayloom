import { useContext } from 'react';
import { useLocation } from 'react-router-dom';
import { useTheme } from '../theme/ThemeContext';
import { AllPagesContext, AppLink } from './AppLink';
import { ThemeSwitcher } from './ThemeSwitcher';

const NAV_ITEMS = [
  { page: 'home', label: 'Today', active: 'home', paths: ['/home', '/home.html'] },
  {
    page: 'create',
    label: 'Journal',
    active: 'journal',
    paths: ['/create', '/create.html', '/generating', '/generating.html', '/editor', '/editor.html'],
  },
  { page: 'vault', label: 'Vault', active: 'vault', paths: ['/vault', '/vault.html'] },
  {
    page: 'templates',
    label: 'Studio',
    active: 'studio',
    paths: ['/templates', '/templates.html', '/customize', '/customize.html', '/export', '/export.html'],
  },
];

export function Nav({ active }) {
  const isAllPages = useContext(AllPagesContext);
  const { pathname } = useLocation();
  const { user } = useTheme();

  const displayName = user?.full_name?.trim() || user?.email?.trim() || 'Account';
  const initial = displayName.charAt(0).toUpperCase() || 'D';

  return (
    <header className="nav">
      <AppLink className="logo" page="home" aria-label="Dayloom home">
        <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
        <span>dayloom</span>
      </AppLink>

      <nav className="nav-links" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const isCurrent = isAllPages
            ? active === item.active
            : item.paths.includes(pathname) || active === item.active;
          return (
            <AppLink
              key={item.page}
              page={item.page}
              className={`nav-link${isCurrent ? ' on' : ''}`}
              aria-current={isCurrent ? 'page' : undefined}
            >
              {item.label}
            </AppLink>
          );
        })}
      </nav>

      <div className="nav-actions">
        <ThemeSwitcher />
        <AppLink className="plan-pill" page="plans">
          {user?.plan || 'Free space'} <span aria-hidden="true">↗</span>
        </AppLink>
        <AppLink
          className="avatar-link"
          page="plans"
          title={displayName}
          aria-label={`Account: ${displayName}`}
        >
          <span className="av" aria-hidden="true">{initial}</span>
        </AppLink>
      </div>
    </header>
  );
}
