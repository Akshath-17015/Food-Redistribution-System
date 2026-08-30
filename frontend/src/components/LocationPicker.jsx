import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Search, MapPin, Navigation, CheckCircle2, Loader2, X, Key, Building2, Hospital, Store, Map as MapIcon, ExternalLink } from 'lucide-react';

// Custom pin marker icon for Leaflet fallback
const createCustomIcon = (type = 'default') => {
  let bgColor = 'linear-gradient(135deg, #ec4899, #4f46e5)';
  if (type === 'hospital') bgColor = 'linear-gradient(135deg, #ef4444, #b91c1c)';
  if (type === 'restaurant') bgColor = 'linear-gradient(135deg, #f59e0b, #d97706)';

  return L.divIcon({
    className: 'custom-pin-marker',
    html: `
      <div style="
        background: ${bgColor};
        width: 36px;
        height: 36px;
        border-radius: 50% 50% 50% 0;
        transform: rotate(-45deg);
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4);
        border: 2px solid #ffffff;
      ">
        <div style="
          width: 12px;
          height: 12px;
          background: #ffffff;
          border-radius: 50%;
        "></div>
      </div>
    `,
    iconSize: [36, 36],
    iconAnchor: [18, 36],
    popupAnchor: [0, -36]
  });
};

export default function LocationPicker({ onLocationSelect, defaultLat = 28.6139, defaultLon = 77.2090 }) {
  // Google Maps state & refs
  const googleMapRef = useRef(null);
  const googleMapInstanceRef = useRef(null);
  const googleMarkerInstanceRef = useRef(null);
  
  // Leaflet map state & refs
  const leafletMapRef = useRef(null);
  const leafletMapInstanceRef = useRef(null);
  const leafletMarkerInstanceRef = useRef(null);

  // User configured Google API key or from env
  const envKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || '';
  const [googleApiKey, setGoogleApiKey] = useState(localStorage.getItem('google_maps_api_key') || envKey);
  const [showKeyInput, setShowKeyInput] = useState(false);
  const [isGoogleLoaded, setIsGoogleLoaded] = useState(false);
  const [googleLoadError, setGoogleLoadError] = useState('');

  // Location state
  const [selectedCoords, setSelectedCoords] = useState({ lat: defaultLat, lon: defaultLon });
  const [addressName, setAddressName] = useState('');
  const [placeType, setPlaceType] = useState('Location');
  const [searchQuery, setSearchQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [searching, setSearching] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [locating, setLocating] = useState(false);

  // Load Google Maps script when API key is provided
  useEffect(() => {
    if (!googleApiKey) {
      setIsGoogleLoaded(false);
      return;
    }

    // Check if script is already present
    if (window.google && window.google.maps) {
      setIsGoogleLoaded(true);
      return;
    }

    const scriptId = 'google-maps-js-script';
    let script = document.getElementById(scriptId);

    if (!script) {
      script = document.createElement('script');
      script.id = scriptId;
      script.src = `https://maps.googleapis.com/maps/api/js?key=${googleApiKey}&libraries=places`;
      script.async = true;
      script.defer = true;

      script.onload = () => {
        setIsGoogleLoaded(true);
        setGoogleLoadError('');
      };

      script.onerror = () => {
        setGoogleLoadError('Failed to load Google Maps JS API. Please check your API key.');
        setIsGoogleLoaded(false);
      };

      document.head.appendChild(script);
    } else {
      script.onload = () => setIsGoogleLoaded(true);
    }
  }, [googleApiKey]);

  // Save API key
  const handleSaveApiKey = (key) => {
    const trimmed = key.trim();
    setGoogleApiKey(trimmed);
    localStorage.setItem('google_maps_api_key', trimmed);
    setShowKeyInput(false);
  };

  // 1. Initialize Google Map if loaded
  useEffect(() => {
    if (!isGoogleLoaded || !googleMapRef.current) return;

    try {
      const mapOptions = {
        center: { lat: selectedCoords.lat, lng: selectedCoords.lon },
        zoom: 15,
        mapTypeControl: true,
        streetViewControl: false,
        fullscreenControl: false
      };

      const map = new window.google.maps.Map(googleMapRef.current, mapOptions);
      googleMapInstanceRef.current = map;

      const marker = new window.google.maps.Marker({
        position: { lat: selectedCoords.lat, lng: selectedCoords.lon },
        map: map,
        draggable: true,
        title: 'Selected Location'
      });
      googleMarkerInstanceRef.current = marker;

      // Handle map click
      map.addListener('click', (e) => {
        const lat = e.latLng.lat();
        const lng = e.latLng.lng();
        updateLocationGoogle(lat, lng, false);
      });

      // Handle marker drag
      marker.addListener('dragend', (e) => {
        const lat = e.latLng.lat();
        const lng = e.latLng.lng();
        updateLocationGoogle(lat, lng, false);
      });

      // Reverse geocode initial
      reverseGeocodeGoogle(selectedCoords.lat, selectedCoords.lon);
    } catch (err) {
      console.error("Google Map init error:", err);
    }
  }, [isGoogleLoaded]);

  // Update Google map & position
  const updateLocationGoogle = (lat, lon, panMap = true) => {
    const fixedLat = parseFloat(lat.toFixed(6));
    const fixedLon = parseFloat(lon.toFixed(6));
    setSelectedCoords({ lat: fixedLat, lon: fixedLon });

    if (googleMarkerInstanceRef.current) {
      googleMarkerInstanceRef.current.setPosition({ lat: fixedLat, lng: fixedLon });
    }
    if (panMap && googleMapInstanceRef.current) {
      googleMapInstanceRef.current.panTo({ lat: fixedLat, lng: fixedLon });
    }

    reverseGeocodeGoogle(fixedLat, fixedLon);
  };

  // Google Reverse Geocoding
  const reverseGeocodeGoogle = (lat, lon) => {
    if (!window.google || !window.google.maps) return;

    const geocoder = new window.google.maps.Geocoder();
    geocoder.geocode({ location: { lat, lng: lon } }, (results, status) => {
      if (status === 'OK' && results[0]) {
        const formatted = results[0].formatted_address;
        setAddressName(formatted);
        onLocationSelect(lat, lon, formatted);
      } else {
        const fallback = `Lat: ${lat.toFixed(4)}, Lon: ${lon.toFixed(4)}`;
        setAddressName(fallback);
        onLocationSelect(lat, lon, fallback);
      }
    });
  };

  // 2. Initialize Leaflet Map (when Google Maps is not loaded)
  useEffect(() => {
    if (isGoogleLoaded) return; // Skip if Google maps is active
    if (!leafletMapRef.current || leafletMapInstanceRef.current) return;

    const map = L.map(leafletMapRef.current, {
      center: [defaultLat, defaultLon],
      zoom: 14,
      zoomControl: true
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    const customIcon = createCustomIcon();
    const marker = L.marker([defaultLat, defaultLon], {
      draggable: true,
      icon: customIcon
    }).addTo(map);

    leafletMapInstanceRef.current = map;
    leafletMarkerInstanceRef.current = marker;

    map.on('click', (e) => {
      const { lat, lng } = e.latlng;
      updateLocationLeaflet(lat, lng, true);
    });

    marker.on('dragend', () => {
      const position = marker.getLatLng();
      updateLocationLeaflet(position.lat, position.lng, false);
    });

    reverseGeocodeLeaflet(defaultLat, defaultLon);

    return () => {
      if (leafletMapInstanceRef.current) {
        leafletMapInstanceRef.current.remove();
        leafletMapInstanceRef.current = null;
      }
    };
  }, [isGoogleLoaded]);

  const updateLocationLeaflet = (lat, lon, panMap = true) => {
    const fixedLat = parseFloat(lat.toFixed(6));
    const fixedLon = parseFloat(lon.toFixed(6));
    setSelectedCoords({ lat: fixedLat, lon: fixedLon });

    if (leafletMarkerInstanceRef.current) {
      leafletMarkerInstanceRef.current.setLatLng([fixedLat, fixedLon]);
    }
    if (panMap && leafletMapInstanceRef.current) {
      leafletMapInstanceRef.current.panTo([fixedLat, fixedLon]);
    }

    reverseGeocodeLeaflet(fixedLat, fixedLon);
  };

  const reverseGeocodeLeaflet = async (lat, lon) => {
    try {
      // 1. Photon Reverse
      const res = await fetch(`https://photon.komoot.io/reverse?lat=${lat}&lon=${lon}`);
      if (res.ok) {
        const data = await res.json();
        if (data.features && data.features.length > 0) {
          const p = data.features[0].properties;
          const name = [p.name, p.street || p.suburb, p.city || p.district, p.state].filter(Boolean).join(', ');
          if (name) {
            setAddressName(name);
            onLocationSelect(lat, lon, name);
            return;
          }
        }
      }

      // 2. Nominatim Reverse
      const nomRes = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}`);
      if (nomRes.ok) {
        const nomData = await nomRes.json();
        const nomName = nomData.display_name || `${lat}, ${lon}`;
        setAddressName(nomName);
        onLocationSelect(lat, lon, nomName);
        return;
      }

      const fallbackName = `Lat: ${lat.toFixed(4)}, Lon: ${lon.toFixed(4)}`;
      setAddressName(fallbackName);
      onLocationSelect(lat, lon, fallbackName);
    } catch (err) {
      const fallbackName = `Lat: ${lat.toFixed(4)}, Lon: ${lon.toFixed(4)}`;
      setAddressName(fallbackName);
      onLocationSelect(lat, lon, fallbackName);
    }
  };

  // High-performance place & establishment search (Google Places API + Nominatim/Photon POI search)
  useEffect(() => {
    const q = searchQuery.trim();
    if (!q || q.length < 2) {
      setSuggestions([]);
      setShowSuggestions(false);
      return;
    }

    const timer = setTimeout(async () => {
      setSearching(true);
      try {
        let results = [];

        // A) If Google Places Autocomplete is active
        if (isGoogleLoaded && window.google && window.google.maps && window.google.maps.places) {
          const service = new window.google.maps.places.AutocompleteService();
          const currentCenter = selectedCoords;

          service.getPlacePredictions(
            {
              input: q,
              locationBias: new window.google.maps.LatLng(currentCenter.lat, currentCenter.lon),
              radius: 50000
            },
            (predictions, status) => {
              if (status === window.google.maps.places.PlacesServiceStatus.OK && predictions) {
                const gResults = predictions.map(p => ({
                  display_name: p.description,
                  main_text: p.structured_formatting?.main_text || p.description,
                  secondary_text: p.structured_formatting?.secondary_text || '',
                  place_id: p.place_id,
                  type: p.types?.includes('hospital') ? 'hospital' : p.types?.includes('restaurant') || p.types?.includes('food') ? 'restaurant' : 'establishment',
                  source: 'google'
                }));
                setSuggestions(gResults);
                setShowSuggestions(gResults.length > 0);
                setSearching(false);
              } else {
                fetchFallbackPOIs(q);
              }
            }
          );
          return;
        }

        // B) Standard / Fallback POI Search (Photon + Nominatim structured for hospitals, restaurants, shops, landmarks)
        await fetchFallbackPOIs(q);
      } catch (err) {
        console.error("Place search error:", err);
        setSearching(false);
      }
    }, 250);

    return () => clearTimeout(timer);
  }, [searchQuery, isGoogleLoaded]);

  const fetchFallbackPOIs = async (q) => {
    try {
      let results = [];

      // 1. Photon API - Great for named establishments (Hospitals, Shops, Restaurants)
      const photonUrl = `https://photon.komoot.io/api/?q=${encodeURIComponent(q)}&lat=${selectedCoords.lat}&lon=${selectedCoords.lon}&limit=10`;
      const photonRes = await fetch(photonUrl);

      if (photonRes.ok) {
        const data = await photonRes.json();
        if (data.features && data.features.length > 0) {
          results = data.features.map(f => {
            const p = f.properties;
            const title = p.name || p.street || q;
            const subtitle = [p.street || p.suburb, p.city || p.district, p.state, p.country].filter(Boolean).join(', ');
            
            let category = 'establishment';
            if (p.osm_key === 'amenity' && (p.osm_value === 'hospital' || p.osm_value === 'clinic')) category = 'hospital';
            if (p.osm_key === 'amenity' && (p.osm_value === 'restaurant' || p.osm_value === 'fast_food' || p.osm_value === 'cafe')) category = 'restaurant';
            
            return {
              display_name: title + (subtitle ? `, ${subtitle}` : ''),
              main_text: title,
              secondary_text: subtitle,
              lat: f.geometry.coordinates[1],
              lon: f.geometry.coordinates[0],
              type: category,
              source: 'osm'
            };
          });
        }
      }

      // 2. Nominatim Search for POIs
      if (results.length < 5) {
        const nomUrl = `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(q)}&limit=8&addressdetails=1&extratags=1`;
        const nomRes = await fetch(nomUrl);
        if (nomRes.ok) {
          const nomData = await nomRes.json();
          const nomResults = nomData.map(item => {
            const parts = item.display_name.split(',');
            const main = parts[0];
            const secondary = parts.slice(1).join(',').trim();
            const isHospital = item.type === 'hospital' || item.category === 'healthcare' || main.toLowerCase().includes('hospital');
            const isRest = item.type === 'restaurant' || item.category === 'amenity' || main.toLowerCase().includes('restaurant');
            
            return {
              display_name: item.display_name,
              main_text: main,
              secondary_text: secondary,
              lat: parseFloat(item.lat),
              lon: parseFloat(item.lon),
              type: isHospital ? 'hospital' : isRest ? 'restaurant' : 'establishment',
              source: 'nominatim'
            };
          });

          // Deduplicate
          for (const nr of nomResults) {
            if (!results.some(r => Math.abs(r.lat - nr.lat) < 0.0001 && Math.abs(r.lon - nr.lon) < 0.0001)) {
              results.push(nr);
            }
          }
        }
      }

      setSuggestions(results);
      setShowSuggestions(results.length > 0);
    } catch (err) {
      console.error("Fallback POI search error:", err);
    } finally {
      setSearching(false);
    }
  };

  // Handle selecting a place suggestion
  const handleSelectSuggestion = (place) => {
    setShowSuggestions(false);
    setSearchQuery(place.display_name);

    if (place.source === 'google' && place.place_id && window.google && window.google.maps) {
      // Fetch details using Google Geocoder or PlacesService
      const geocoder = new window.google.maps.Geocoder();
      geocoder.geocode({ placeId: place.place_id }, (results, status) => {
        if (status === 'OK' && results[0]) {
          const loc = results[0].geometry.location;
          const lat = loc.lat();
          const lon = loc.lng();
          const formatted = results[0].formatted_address;
          setAddressName(formatted);
          updateLocationGoogle(lat, lon, true);
          onLocationSelect(lat, lon, formatted);
        }
      });
      return;
    }

    // Direct Lat/Lon selection (Osm/Nominatim/Photon)
    const lat = parseFloat(place.lat);
    const lon = parseFloat(place.lon);
    const name = place.display_name;

    setAddressName(name);

    if (isGoogleLoaded) {
      updateLocationGoogle(lat, lon, true);
    } else {
      updateLocationLeaflet(lat, lon, true);
      if (leafletMapInstanceRef.current) {
        leafletMapInstanceRef.current.setView([lat, lon], 16);
      }
    }

    onLocationSelect(lat, lon, name);
  };

  const handleDetectGPS = () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by your browser.");
      return;
    }

    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude } = position.coords;
        if (isGoogleLoaded) {
          updateLocationGoogle(latitude, longitude, true);
        } else {
          updateLocationLeaflet(latitude, longitude, true);
          if (leafletMapInstanceRef.current) {
            leafletMapInstanceRef.current.setView([latitude, longitude], 16);
          }
        }
        setLocating(false);
      },
      (error) => {
        console.error("GPS detection error:", error);
        alert("Unable to retrieve location. Click anywhere on the map to drop a pin.");
        setLocating(false);
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  const renderTypeIcon = (type) => {
    if (type === 'hospital') return <Hospital size={16} style={{ color: '#ef4444', flexShrink: 0 }} />;
    if (type === 'restaurant') return <Store size={16} style={{ color: '#f59e0b', flexShrink: 0 }} />;
    return <Building2 size={16} style={{ color: 'var(--primary)', flexShrink: 0 }} />;
  };

  return (
    <div style={{ marginBottom: '1.2rem' }}>
      
      {/* Top Header & Google Maps Status Control */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
        <label style={{ color: 'var(--text-muted)', fontSize: '0.85rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
          <MapPin size={16} style={{ color: 'var(--primary)' }} /> Search Place, Hospital, Store or Pick on Map
        </label>
        
        <button
          type="button"
          onClick={() => setShowKeyInput(!showKeyInput)}
          style={{
            background: isGoogleLoaded ? 'rgba(16, 185, 129, 0.15)' : 'rgba(255, 255, 255, 0.08)',
            border: `1px solid ${isGoogleLoaded ? 'rgba(16, 185, 129, 0.4)' : 'rgba(255, 255, 255, 0.15)'}`,
            color: isGoogleLoaded ? '#10b981' : 'var(--text-muted)',
            padding: '3px 8px',
            borderRadius: '6px',
            fontSize: '0.72rem',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '4px'
          }}
        >
          <Key size={12} /> {isGoogleLoaded ? 'Google Maps Active' : 'Add Google Maps Key'}
        </button>
      </div>

      {/* Optional Google API Key Configuration Panel */}
      {showKeyInput && (
        <div style={{
          background: 'rgba(15, 23, 42, 0.95)',
          padding: '12px',
          borderRadius: '8px',
          border: '1px solid rgba(79, 70, 229, 0.4)',
          marginBottom: '0.8rem',
          fontSize: '0.82rem'
        }}>
          <p style={{ margin: '0 0 6px 0', color: 'var(--text-muted)' }}>
            Enter your Google Maps JavaScript & Places API Key to enable official Google Maps rendering:
          </p>
          <div style={{ display: 'flex', gap: '6px' }}>
            <input
              type="password"
              placeholder="AIzaSy..."
              className="input-field"
              defaultValue={googleApiKey}
              onKeyDown={(e) => { if (e.key === 'Enter') handleSaveApiKey(e.target.value); }}
              style={{ margin: 0, padding: '6px 10px', fontSize: '0.8rem' }}
            />
            <button
              type="button"
              className="btn btn-primary"
              onClick={(e) => {
                const input = e.currentTarget.previousElementSibling;
                handleSaveApiKey(input.value);
              }}
              style={{ padding: '6px 14px', fontSize: '0.8rem', whiteSpace: 'nowrap' }}
            >
              Apply Key
            </button>
          </div>
          {googleLoadError && (
            <p style={{ color: 'var(--danger)', margin: '6px 0 0 0', fontSize: '0.75rem' }}>{googleLoadError}</p>
          )}
        </div>
      )}

      {/* Address Search Input */}
      <div style={{ position: 'relative', marginBottom: '0.8rem' }}>
        <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
          <Search size={18} style={{ position: 'absolute', left: '12px', color: 'var(--primary)' }} />
          <input
            type="text"
            placeholder="Type place name (e.g. Manipal Hospital, Spice Garden, Connaught Place)"
            className="input-field"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
            style={{ paddingLeft: '38px', paddingRight: searchQuery ? '38px' : '16px', marginBottom: 0 }}
          />
          {searching ? (
            <Loader2 size={18} className="spin-loader" style={{ position: 'absolute', right: '12px', color: 'var(--primary)' }} />
          ) : searchQuery ? (
            <X 
              size={18} 
              style={{ position: 'absolute', right: '12px', color: 'var(--text-muted)', cursor: 'pointer' }}
              onClick={() => { setSearchQuery(''); setSuggestions([]); setShowSuggestions(false); }}
            />
          ) : null}
        </div>

        {/* Autocomplete Suggestions List */}
        {showSuggestions && suggestions.length > 0 && (
          <div style={{
            position: 'absolute',
            top: '105%',
            left: 0,
            right: 0,
            zIndex: 1000,
            background: 'rgba(15, 23, 42, 0.98)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
            borderRadius: '10px',
            boxShadow: '0 12px 40px rgba(0,0,0,0.8)',
            maxHeight: '260px',
            overflowY: 'auto'
          }}>
            {suggestions.map((item, i) => (
              <div
                key={i}
                onClick={() => handleSelectSuggestion(item)}
                style={{
                  padding: '12px 14px',
                  cursor: 'pointer',
                  borderBottom: i < suggestions.length - 1 ? '1px solid rgba(255,255,255,0.06)' : 'none',
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '12px',
                  fontSize: '0.88rem',
                  transition: 'background 0.15s ease'
                }}
                onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(79, 70, 229, 0.25)'}
                onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
              >
                {renderTypeIcon(item.type)}
                <div style={{ overflow: 'hidden', flex: 1 }}>
                  <div style={{ color: '#ffffff', fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {item.main_text}
                  </div>
                  {item.secondary_text && (
                    <div style={{ color: 'var(--text-muted)', fontSize: '0.78rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', marginTop: '2px' }}>
                      {item.secondary_text}
                    </div>
                  )}
                </div>
                {item.source === 'google' && (
                  <span style={{ fontSize: '0.65rem', background: 'rgba(59, 130, 246, 0.2)', color: '#60a5fa', padding: '2px 6px', borderRadius: '4px', alignSelf: 'center' }}>
                    Google
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Map Action Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          💡 Click map or drag marker to set exact location.
        </span>
        <button
          type="button"
          onClick={handleDetectGPS}
          disabled={locating}
          style={{
            background: 'rgba(79, 70, 229, 0.15)',
            border: '1px solid var(--primary)',
            color: 'var(--primary)',
            padding: '4px 10px',
            borderRadius: '6px',
            fontSize: '0.75rem',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '4px'
          }}
        >
          <Navigation size={12} /> {locating ? 'Detecting...' : 'Use My GPS'}
        </button>
      </div>

      {/* Map Display: Google Maps or Leaflet Fallback */}
      {isGoogleLoaded ? (
        <div
          ref={googleMapRef}
          style={{
            width: '100%',
            height: '250px',
            borderRadius: '12px',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            overflow: 'hidden',
            boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)'
          }}
        />
      ) : (
        <div
          ref={leafletMapRef}
          style={{
            width: '100%',
            height: '250px',
            borderRadius: '12px',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            overflow: 'hidden',
            boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)',
            zIndex: 1
          }}
        />
      )}

      {/* Address & Coordinates Status Badge */}
      <div style={{
        marginTop: '0.6rem',
        padding: '10px 14px',
        background: 'rgba(16, 185, 129, 0.12)',
        border: '1px solid rgba(16, 185, 129, 0.4)',
        borderRadius: '8px',
        fontSize: '0.85rem',
        color: 'var(--success)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '10px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden' }}>
          <CheckCircle2 size={18} style={{ flexShrink: 0 }} />
          <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', fontWeight: 600 }}>
            {addressName || 'Pin Dropped'}
          </span>
        </div>
        <span style={{ fontFamily: 'monospace', fontWeight: 700, flexShrink: 0, color: 'var(--text-muted)', fontSize: '0.8rem' }}>
          [{selectedCoords.lat.toFixed(4)}, {selectedCoords.lon.toFixed(4)}]
        </span>
      </div>

    </div>
  );
}
