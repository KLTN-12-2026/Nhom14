import { useEffect, useState } from 'react';
import { SEASONS, getSeasonSetting, resolveSeason, setSeasonSetting } from '../../theme/seasonTheme';

const OPTIONS = [
  { key: 'auto', label: 'Tự động', icon: '✨' },
  ...Object.values(SEASONS).map((s) => ({ key: s.key, label: s.label, icon: s.icon })),
  { key: 'off', label: 'Tắt', icon: '🚫' },
];

export default function SeasonSwitcher() {
  const [open, setOpen] = useState(false);
  const [setting, setSetting] = useState(() => getSeasonSetting());
  const [season, setSeason] = useState(() => resolveSeason(getSeasonSetting()));

  useEffect(() => {
    const onChange = (e) => {
      const nextSetting = e?.detail?.setting || getSeasonSetting();
      setSetting(nextSetting);
      setSeason(resolveSeason(nextSetting));
    };
    window.addEventListener('season-theme-change', onChange);
    return () => window.removeEventListener('season-theme-change', onChange);
  }, []);

  function chon(next) {
    setSeasonSetting(next);
    setSetting(next);
    setSeason(resolveSeason(next));
    setOpen(false);
  }

  const isOff = setting === 'off' || season === 'off';
  const currentIcon = isOff ? '🚫' : (SEASONS[season]?.icon || '✨');
  const currentLabel = isOff ? 'Tắt' : (SEASONS[season]?.label || 'Tự động');

  return (
    <div className="fixed bottom-4 left-4 z-[60]">
      {open && (
        <div className="mb-2 w-44 rounded-2xl border border-gray-200 bg-white/95 p-2 shadow-xl backdrop-blur">
          <p className="px-2 pb-1 text-[11px] font-bold uppercase tracking-wide text-gray-500">Giao diện theo mùa</p>
          {OPTIONS.map((o) => {
            const active = setting === o.key;
            return (
              <button
                key={o.key}
                type="button"
                onClick={() => chon(o.key)}
                className={`flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm transition ${
                  active ? 'bg-amber-50 font-semibold text-amber-800' : 'text-gray-700 hover:bg-gray-50'
                }`}
              >
                <span>{o.icon}</span>
                <span>{o.label}</span>
                {o.key === 'auto' && setting === 'auto' && (
                  <span className="ml-auto text-[10px] text-gray-400">({SEASONS[season]?.label})</span>
                )}
              </button>
            );
          })}
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 rounded-full border border-gray-200 bg-white/95 px-3 py-2 text-sm font-semibold text-gray-700 shadow-lg backdrop-blur transition hover:-translate-y-0.5 hover:shadow-xl"
        aria-label="Đổi giao diện theo mùa"
        title="Đổi giao diện theo mùa"
      >
        <span className="text-base">{currentIcon}</span>
        <span className="hidden sm:inline">{isOff ? 'Mùa: Tắt' : `Mùa: ${currentLabel}`}</span>
      </button>
    </div>
  );
}
