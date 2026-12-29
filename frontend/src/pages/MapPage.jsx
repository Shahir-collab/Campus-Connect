import React, { useEffect, useState } from 'react';
import L from 'leaflet';
import { Circle, MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet';
import {
  Bookmark, Bus, Coffee, ExternalLink, Flag, Layers,
  MapPin, Navigation, Search, ShieldCheck, Star, Tag, Utensils, X,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import ReportModal from '../components/ReportModal';
import cucekMain from '../assets/cucek-main.jpg';
import cucekCanteen from '../assets/cucek-canteen.jpg';
import cucekLab from '../assets/cucek-lab.jpg';
import valiyapallyImg from '../assets/kuttanad/valiyapally-church.jpg';
import backwatersImg from '../assets/kuttanad/pamba-backwaters.jpg';
import boatRaceImg from '../assets/kuttanad/pulincunnu-boat-race.jpg';

const PLACE_IMAGES = {
  "St. Mary's Forane Church (Valiyapally)": valiyapallyImg,
  'Pamba River & Pulincunnu Backwaters': backwatersImg,
  'Vattakkayal (Kayalpuram)': backwatersImg,
  'Pulincunnu Snake Boat Race (Rajiv Gandhi Trophy)': boatRaceImg,
  'Pamba River Boat Race Pavilion & Jetty Park': boatRaceImg,
};

// Fix Leaflet default icon assets cleanly
const markerIcon = L.divIcon({
  className: 'cc-map-pin',
  html: '<div style="width:18px;height:18px;border-radius:50%;background:#10b981;border:3px solid #040705;box-shadow:0 0 12px rgba(52,211,153,0.9);"></div>',
  iconSize: [18, 18],
  iconAnchor: [9, 9],
});

const facilityIcon = L.divIcon({
  className: 'cc-fac-pin',
  html: '<div style="width:16px;height:16px;border-radius:4px;background:#d4a853;border:2px solid #040705;box-shadow:0 0 10px rgba(212,168,83,0.75);"></div>',
  iconSize: [16, 16],
  iconAnchor: [8, 8],
});

function MapFlyController({ target }) {
  const map = useMap();
  useEffect(() => {
    if (target) {
      map.flyTo([Number(target.latitude), Number(target.longitude)], 17, { duration: 0.7 });
    }
  }, [target, map]);
  return null;
}

const CATEGORIES = [
  { id: 'all', label: 'All' },
  { id: 'facility', label: 'Campus Blocks' },
  { id: 'food', label: 'Food & Mess' },
  { id: 'cafe', label: 'Cafes' },
  { id: 'stationery', label: 'Stationery' },
  { id: 'groceries', label: 'Groceries' },
  { id: 'health', label: 'Health' },
  { id: 'recreation', label: 'Attractions' },
];

export default function MapPage() {
  const { user, isSaved, toggleSave, showToast } = useAuth();
  const [data, setData] = useState(null);
  const [mapMode, setMapMode] = useState('osm'); // osm | blueprint
  const [catFilter, setCatFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [focusTarget, setFocusTarget] = useState(null);
  const [selectedPlace, setSelectedPlace] = useState(null);
  const [placeReviews, setPlaceReviews] = useState([]);
  const [revForm, setRevForm] = useState({ rating: 5, comment: '' });
  const [reportTarget, setReportTarget] = useState(null);

  useEffect(() => {
    api.get('/maps/nearby/?radius=5', { auth: false })
      .then(setData)
      .catch((err) => showToast(err.message));
  }, [showToast]);

  const openPlaceProfile = async (place) => {
    setSelectedPlace(place);
    setFocusTarget(place);
    try {
      const [detail, revs] = await Promise.all([
        api.get(`/maps/businesses/${place.id}/`, { auth: false }),
        api.get(`/maps/businesses/${place.id}/reviews/`, { auth: false }),
      ]);
      setSelectedPlace(detail);
      setPlaceReviews(revs?.results || revs || []);
    } catch {
      // ignore
    }
  };

  const submitPlaceReview = async (e) => {
    e.preventDefault();
    if (!user) return showToast('Sign in to rate and review places.');
    try {
      await api.post(`/maps/businesses/${selectedPlace.id}/reviews/`, revForm);
      showToast('Place review submitted!');
      setRevForm({ rating: 5, comment: '' });
      openPlaceProfile(selectedPlace);
    } catch (err) {
      showToast(err.message);
    }
  };

  const campusCenter = [data?.campus?.latitude || 9.46081, data?.campus?.longitude || 76.438];
  const facilities = data?.facilities || [];
  const businesses = data?.businesses || [];

  const filteredDirectory = [
    ...(catFilter === 'all' || catFilter === 'facility'
      ? facilities.map((f) => ({ ...f, kind: 'facility', categoryLabel: f.facility_type }))
      : []),
    ...(catFilter !== 'facility'
      ? businesses
          .filter((b) => catFilter === 'all' || b.category === catFilter)
          .map((b) => ({ ...b, kind: 'place', categoryLabel: b.category }))
      : []),
  ].filter((entry) =>
    !search.trim() ||
    `${entry.name} ${entry.description} ${entry.address || ''}`.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="container" style={{ paddingTop: 26, display: 'flex', flexDirection: 'column', gap: 24 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <span className="badge">CUCEK Pulincunnu • 5 km Radius</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '8px 0 4px' }}>
            Campus Map & Local Discovery
          </h1>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
            Interactive Pulincunnu street & backwater map, indoor CUCEK blocks, student offers, static bus/ferry schedules, and canteen menu.
          </p>
        </div>
        <div className="pill-row">
          <button type="button" className={`pill-btn ${mapMode === 'osm' ? 'active' : ''}`} onClick={() => setMapMode('osm')}>
            <Navigation size={14} style={{ verticalAlign: 'middle' }} /> Live Interactive Map
          </button>
          <button type="button" className={`pill-btn ${mapMode === 'blueprint' ? 'active' : ''}`} onClick={() => setMapMode('blueprint')}>
            <Layers size={14} style={{ verticalAlign: 'middle' }} /> CUCEK Campus Layout
          </button>
        </div>
      </div>

      {/* OWU-Inspired Split Sidebar Directory + Interactive Map */}
      <div className="map-split-layout">
        <aside className="map-sidebar">
          <div style={{ padding: 14, borderBottom: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div className="search-input-box" style={{ borderRadius: 10 }}>
              <Search size={14} color="#34d399" />
              <input
                placeholder="Filter campus blocks or places..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <div className="pill-row" style={{ gap: 6 }}>
              {CATEGORIES.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  className={`pill-btn ${catFilter === c.id ? 'active' : ''}`}
                  style={{ padding: '4px 10px', fontSize: '0.73rem' }}
                  onClick={() => setCatFilter(c.id)}
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          <div className="map-sidebar-list">
            {filteredDirectory.map((item) => (
              <button
                key={`${item.kind}-${item.id}`}
                type="button"
                className={`map-sidebar-item ${focusTarget?.id === item.id && focusTarget?.kind === item.kind ? 'selected' : ''}`}
                onClick={() => (item.kind === 'place' ? openPlaceProfile(item) : setFocusTarget(item))}
              >
                <MapPin size={16} color={item.kind === 'facility' ? '#d4a853' : '#34d399'} style={{ flexShrink: 0, marginTop: 2 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 700, fontSize: '0.86rem' }}>{item.name}</div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                    {item.kind === 'facility' ? `${item.building} • ${item.hours}` : `${item.categoryLabel} • ${item.distance_km} km`}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </aside>

        <div style={{ position: 'relative', minHeight: 540 }}>
          {mapMode === 'osm' ? (
            <MapContainer center={campusCenter} zoom={15} style={{ height: '100%', minHeight: 540, width: '100%' }}>
              <TileLayer
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                attribution="&copy; OpenStreetMap contributors"
              />
              <Circle
                center={campusCenter}
                radius={5000}
                pathOptions={{ color: '#10b981', fillColor: '#10b981', fillOpacity: 0.06, weight: 1.5 }}
              />
              <MapFlyController target={focusTarget} />

              {facilities.map((f) => (
                <Marker key={`fac-${f.id}`} position={[Number(f.latitude), Number(f.longitude)]} icon={facilityIcon}>
                  <Popup>
                    <strong>{f.name}</strong>
                    <div>{f.building} ({f.floor})</div>
                    <div>{f.hours}</div>
                  </Popup>
                </Marker>
              ))}

              {businesses.map((b) => (
                <Marker key={`biz-${b.id}`} position={[Number(b.latitude), Number(b.longitude)]} icon={markerIcon}>
                  <Popup>
                    <strong>{b.name}</strong>
                    <div>{b.distance_km} km from CUCEK</div>
                    <div style={{ marginTop: 6, display: 'flex', gap: 6 }}>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => openPlaceProfile(b)}>
                        Profile
                      </button>
                      <a
                        href={`https://www.google.com/maps/dir/?api=1&destination=${b.latitude},${b.longitude}`}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-secondary btn-sm"
                      >
                        Directions
                      </a>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          ) : (
            <div style={{ position: 'relative', height: '100%', minHeight: 540, background: '#07110c', overflow: 'hidden' }}>
              <img
                src={cucekMain}
                alt="CUCEK Campus Grounds"
                style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', opacity: 0.25 }}
              />
              <div style={{ position: 'relative', zIndex: 2, padding: 20 }}>
                <span className="badge">CUCEK Campus Interactive Blueprint</span>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: 6 }}>
                  Click any campus facility pin below to inspect hours & floor details.
                </p>
              </div>
              {facilities.map((f) => (
                <button
                  key={`bp-${f.id}`}
                  type="button"
                  onClick={() => setFocusTarget(f)}
                  style={{
                    position: 'absolute',
                    left: `${f.map_x}%`,
                    top: `${f.map_y}%`,
                    transform: 'translate(-50%, -50%)',
                    zIndex: 4,
                    background: focusTarget?.id === f.id ? '#10b981' : '#09150f',
                    color: focusTarget?.id === f.id ? '#03120a' : '#eef6f1',
                    border: '1px solid #34d399',
                    borderRadius: 999,
                    padding: '6px 12px',
                    fontSize: '0.76rem',
                    fontWeight: 700,
                    cursor: 'pointer',
                    boxShadow: '0 8px 20px rgba(0,0,0,0.65)',
                  }}
                >
                  <MapPin size={12} style={{ verticalAlign: 'middle' }} /> {f.name.split('(')[0].trim()}
                </button>
              ))}
              {focusTarget && (
                <div
                  className="card"
                  style={{ position: 'absolute', bottom: 16, left: 16, right: 16, zIndex: 5, background: 'rgba(6,13,9,0.94)', display: 'flex', gap: 12, alignItems: 'center' }}
                >
                  {(focusTarget.facility_type === 'lab' || focusTarget.facility_type === 'canteen') && (
                    <img
                      src={focusTarget.facility_type === 'lab' ? cucekLab : cucekCanteen}
                      alt={focusTarget.name}
                      style={{ width: 88, height: 64, objectFit: 'cover', borderRadius: 8, flexShrink: 0 }}
                    />
                  )}
                  <div>
                    <strong>{focusTarget.name}</strong>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                      {focusTarget.description} • {focusTarget.hours || ''}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Bottom Discovery Grid: Student Offers, Static Transit Timetables, Canteen Menu */}
      <div className="grid-3">
        <div className="card">
          <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Tag size={17} color="#34d399" /> Student Offers Nearby
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {(data?.offers || []).map((of) => (
              <div key={of.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6 }}>
                  <strong style={{ fontSize: '0.88rem' }}>{of.title}</strong>
                  <span className="badge">{of.discount_badge}</span>
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--emerald-bright)', marginTop: 3 }}>{of.business_name}</div>
                <p style={{ margin: '4px 0 0', fontSize: '0.77rem', color: 'var(--text-secondary)' }}>{of.description}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Bus size={17} color="#34d399" /> Buses & Ferry Jetty
            </h3>
            <span className="badge badge-warn">Static (Not Live)</span>
          </div>
          <p style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: 0 }}>
            {data?.transit_feed_status?.notice}
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {(data?.bus_stops || []).map((stop) => (
              <div key={stop.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                <div style={{ fontWeight: 700, fontSize: '0.86rem' }}>{stop.name}</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                  Source: {stop.source} • Updated {new Date(stop.last_updated).toLocaleDateString()}
                </div>
                {(stop.schedules || []).map((sc) => (
                  <div key={sc.id} style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 5 }}>
                    <strong style={{ color: '#34d399' }}>{sc.route_number}</strong> → {sc.destination}: {(sc.arrival_times || []).join(', ')}
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Utensils size={17} color="#34d399" /> CUCEK Canteen Menu
          </h3>
          <img
            src={cucekCanteen}
            alt="CUCEK Student Canteen"
            style={{ width: '100%', height: 120, objectFit: 'cover', borderRadius: 10, marginBottom: 10 }}
          />
          {(data?.canteens || []).map((c) => (
            <div key={c.id} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                <Coffee size={13} style={{ verticalAlign: 'middle' }} /> {c.opening_hours?.mon_sat || '7:30 AM – 6:30 PM'}
              </div>
              {(c.menu_items || []).map((mi) => (
                <div key={mi.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '7px 10px', borderRadius: 8, background: '#08100b' }}>
                  <span style={{ fontSize: '0.84rem' }}>{mi.name} ({mi.category})</span>
                  <strong style={{ color: '#34d399', fontSize: '0.84rem' }}>₹{mi.price}</strong>
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* Place Profile Modal */}
      {selectedPlace && (
        <div className="modal-backdrop" onClick={() => setSelectedPlace(null)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <div className="pill-row" style={{ marginBottom: 6 }}>
                  {selectedPlace.is_verified && <span className="badge"><ShieldCheck size={12} /> Verified Place</span>}
                  <span className="badge badge-muted">{selectedPlace.distance_km} km from CUCEK</span>
                </div>
                <h2 style={{ margin: 0, fontFamily: 'var(--font-serif)' }}>{selectedPlace.name}</h2>
                <p style={{ margin: '4px 0 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{selectedPlace.address}</p>
              </div>
              <button type="button" onClick={() => setSelectedPlace(null)} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            {PLACE_IMAGES[selectedPlace.name] && (
              <img
                src={PLACE_IMAGES[selectedPlace.name]}
                alt={selectedPlace.name}
                style={{ width: '100%', height: 185, objectFit: 'cover', borderRadius: 12, marginTop: 12 }}
              />
            )}
            <p style={{ marginTop: 12 }}>{selectedPlace.description}</p>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 14 }}>
              Source: {selectedPlace.source} • Updated: {new Date(selectedPlace.last_updated).toLocaleDateString()} • Rating: {selectedPlace.average_rating ? `${selectedPlace.average_rating}★ (${selectedPlace.review_count})` : 'Unrated'}
            </div>

            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 16 }}>
              <a
                href={`https://www.google.com/maps/dir/?api=1&destination=${selectedPlace.latitude},${selectedPlace.longitude}`}
                target="_blank"
                rel="noreferrer"
                className="btn btn-primary btn-sm"
              >
                <ExternalLink size={14} /> Open Directions
              </a>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => toggleSave('place', selectedPlace.id)}>
                <Bookmark size={14} fill={isSaved('place', selectedPlace.id) ? '#34d399' : 'none'} /> Save Place
              </button>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReportTarget({ type: 'place', id: selectedPlace.id, label: selectedPlace.name })}>
                <Flag size={14} /> Report
              </button>
            </div>

            <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: 14 }}>
              <h4 style={{ margin: '0 0 10px' }}>Reviews ({placeReviews.length})</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 12 }}>
                {placeReviews.map((r) => (
                  <div key={r.id} style={{ padding: 10, borderRadius: 8, background: '#08100b' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem' }}>
                      <strong>{r.user_name}</strong>
                      <span style={{ color: '#fbbf24' }}><Star size={12} /> {r.rating}</span>
                    </div>
                    <p style={{ margin: '4px 0 0', fontSize: '0.83rem', color: 'var(--text-secondary)' }}>{r.comment}</p>
                  </div>
                ))}
              </div>
              {user && (
                <form onSubmit={submitPlaceReview} style={{ display: 'flex', gap: 8 }}>
                  <select className="select" style={{ width: 95 }} value={revForm.rating} onChange={(e) => setRevForm({ ...revForm, rating: Number(e.target.value) })}>
                    <option value={5}>5 ★</option>
                    <option value={4}>4 ★</option>
                    <option value={3}>3 ★</option>
                    <option value={2}>2 ★</option>
                    <option value={1}>1 ★</option>
                  </select>
                  <input className="input" required placeholder="Share your experience..." value={revForm.comment} onChange={(e) => setRevForm({ ...revForm, comment: e.target.value })} />
                  <button type="submit" className="btn btn-primary btn-sm">Post</button>
                </form>
              )}
            </div>
          </div>
        </div>
      )}

      <ReportModal target={reportTarget} onClose={() => setReportTarget(null)} />
    </div>
  );
}
