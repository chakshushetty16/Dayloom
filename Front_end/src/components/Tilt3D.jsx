import { useRef } from 'react';

/**
 * Adds smooth, GPU-accelerated pointer-driven 3D perspective tilt + specular glare.
 * Automatically degrades cleanly on touch devices or prefers-reduced-motion.
 */
export function Tilt3D({
  children,
  className = '',
  maxTilt = 8,
  lift = 8,
  glare = true,
  style,
  ...props
}) {
  const ref = useRef(null);

  function handleMove(event) {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    if (!window.matchMedia('(pointer: fine)').matches) return;

    const rect = el.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nx = (event.clientX - rect.left) / rect.width;
    const ny = (event.clientY - rect.top) / rect.height;
    const rx = (0.5 - ny) * maxTilt * 2;
    const ry = (nx - 0.5) * maxTilt * 2;

    el.style.setProperty('--tilt-rx', `${rx.toFixed(2)}deg`);
    el.style.setProperty('--tilt-ry', `${ry.toFixed(2)}deg`);
    el.style.setProperty('--tilt-z', `${lift}px`);
    el.style.setProperty('--glare-x', `${(nx * 100).toFixed(1)}%`);
    el.style.setProperty('--glare-y', `${(ny * 100).toFixed(1)}%`);
    el.style.setProperty('--glare-o', glare ? '1' : '0');
  }

  function handleLeave() {
    const el = ref.current;
    if (!el) return;
    el.style.setProperty('--tilt-rx', '0deg');
    el.style.setProperty('--tilt-ry', '0deg');
    el.style.setProperty('--tilt-z', '0px');
    el.style.setProperty('--glare-o', '0');
  }

  return (
    <div
      ref={ref}
      className={`tilt3d${className ? ` ${className}` : ''}`}
      onPointerMove={handleMove}
      onPointerLeave={handleLeave}
      style={style}
      {...props}
    >
      {children}
      {glare && <span className="tilt3d-glare" aria-hidden="true" />}
    </div>
  );
}
