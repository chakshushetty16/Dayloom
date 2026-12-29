import { createContext, useContext } from 'react';
import { Link } from 'react-router-dom';

export const AllPagesContext = createContext(false);

const PAGE_MAP = {
  login: { route: '/login', hash: '#login' },
  home: { route: '/home', hash: '#home' },
  create: { route: '/create', hash: '#j-create' },
  generating: { route: '/generating', hash: '#generating' },
  editor: { route: '/editor', hash: '#j-editor' },
  vault: { route: '/vault', hash: '#vault' },
  templates: { route: '/templates', hash: '#s-pick' },
  customize: { route: '/customize', hash: '#s-edit' },
  export: { route: '/export', hash: '#s-export' },
  plans: { route: '/plans', hash: '#plans' },
};

/**
 * Renders either a React Router Link or an in-page hash anchor when inside AllPages.
 */
export function AppLink({ page, to, children, ...props }) {
  const isAllPages = useContext(AllPagesContext);
  const target = PAGE_MAP[page] || PAGE_MAP.home;

  if (isAllPages) {
    return (
      <a href={target.hash} {...props}>
        {children}
      </a>
    );
  }

  return (
    <Link to={to || target.route} {...props}>
      {children}
    </Link>
  );
}
