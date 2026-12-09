import React from "react";
import { MapPin } from "lucide-react";

export const PRESET_LOCATIONS = [
  { name: "Science Library Atrium", lat: 37.8719, lng: -122.2585 },
  { name: "Engineering Quad Walkway", lat: 37.8741, lng: -122.2591 },
  { name: "Central Metro Station", lat: 37.8698, lng: -122.2675 },
  { name: "Student Union Cafe", lat: 37.8691, lng: -122.2598 },
  { name: "Recreational Sports Center", lat: 37.8685, lng: -122.2624 },
  { name: "Main Auditorium Plaza", lat: 37.8710, lng: -122.2610 },
  { name: "Botanical Conservatory", lat: 37.8755, lng: -122.2440 },
];

export default function LocationPicker({ locationName, latitude, longitude, onChange }) {
  const selectPreset = (preset) => {
    onChange({
      location_name: preset.name,
      latitude: preset.lat,
      longitude: preset.lng,
    });
  };

  return (
    <div className="space-y-3">
      <div>
        <label className="block text-sm font-semibold text-slate-800 mb-1.5">
          Location Name <span className="text-rose-500">*</span>
        </label>
        <div className="relative">
          <MapPin className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
          <input
            type="text"
            required
            value={locationName}
            onChange={(e) => onChange({ location_name: e.target.value, latitude, longitude })}
            placeholder="e.g., Science Library 2nd Floor"
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>
      </div>

      <div>
        <div className="text-xs font-medium text-slate-500 mb-1.5">Quick Campus &amp; Transit Geo-Presets (sets coordinates):</div>
        <div className="flex flex-wrap gap-1.5">
          {PRESET_LOCATIONS.map((p) => (
            <button
              key={p.name}
              type="button"
              onClick={() => selectPreset(p)}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition ${
                locationName === p.name
                  ? "bg-indigo-50 border-indigo-300 text-[#4338CA]"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              {p.name}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">Latitude</label>
          <input
            type="number"
            step="0.0001"
            required
            value={latitude}
            onChange={(e) => onChange({ location_name: locationName, latitude: parseFloat(e.target.value) || 0, longitude })}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">Longitude</label>
          <input
            type="number"
            step="0.0001"
            required
            value={longitude}
            onChange={(e) => onChange({ location_name: locationName, latitude, longitude: parseFloat(e.target.value) || 0 })}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
          />
        </div>
      </div>
    </div>
  );
}
