// Seasonal theme helper for Rising Idea UI.
// Stores user override in localStorage; defaults to "auto" (detect by month).

export const SEASON_KEY = 'rising_season_theme';

export const SEASONS = {
  spring: {
    key: 'spring',
    label: 'Xuân',
    icon: '🌸',
    months: [2, 3, 4],
  },
  summer: {
    key: 'summer',
    label: 'Hạ',
    icon: '🌊',
    months: [5, 6, 7],
  },
  autumn: {
    key: 'autumn',
    label: 'Thu',
    icon: '🍂',
    months: [8, 9, 10],
  },
  winter: {
    key: 'winter',
    label: 'Đông',
    icon: '❄️',
    months: [11, 12, 1],
  },
};

export function getSeasonByMonth(month = new Date().getMonth() + 1) {
  if ([2, 3, 4].includes(month)) return 'spring';
  if ([5, 6, 7].includes(month)) return 'summer';
  if ([8, 9, 10].includes(month)) return 'autumn';
  return 'winter';
}

export function getSeasonSetting() {
  try {
    const v = localStorage.getItem(SEASON_KEY);
    if (v && (v === 'auto' || v === 'off' || SEASONS[v])) return v;
  } catch {
    // ignore
  }
  return 'auto';
}

export function resolveSeason(setting = getSeasonSetting()) {
  if (setting === 'off') return 'off';
  if (setting === 'auto') return getSeasonByMonth();
  return SEASONS[setting] ? setting : getSeasonByMonth();
}

export function applySeason(setting = getSeasonSetting()) {
  const season = resolveSeason(setting);
  if (typeof document !== 'undefined') {
    if (season === 'off') {
      document.documentElement.removeAttribute('data-season');
    } else {
      document.documentElement.setAttribute('data-season', season);
    }
    document.documentElement.setAttribute('data-season-setting', setting);
  }
  return season;
}

export function setSeasonSetting(setting) {
  const next = setting === 'auto' || setting === 'off' || SEASONS[setting] ? setting : 'auto';
  try {
    localStorage.setItem(SEASON_KEY, next);
  } catch {
    // ignore
  }
  applySeason(next);
  // notify other tabs/components
  try {
    window.dispatchEvent(new CustomEvent('season-theme-change', { detail: { setting: next, season: resolveSeason(next) } }));
  } catch {
    // ignore
  }
  return next;
}
