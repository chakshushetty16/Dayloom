import { useContext } from 'react';
import { useAuth } from '../auth/AuthContext';
import { AllPagesContext, AppLink } from './AppLink';

export function Nav({ active }) {
  const isAllPages = useContext(AllPagesContext);
  const { user } = useAuth();
  const avatarLabel = isAllPages
    ? 'R'
    : (user?.full_name || user?.email || 'R').trim().charAt(0).toUpperCase();

  return (
    <header className="nav">
      <AppLink className="logo" page="home">
        <i />
        Dayloom
      </AppLink>
      <nav>
        <AppLink page="home" className={active === 'home' ? 'on' : undefined}>
          Home
        </AppLink>
        <AppLink page="create" className={active === 'journal' ? 'on' : undefined}>
          Journal
        </AppLink>
        <AppLink page="vault" className={active === 'vault' ? 'on' : undefined}>
          Vault
        </AppLink>
        <AppLink page="templates" className={active === 'studio' ? 'on' : undefined}>
          Studio
        </AppLink>
      </nav>
      <AppLink className="pill" page="plans">
        Free · 10 uploads · 1 template
      </AppLink>
      <AppLink className="av" page="plans" title={user?.email || 'Account'}>
        {avatarLabel}
      </AppLink>
    </header>
  );
}
