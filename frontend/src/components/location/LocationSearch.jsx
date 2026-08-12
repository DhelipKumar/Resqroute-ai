import React, { useState, useEffect, useRef } from 'react';
import { Search, MapPin, X, Loader2, AlertCircle, CheckCircle2, Crosshair } from 'lucide-react';
import { searchLocations } from '../../services/geocodingService';

export default function LocationSearch({
  label,
  placeholder,
  value,
  onSelectLocation,
  onClearLocation,
  isMapSelectActive,
  onToggleMapSelect,
  accentColor = 'cyan',
}) {
  const [query, setQuery] = useState(value ? value.name || value.display_name : '');
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const dropdownRef = useRef(null);

  // Sync internal query string if parent value changes externally
  useEffect(() => {
    if (value) {
      setQuery(value.name || value.display_name);
    } else {
      setQuery('');
    }
  }, [value]);

  // Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleInputChange = async (e) => {
    const text = e.target.value;
    setQuery(text);
    setErrorMsg(null);

    if (!text || text.trim().length < 2) {
      setSuggestions([]);
      setShowDropdown(false);
      return;
    }

    setLoading(true);
    setShowDropdown(true);

    try {
      const results = await searchLocations(text);
      setSuggestions(results);
    } catch (err) {
      console.error('Location search error:', err);
      setErrorMsg('Failed to fetch location suggestions');
      setSuggestions([]);
    } finally {
      setLoading(false);
    }
  };

  const handleSelect = (location) => {
    setQuery(location.name || location.display_name);
    setSuggestions([]);
    setShowDropdown(false);
    onSelectLocation(location);
  };

  const handleClear = () => {
    setQuery('');
    setSuggestions([]);
    setShowDropdown(false);
    setErrorMsg(null);
    onClearLocation();
  };

  return (
    <div className={`relative space-y-1.5 ${showDropdown ? 'z-50' : 'z-10'}`} ref={dropdownRef}>
      <div className="flex items-center justify-between">
        <label className="text-[11px] font-mono font-bold uppercase text-slate-400 flex items-center space-x-1.5">
          <span>{label}</span>
          {value && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
        </label>

        {/* Choose on Map Toggle Button */}
        {onToggleMapSelect && (
          <button
            type="button"
            onClick={onToggleMapSelect}
            className={`px-2 py-0.5 rounded text-[10px] font-mono flex items-center space-x-1 border transition-all ${
              isMapSelectActive
                ? 'bg-rose-950/80 border-rose-500 text-rose-300 animate-pulse'
                : 'bg-slate-900 border-white/[0.08] text-slate-400 hover:text-white'
            }`}
            title="Click to pick location directly by clicking on the map"
          >
            <Crosshair className="w-3 h-3" />
            <span>{isMapSelectActive ? 'Click Map Now' : 'Choose on Map'}</span>
          </button>
        )}
      </div>

      {/* Input Box */}
      <div className="relative flex items-center">
        <div className="absolute left-3 text-slate-400 pointer-events-none">
          {loading ? (
            <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
          ) : (
            <Search className="w-4 h-4" />
          )}
        </div>

        <input
          type="text"
          value={query}
          onChange={handleInputChange}
          onFocus={() => query.trim().length >= 2 && setShowDropdown(true)}
          placeholder={placeholder || 'Type location name or address...'}
          className={`w-full bg-slate-950/80 border rounded-xl pl-9 pr-8 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none transition-all ${
            value ? 'border-emerald-500/50 bg-slate-950/90' : 'border-white/[0.08] focus:border-cyan-500'
          }`}
        />

        {query && (
          <button
            type="button"
            onClick={handleClear}
            className="absolute right-2.5 p-1 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.08] transition"
            title="Clear location"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Selected Location Full Address Subtitle */}
      {value && (
        <div className="text-[11px] text-emerald-400 font-mono flex items-center space-x-1 truncate pl-1">
          <MapPin className="w-3 h-3 shrink-0" />
          <span className="truncate">{value.display_name}</span>
        </div>
      )}

      {/* Autocomplete Dropdown */}
      {showDropdown && (
        <div className="absolute left-0 right-0 top-full mt-1 z-50 bg-slate-900 border border-white/[0.1] rounded-xl shadow-2xl overflow-hidden max-h-60 overflow-y-auto divide-y divide-white/[0.06] backdrop-blur-xl">
          {loading && suggestions.length === 0 && (
            <div className="p-4 text-xs font-mono text-cyan-400 flex items-center space-x-2 justify-center">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Searching Geocoding API...</span>
            </div>
          )}

          {!loading && suggestions.length === 0 && (
            <div className="p-4 text-xs font-mono text-slate-400 text-center">
              No matching locations found for "{query}".
            </div>
          )}

          {errorMsg && (
            <div className="p-3 text-xs text-rose-400 flex items-center space-x-2 bg-rose-950/40">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {suggestions.map((item, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => handleSelect(item)}
              className="w-full text-left p-3 hover:bg-white/[0.06] transition flex items-start space-x-2.5 group"
            >
              <MapPin className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5 group-hover:scale-110 transition-transform" />
              <div className="space-y-0.5 overflow-hidden">
                <div className="text-xs font-bold text-white truncate">{item.name}</div>
                <div className="text-[11px] text-slate-400 truncate">{item.display_name}</div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

