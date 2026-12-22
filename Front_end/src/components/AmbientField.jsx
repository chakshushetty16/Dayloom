import { useEffect, useRef } from 'react';
import { useTheme } from '../theme/ThemeContext';

const PALETTES = {
  atelier: ['255,101,87', '217,255,116', '86,83,217', '255,196,120'],
  midnight: ['124,120,255', '213,255,102', '255,122,107', '94,234,212'],
  sunset: ['239,91,76', '255,209,102', '123,75,148', '255,168,142'],
};

/**
 * Lightweight ambient 3D depth-sorted bokeh/particle canvas reacting to theme + pointer.
 */
export function AmbientField({ className = '', count = 26, disabled = false }) {
  const canvasRef = useRef(null);
  const { theme } = useTheme();

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || disabled) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const colors = PALETTES[theme] || PALETTES.atelier;
    let width = 0;
    let height = 0;
    let dpr = 1;
    let raf = 0;
    const pointer = { x: 0, y: 0, tx: 0, ty: 0 };

    const particles = Array.from({ length: count }, (_, i) => {
      const z = 0.25 + Math.random() * 0.85;
      return {
        x: Math.random(),
        y: Math.random(),
        z,
        radius: 1.8 + z * 5.2,
        vx: (Math.random() - 0.5) * 0.00018 * (0.6 + z),
        vy: -0.00012 - Math.random() * 0.00024 * z,
        phase: i * 1.37 + Math.random() * Math.PI * 2,
        color: colors[i % colors.length],
        alpha: 0.16 + z * 0.26,
      };
    });

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.clientWidth || window.innerWidth;
      height = canvas.clientHeight || window.innerHeight;
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function onPointer(event) {
      pointer.tx = (event.clientX / window.innerWidth - 0.5) * 2;
      pointer.ty = (event.clientY / window.innerHeight - 0.5) * 2;
    }

    function draw(time) {
      const t = time * 0.001;
      pointer.x += (pointer.tx - pointer.x) * 0.04;
      pointer.y += (pointer.ty - pointer.y) * 0.04;

      ctx.clearRect(0, 0, width, height);

      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];
        p.x += p.vx + Math.sin(t * 0.35 + p.phase) * 0.00009;
        p.y += p.vy;
        if (p.y < -0.08) {
          p.y = 1.08;
          p.x = Math.random();
        }
        if (p.x < -0.06) p.x = 1.06;
        if (p.x > 1.06) p.x = -0.06;

        const px = p.x * width + pointer.x * p.z * 32;
        const py = p.y * height + pointer.y * p.z * 22;
        const pulse = 0.8 + 0.2 * Math.sin(t * 1.15 + p.phase);
        const r = p.radius * pulse;

        const grad = ctx.createRadialGradient(px, py, 0, px, py, r * 3.2);
        grad.addColorStop(0, `rgba(${p.color}, ${p.alpha})`);
        grad.addColorStop(0.5, `rgba(${p.color}, ${(p.alpha * 0.38).toFixed(3)})`);
        grad.addColorStop(1, `rgba(${p.color}, 0)`);

        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(px, py, r * 3.2, 0, Math.PI * 2);
        ctx.fill();
      }

      raf = requestAnimationFrame(draw);
    }

    resize();
    window.addEventListener('resize', resize);
    window.addEventListener('pointermove', onPointer, { passive: true });
    raf = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', resize);
      window.removeEventListener('pointermove', onPointer);
    };
  }, [theme, count, disabled]);

  if (disabled) return null;

  return (
    <canvas
      ref={canvasRef}
      className={`ambient-field${className ? ` ${className}` : ''}`}
      aria-hidden="true"
    />
  );
}
