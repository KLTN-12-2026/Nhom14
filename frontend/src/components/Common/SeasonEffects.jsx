import { useEffect, useMemo, useState } from 'react';
import { getSeasonSetting, resolveSeason, SEASONS } from '../../theme/seasonTheme';

const CONFIG = {
  spring: {
    items: ['🌸', '🌼', '🍃', '🌷', '✨'],
    corners: ['🌸', '🌿'],
    banner: 'Mùa Xuân rực rỡ — Chúc bạn một hành trình gây quỹ đầy cảm hứng!',
  },
  summer: {
    items: ['☀️', '🌊', '🍉', '⭐', '🐚'],
    corners: ['☀️', '🌴'],
    banner: 'Mùa Hè năng lượng — Cùng lan tỏa ý tưởng bùng nổ!',
  },
  autumn: {
    items: ['🍂', '🍁', '🍃', '✨', '🧡'],
    corners: ['🍁', '🍂'],
    banner: 'Mùa Thu ấm áp — Gieo ý tưởng, gặt yêu thương!',
  },
  winter: {
    items: ['❄️', '✨', '☃️', '💙', '🌨️'],
    corners: ['❄️', '☕'],
    banner: 'Mùa Đông ấm lòng — Cùng nhau gây quỹ vì cộng đồng!',
  },
};

function makeItems(season) {
  const icons = CONFIG[season]?.items || CONFIG.autumn.items;
  const count = 14;
  return Array.from({ length: count }).map((_, i) => {
    const icon = icons[i % icons.length];
    const left = (i * 7.3) % 100;
    const size = 16 + (i % 5) * 5;
    const duration = 10 + (i % 6) * 2;
    const delay = (i % 10) * 0.9;
    const drift = ((i % 2 === 0 ? 1 : -1) * (20 + (i % 4) * 15));
    const opacity = 0.35 + (i % 4) * 0.1;
    return { id: i, icon, left, size, duration, delay, drift, opacity };
  });
}

export default function SeasonEffects() {
  const [season, setSeason] = useState(() => resolveSeason(getSeasonSetting()));

  useEffect(() => {
    const onChange = (e) => setSeason(e?.detail?.season || resolveSeason(getSeasonSetting()));
    window.addEventListener('season-theme-change', onChange);
    return () => window.removeEventListener('season-theme-change', onChange);
  }, []);

  const items = useMemo(() => (season === 'off' ? [] : makeItems(season)), [season]);
  if (season === 'off') return null;
  const conf = CONFIG[season] || CONFIG.autumn;

  return (
    <>
      <div className="season-fx-layer" aria-hidden="true">
        {items.map((it) => (
          <span
            key={it.id}
            className="season-fx-item"
            style={{
              left: `${it.left}%`,
              fontSize: `${it.size}px`,
              animationDuration: `${it.duration}s`,
              animationDelay: `${it.delay}s`,
              opacity: it.opacity,
              ['--drift']: `${it.drift}px`,
            }}
          >
            {it.icon}
          </span>
        ))}
      </div>
      <div className="season-fx-corner left" aria-hidden="true">{conf.corners[0]}</div>
      <div className="season-fx-corner right" aria-hidden="true">{conf.corners[1]}</div>
    </>
  );
}
