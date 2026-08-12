import L from 'leaflet';

/**
 * Creates custom SVG HTML DivIcons for Leaflet maps with minimalist glowing rings.
 */
export function createCustomMarkerIcon(type) {
  let color = '#3b82f6';
  let badgeSvg = '';
  let ringClass = '';

  if (type === 'incident') {
    color = '#ff2a5f'; // Neon Red
    ringClass = 'shadow-lg shadow-rose-500/50 animate-pulse';
    badgeSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ff2a5f" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`;
  } else if (type === 'station') {
    color = '#06b6d4'; // Electric Cyan
    ringClass = 'shadow-lg shadow-cyan-500/50';
    badgeSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1 .4-1 1v10c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/></svg>`;
  } else if (type === 'hospital') {
    color = '#10b981'; // Emerald
    ringClass = 'shadow-lg shadow-emerald-500/50';
    badgeSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6v12"/><path d="M6 12h12"/><rect width="18" height="18" x="3" y="3" rx="2"/></svg>`;
  }

  const html = `
    <div class="relative flex items-center justify-center">
      <div class="w-10 h-10 rounded-2xl bg-slate-950 border-2 flex items-center justify-center ${ringClass}" style="border-color: ${color};">
        ${badgeSvg}
      </div>
    </div>
  `;

  return L.divIcon({
    html: html,
    className: 'custom-leaflet-marker',
    iconSize: [40, 40],
    iconAnchor: [20, 20],
    popupAnchor: [0, -20],
  });
}

/**
 * Creates moving emergency vehicle icon with rotatable heading badge.
 */
export function createMovingVehicleIcon(heading = 0) {
  const html = `
    <div class="relative flex items-center justify-center">
      <div class="w-11 h-11 rounded-2xl bg-slate-950 border-2 border-cyan-400 shadow-xl shadow-cyan-500/60 flex items-center justify-center transition-transform duration-300" style="transform: rotate(${heading}deg);">
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00f0ff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1 .4-1 1v10c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/></svg>
      </div>
      <div class="absolute -top-1 -right-1 w-3.5 h-3.5 rounded-full bg-rose-500 animate-ping border border-white" />
    </div>
  `;

  return L.divIcon({
    html: html,
    className: 'custom-leaflet-vehicle-marker',
    iconSize: [44, 44],
    iconAnchor: [22, 22],
    popupAnchor: [0, -22],
  });
}


