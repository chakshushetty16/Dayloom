import { useEffect, useState } from 'react';

export function UserAvatar({ user, forceFallback = false, size, className = 'av' }) {
  const [imageFailed, setImageFailed] = useState(false);

  useEffect(() => {
    setImageFailed(false);
  }, [user?.avatar_url]);

  const displayName = user?.full_name || user?.email || 'Account';
  const initial = forceFallback
    ? 'R'
    : (user?.full_name || user?.email || 'R').trim().charAt(0).toUpperCase();
  const showImage = !forceFallback && Boolean(user?.avatar_url) && !imageFailed;

  const style = size ? { width: size, height: size } : undefined;

  return (
    <span className={className} style={style} title={displayName} aria-label={displayName}>
      {showImage ? (
        <img
          src={user.avatar_url}
          alt={displayName}
          referrerPolicy="no-referrer"
          onError={() => setImageFailed(true)}
        />
      ) : (
        initial
      )}
    </span>
  );
}
