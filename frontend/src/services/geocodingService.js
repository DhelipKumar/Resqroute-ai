/*
 * Geocoding Service Layer - OpenStreetMap Nominatim Provider with Debouncing
 * -------------------------------------------------------------------------
 * Provides decoupled location searching and reverse geocoding.
 */

// Custom debounce utility
function createDebouncer(delayMs = 300) {
  let timeoutId = null;
  return (func) => {
    if (timeoutId) clearTimeout(timeoutId);
    return new Promise((resolve, reject) => {
      timeoutId = setTimeout(async () => {
        try {
          const res = await func();
          resolve(res);
        } catch (err) {
          reject(err);
        }
      }, delayMs);
    });
  };
}

const searchDebouncer = createDebouncer(300);

/**
 * Searches locations using OpenStreetMap Nominatim API with 300ms debouncing.
 * Returns standardized array of location objects.
 */
export function searchLocations(query) {
  if (!query || query.trim().length < 2) {
    return Promise.resolve([]);
  }

  return searchDebouncer(async () => {
    try {
      const url = `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query)}&limit=6&addressdetails=1`;
      const res = await fetch(url, {
        headers: {
          'User-Agent': 'ResQRoute-AI-Emergency-Routing-App/1.0',
          'Accept-Language': 'en-US,en;q=0.9',
        },
      });

      if (!res.ok) throw new Error(`Geocoding HTTP ${res.status}`);
      const data = await res.json();

      return data.map((item) => {
        const shortName = item.address?.amenity || item.address?.hospital || item.address?.building || item.name || item.display_name.split(',')[0];
        return {
          name: shortName,
          display_name: item.display_name,
          latitude: parseFloat(item.lat),
          longitude: parseFloat(item.lon),
        };
      });
    } catch (err) {
      console.warn('Geocoding API search failed, falling back to local dataset:', err.message);
      return fallbackLocationSearch(query);
    }
  });
}

/**
 * Reverse geocodes latitude and longitude into standardized location object.
 */
export async function reverseGeocode(latitude, longitude) {
  try {
    const url = `https://nominatim.openstreetmap.org/reverse?format=json&lat=${latitude}&lon=${longitude}&addressdetails=1`;
    const res = await fetch(url, {
      headers: {
        'User-Agent': 'ResQRoute-AI-Emergency-Routing-App/1.0',
        'Accept-Language': 'en-US,en;q=0.9',
      },
    });

    if (!res.ok) throw new Error(`Reverse geocode HTTP ${res.status}`);
    const item = await res.json();

    const shortName = item.address?.amenity || item.address?.hospital || item.address?.road || item.name || item.display_name.split(',')[0];
    return {
      name: shortName || 'Selected Location',
      display_name: item.display_name || `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`,
      latitude: parseFloat(latitude),
      longitude: parseFloat(longitude),
    };
  } catch (err) {
    console.warn('Reverse geocoding failed, returning coordinate fallback:', err.message);
    return {
      name: `Location (${latitude.toFixed(3)}, ${longitude.toFixed(3)})`,
      display_name: `Point at Latitude: ${latitude.toFixed(5)}, Longitude: ${longitude.toFixed(5)}`,
      latitude: parseFloat(latitude),
      longitude: parseFloat(longitude),
    };
  }
}

// Fallback search suggestions if network is offline or Nominatim rate-limited
function fallbackLocationSearch(query) {
  const localList = [
    { name: 'Apollo Emergency Hospital', display_name: 'Apollo Hospital, Greams Road, Thousand Lights, Chennai', latitude: 13.0604, longitude: 80.2496 },
    { name: 'Rajiv Gandhi General Hospital', display_name: 'Rajiv Gandhi Govt General Hospital, EVR Periyar Salai, Chennai', latitude: 13.0815, longitude: 80.2778 },
    { name: 'Central Ambulance Station', display_name: '108 Ambulance Dispatch Station, Park Town, Chennai', latitude: 13.0850, longitude: 80.2100 },
    { name: 'Anna Nagar Rescue Station', display_name: 'Fire & Rescue Station, 2nd Avenue, Anna Nagar, Chennai', latitude: 13.0878, longitude: 80.2185 },
    { name: 'KMC Trauma Center', display_name: 'Kilpauk Medical College Hospital, PH Road, Chennai', latitude: 13.0780, longitude: 80.2430 },
    { name: 'MGM Healthcare Hospital', display_name: 'MGM Healthcare, Nelson Manickam Road, Aminjikarai, Chennai', latitude: 13.0735, longitude: 80.2240 },
  ];

  const qLower = query.toLowerCase();
  return localList.filter((item) => item.name.toLowerCase().includes(qLower) || item.display_name.toLowerCase().includes(qLower));
}
