import React, { useCallback, useEffect, useState } from 'react';
import {
  Bookmark, Building2, CheckCircle2, Clock, Flag, GitCompare,
  MapPin, MessageSquare, ShieldCheck, Sparkles, Star, Users, Wrench, X,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import ReportModal from '../components/ReportModal';
import EmptyState from '../components/EmptyState';
import campusSide from '../assets/campus.jpg';
import cucekEntrance from '../assets/cucek-entrance.jpg';

const AMENITY_OPTIONS = ['WiFi', 'Mess', 'Home Mess', 'Laundry', 'Parking', 'Study Room', '24x7 Security', 'Power Backup'];

export default function HostelsPage() {
  const { user, isSaved, toggleSave, showToast } = useAuth();
  const [tab, setTab] = useState('browse'); // browse | enquiries | roommates | maintenance
  const [hostels, setHostels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    search: '',
    hostel_type: 'all',
    room_type: 'all',
    max_price: '12000',
    max_distance: '5',
    amenities: [],
    available_only: false,
    verified_only: false,
    sort: '',
  });

  const [compareIds, setCompareIds] = useState([]);
  const [compareData, setCompareData] = useState(null);
  const [selectedHostel, setSelectedHostel] = useState(null);
  const [hostelReviews, setHostelReviews] = useState([]);
  const [sentiment, setSentiment] = useState(null);
  const [platformCfg, setPlatformCfg] = useState(null);

  const [reviewForm, setReviewForm] = useState({ rating: 5, comment: '' });
  const [enquiryForm, setEnquiryForm] = useState({ message: '', preferred_room_type: 'shared', move_in_month: 'July 2027' });
  const [bookForm, setBookForm] = useState({ check_in_date: '2027-07-01', duration_months: 6 });

  const [myBookings, setMyBookings] = useState([]);
  const [myEnquiries, setMyEnquiries] = useState([]);
  const [roommates, setRoommates] = useState([]);
  const [roommateForm, setRoommateForm] = useState({
    preferred_hostel_type: 'mens', budget_max: 6500, preferred_area: 'Pulincunnu',
    study_habits: 'Quiet night study', bio: '', consent_visible: true,
  });
  const [maintenance, setMaintenance] = useState([]);
  const [maintForm, setMaintForm] = useState({ hostel: '', room_number: '', category: 'WiFi / Network', description: '' });
  const [reportTarget, setReportTarget] = useState(null);

  const loadHostels = useCallback(async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams();
      if (filters.search) qs.set('search', filters.search);
      if (filters.hostel_type !== 'all') qs.set('hostel_type', filters.hostel_type);
      if (filters.room_type !== 'all') qs.set('room_type', filters.room_type);
      if (filters.max_price) qs.set('max_price', filters.max_price);
      if (filters.max_distance) qs.set('max_distance', filters.max_distance);
      if (filters.amenities.length) qs.set('amenities', filters.amenities.join(','));
      if (filters.available_only) qs.set('available_only', 'true');
      if (filters.verified_only) qs.set('verified_only', 'true');
      if (filters.sort) qs.set('sort', filters.sort);

      const [res, cfg] = await Promise.all([
        api.get(`/hostels/?${qs.toString()}`, { auth: false }),
        api.get('/moderation/settings/', { auth: false }),
      ]);
      setHostels(res?.results || res || []);
      setPlatformCfg(cfg);
    } catch (err) {
      showToast(err.message);
    } finally {
      setLoading(false);
    }
  }, [filters, showToast]);

  useEffect(() => {
    loadHostels();
  }, [loadHostels]);

  const loadUserHostelTabs = useCallback(async () => {
    if (!user) return;
    try {
      const [bks, enqs, rms, maints] = await Promise.all([
        api.get('/hostels/my-bookings/'),
        api.get('/hostels/enquiries/'),
        api.get('/hostels/roommates/'),
        api.get('/hostels/maintenance/'),
      ]);
      setMyBookings(bks?.results || bks || []);
      setMyEnquiries(enqs || []);
      setRoommates(rms || []);
      setMaintenance(maints || []);
    } catch {
      // ignore
    }
  }, [user]);

  useEffect(() => {
    if (tab !== 'browse') loadUserHostelTabs();
  }, [tab, loadUserHostelTabs]);

  const openHostelDetail = async (h) => {
    setSelectedHostel(h);
    try {
      const [revs, sent] = await Promise.all([
        api.get(`/hostels/${h.id}/reviews/`, { auth: false }),
        api.get(`/recommendations/sentiment/?hostel_id=${h.id}`, { auth: false }),
      ]);
      setHostelReviews(revs?.results || revs || []);
      setSentiment(sent);
      if (user) {
        api.post('/recommendations/track/', { interaction_type: 'view', item_type: 'hostel', item_id: h.id }).catch(() => null);
      }
    } catch {
      // ignore
    }
  };

  const toggleCompare = (id) => {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 3) {
        showToast('You can compare up to 3 hostels side by side.');
        return prev;
      }
      return [...prev, id];
    });
  };

  const runCompare = async () => {
    try {
      const data = await api.get(`/hostels/compare/?ids=${compareIds.join(',')}`, { auth: false });
      setCompareData(data);
    } catch (err) {
      showToast(err.message);
    }
  };

  const saveCurrentSearch = async () => {
    if (!user) return showToast('Sign in to save searches.');
    try {
      await api.post('/saved-searches/', {
        name: `Hostels ≤ ₹${filters.max_price} (${filters.hostel_type})`,
        target_type: 'hostel',
        query: filters.search,
        filters,
        notify_on_match: true,
      });
      showToast('Search saved! You will get alerts on new matches.');
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    if (!user) return showToast('Sign in to submit a review.');
    try {
      await api.post(`/hostels/${selectedHostel.id}/reviews/`, reviewForm);
      showToast('Review posted!');
      setReviewForm({ rating: 5, comment: '' });
      openHostelDetail(selectedHostel);
      loadHostels();
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitEnquiry = async (e) => {
    e.preventDefault();
    if (!user) return showToast('Sign in to send an enquiry.');
    try {
      await api.post(`/hostels/${selectedHostel.id}/enquire/`, enquiryForm);
      showToast('Enquiry sent to hostel manager!');
      setEnquiryForm({ ...enquiryForm, message: '' });
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitBookingHold = async (e) => {
    e.preventDefault();
    if (!user) return showToast('Sign in to hold a room.');
    try {
      const res = await api.post('/hostels/book/', {
        hostel_id: selectedHostel.id,
        ...bookForm,
      });
      showToast(`Room hold #${res.booking_id} created! Expires in 30 mins.`);
      loadHostels();
      setSelectedHostel(null);
      setTab('enquiries');
    } catch (err) {
      showToast(err.message);
    }
  };

  const bookingAction = async (id, action) => {
    try {
      await api.post(`/hostels/bookings/${id}/${action}/`, {});
      showToast(`Booking ${action}ed.`);
      loadUserHostelTabs();
      loadHostels();
    } catch (err) {
      showToast(err.message);
    }
  };

  const saveRoommateProfile = async (e) => {
    e.preventDefault();
    try {
      await api.post('/hostels/roommates/', roommateForm);
      showToast('Roommate profile updated!');
      loadUserHostelTabs();
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitMaintenance = async (e) => {
    e.preventDefault();
    try {
      await api.post('/hostels/maintenance/', maintForm);
      showToast('Maintenance request logged.');
      setMaintForm({ hostel: '', room_number: '', category: 'WiFi / Network', description: '' });
      loadUserHostelTabs();
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 22 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <span className="badge">CUCEK Pulincunnu Stays</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '8px 0 4px' }}>Hostel Hub</h1>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.94rem' }}>
            Browse verified student hostels around Pulincunnu, compare up to 3 side-by-side, read sentiment-analyzed reviews, or send enquiries.
          </p>
        </div>
        <div className="pill-row">
          <button type="button" className={`pill-btn ${tab === 'browse' ? 'active' : ''}`} onClick={() => setTab('browse')}>
            <Building2 size={14} style={{ verticalAlign: 'middle' }} /> Browse Hostels
          </button>
          <button type="button" className={`pill-btn ${tab === 'enquiries' ? 'active' : ''}`} onClick={() => setTab('enquiries')}>
            <Clock size={14} style={{ verticalAlign: 'middle' }} /> My Holds & Enquiries
          </button>
          <button type="button" className={`pill-btn ${tab === 'roommates' ? 'active' : ''}`} onClick={() => setTab('roommates')}>
            <Users size={14} style={{ verticalAlign: 'middle' }} /> Roommate Finder
          </button>
          <button type="button" className={`pill-btn ${tab === 'maintenance' ? 'active' : ''}`} onClick={() => setTab('maintenance')}>
            <Wrench size={14} style={{ verticalAlign: 'middle' }} /> Maintenance
          </button>
        </div>
      </div>

      {tab === 'browse' && (
        <>
          {/* Filter Panel */}
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div className="grid-4" style={{ gap: 12 }}>
              <div>
                <label className="label">Search Hostel / Area</label>
                <input
                  className="input"
                  placeholder="SH, Manalayil, Jetty..."
                  value={filters.search}
                  onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                />
              </div>
              <div>
                <label className="label">Hostel Category</label>
                <select className="select" value={filters.hostel_type} onChange={(e) => setFilters({ ...filters, hostel_type: e.target.value })}>
                  <option value="all">All Hostels</option>
                  <option value="ladies">Ladies Hostel</option>
                  <option value="mens">Mens Hostel</option>
                  <option value="mixed">Co-ed / PG</option>
                </select>
              </div>
              <div>
                <label className="label">Max Monthly Rent (₹{filters.max_price})</label>
                <input
                  type="range"
                  min="3500"
                  max="12000"
                  step="500"
                  value={filters.max_price}
                  onChange={(e) => setFilters({ ...filters, max_price: e.target.value })}
                  style={{ width: '100%', accentColor: '#10b981' }}
                />
              </div>
              <div>
                <label className="label">Sort Results</label>
                <select className="select" value={filters.sort} onChange={(e) => setFilters({ ...filters, sort: e.target.value })}>
                  <option value="">Default</option>
                  <option value="rating">Highest Rated</option>
                  <option value="price_asc">Lowest Rent First</option>
                  <option value="price_desc">Highest Rent First</option>
                  <option value="distance">Nearest to CUCEK</option>
                </select>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
              <div className="pill-row">
                {AMENITY_OPTIONS.map((am) => {
                  const active = filters.amenities.includes(am);
                  return (
                    <button
                      key={am}
                      type="button"
                      className={`pill-btn ${active ? 'active' : ''}`}
                      onClick={() =>
                        setFilters((f) => ({
                          ...f,
                          amenities: active ? f.amenities.filter((x) => x !== am) : [...f.amenities, am],
                        }))
                      }
                    >
                      {am}
                    </button>
                  );
                })}
              </div>
              <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
                <label style={{ fontSize: '0.82rem', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                  <input
                    type="checkbox"
                    checked={filters.available_only}
                    onChange={(e) => setFilters({ ...filters, available_only: e.target.checked })}
                  /> Available rooms only
                </label>
                <label style={{ fontSize: '0.82rem', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                  <input
                    type="checkbox"
                    checked={filters.verified_only}
                    onChange={(e) => setFilters({ ...filters, verified_only: e.target.checked })}
                  /> Verified only
                </label>
                <button type="button" className="btn btn-secondary btn-sm" onClick={saveCurrentSearch}>
                  Save Search Alert
                </button>
              </div>
            </div>
          </div>

          {compareIds.length > 0 && (
            <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#0e2418', borderColor: 'var(--emerald)' }}>
              <span style={{ fontWeight: 600 }}>
                <GitCompare size={16} style={{ verticalAlign: 'middle' }} /> {compareIds.length} of 3 hostels selected for side-by-side comparison
              </span>
              <div style={{ display: 'flex', gap: 10 }}>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => setCompareIds([])}>Clear</button>
                <button type="button" className="btn btn-primary btn-sm" onClick={runCompare}>Compare Now</button>
              </div>
            </div>
          )}

          {loading ? (
            <p style={{ color: 'var(--text-secondary)' }}>Loading Pulincunnu hostels...</p>
          ) : hostels.length === 0 ? (
            <div className="card">
              <EmptyState
                title="We couldn't find what you're looking for."
                message="No Pulincunnu hostels match your current filters. Try raising your budget or clearing amenity tags."
              />
            </div>
          ) : (
            <div className="grid-3">
              {hostels.map((h, idx) => (
                <article key={h.id} className="card" style={{ padding: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                  <div style={{ position: 'relative', height: 170 }}>
                    <img
                      src={(h.images && h.images[0]) || (idx % 2 === 0 ? campusSide : cucekEntrance)}
                      alt={h.name}
                      style={{ width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(0.84)' }}
                    />
                    <div style={{ position: 'absolute', top: 10, left: 10, display: 'flex', gap: 6 }}>
                      {h.is_verified ? (
                        <span className="badge"><ShieldCheck size={12} /> Verified</span>
                      ) : (
                        <span className="badge badge-muted">Unverified</span>
                      )}
                      <span className="badge badge-muted" style={{ textTransform: 'capitalize' }}>{h.hostel_type}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleSave('hostel', h.id)}
                      aria-label="Save hostel"
                      className="btn btn-secondary btn-sm"
                      style={{ position: 'absolute', top: 10, right: 10, padding: 7 }}
                    >
                      <Bookmark size={14} fill={isSaved('hostel', h.id) ? '#34d399' : 'none'} />
                    </button>
                  </div>

                  <div style={{ padding: 18, display: 'flex', flexDirection: 'column', flex: 1, gap: 10 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                      <h3 style={{ margin: 0, fontSize: '1.08rem' }}>{h.name}</h3>
                      <strong style={{ color: '#34d399', fontSize: '1.05rem', whiteSpace: 'nowrap' }}>
                        ₹{Number(h.price_per_month).toLocaleString()}/mo
                      </strong>
                    </div>

                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                      <span><MapPin size={13} style={{ verticalAlign: 'middle' }} /> {h.distance_km} km from CUCEK</span>
                      <span>•</span>
                      <span>{h.available_rooms}/{h.total_rooms} rooms open</span>
                      <span>•</span>
                      <span>
                        <Star size={13} color="#fbbf24" style={{ verticalAlign: 'middle' }} />{' '}
                        {h.average_rating ? `${h.average_rating} (${h.review_count})` : 'No reviews yet'}
                      </span>
                    </div>

                    <div className="pill-row">
                      {(h.amenities || []).slice(0, 4).map((am) => (
                        <span key={am} className="badge badge-muted" style={{ fontSize: '0.72rem' }}>{am}</span>
                      ))}
                    </div>

                    <div style={{ marginTop: 'auto', display: 'flex', gap: 8, paddingTop: 6 }}>
                      <button type="button" className="btn btn-primary btn-sm" style={{ flex: 1 }} onClick={() => openHostelDetail(h)}>
                        Details & Enquire
                      </button>
                      <button
                        type="button"
                        className={`btn btn-sm ${compareIds.includes(h.id) ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => toggleCompare(h.id)}
                      >
                        <GitCompare size={14} /> {compareIds.includes(h.id) ? 'Added' : 'Compare'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        title="Report listing"
                        onClick={() => setReportTarget({ type: 'hostel', id: h.id, label: h.name })}
                      >
                        <Flag size={13} />
                      </button>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </>
      )}

      {tab === 'enquiries' && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>My Room Reservation Holds</h3>
            {!user ? (
              <p style={{ color: 'var(--text-secondary)' }}>Sign in to see your room holds.</p>
            ) : myBookings.length === 0 ? (
              <p style={{ color: 'var(--text-secondary)' }}>No booking holds yet.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {myBookings.map((b) => (
                  <div key={b.id} style={{ padding: 14, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong>{b.hostel_name}</strong>
                      <span className={`badge ${b.status === 'confirmed' ? '' : b.status === 'expired' ? 'badge-danger' : 'badge-warn'}`}>
                        {b.status}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                      Check-in: {b.check_in_date} • {b.duration_months} mo • Deposit: ₹{b.reservation_fee} • Expires: {new Date(b.expires_at).toLocaleTimeString()}
                    </div>
                    {b.status === 'pending' && (
                      <div style={{ display: 'flex', gap: 8, marginTop: 10 }}>
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => bookingAction(b.id, 'confirm')}>Confirm Hold</button>
                        <button type="button" className="btn btn-danger btn-sm" onClick={() => bookingAction(b.id, 'cancel')}>Cancel</button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="card">
            <h3 style={{ marginTop: 0 }}>My Hostel Enquiries</h3>
            {!user ? (
              <p style={{ color: 'var(--text-secondary)' }}>Sign in to see your enquiries.</p>
            ) : myEnquiries.length === 0 ? (
              <p style={{ color: 'var(--text-secondary)' }}>No hostel enquiries sent yet.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {myEnquiries.map((eq) => (
                  <div key={eq.id} style={{ padding: 14, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <strong>{eq.hostel_name}</strong>
                      <span className="badge">{eq.status}</span>
                    </div>
                    <p style={{ fontSize: '0.84rem', margin: '6px 0' }}>{eq.message}</p>
                    {eq.owner_reply && (
                      <div style={{ padding: 9, borderRadius: 8, background: 'rgba(16,185,129,0.1)', fontSize: '0.82rem', color: '#34d399' }}>
                        <strong>Warden / Owner Reply:</strong> {eq.owner_reply}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'roommates' && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>CUCEK Roommate Discovery (Opt-In)</h3>
            <p style={{ fontSize: '0.83rem', color: 'var(--text-secondary)' }}>
              Only students who explicitly consent to be listed appear here.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {roommates.map((rm) => (
                <div key={rm.id} style={{ padding: 14, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <strong>{rm.username} ({rm.department || 'CUCEK'})</strong>
                    <span className="badge">≤ ₹{rm.budget_max}</span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                    {rm.preferred_hostel_type} • Area: {rm.preferred_area} • {rm.study_habits}
                  </div>
                  {rm.bio && <p style={{ fontSize: '0.82rem', margin: '6px 0 0' }}>{rm.bio}</p>}
                </div>
              ))}
              {roommates.length === 0 && <p style={{ color: 'var(--text-muted)' }}>No roommate profiles posted yet.</p>}
            </div>
          </div>

          <div className="card">
            <h3 style={{ marginTop: 0 }}>Publish / Update Your Roommate Card</h3>
            {!user ? (
              <p style={{ color: 'var(--text-secondary)' }}>Sign in to publish your roommate preference.</p>
            ) : (
              <form onSubmit={saveRoommateProfile} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div className="grid-2" style={{ gap: 10 }}>
                  <div>
                    <label className="label">Hostel Preference</label>
                    <select className="select" value={roommateForm.preferred_hostel_type} onChange={(e) => setRoommateForm({ ...roommateForm, preferred_hostel_type: e.target.value })}>
                      <option value="mens">Mens Hostel</option>
                      <option value="ladies">Ladies Hostel</option>
                      <option value="mixed">PG / Shared Flat</option>
                    </select>
                  </div>
                  <div>
                    <label className="label">Max Budget (INR)</label>
                    <input className="input" type="number" value={roommateForm.budget_max} onChange={(e) => setRoommateForm({ ...roommateForm, budget_max: e.target.value })} />
                  </div>
                </div>
                <div>
                  <label className="label">Study & Schedule Habits</label>
                  <input className="input" value={roommateForm.study_habits} onChange={(e) => setRoommateForm({ ...roommateForm, study_habits: e.target.value })} />
                </div>
                <div>
                  <label className="label">Short Bio</label>
                  <textarea className="textarea" rows={2} value={roommateForm.bio} onChange={(e) => setRoommateForm({ ...roommateForm, bio: e.target.value })} />
                </div>
                <label style={{ fontSize: '0.82rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                  <input type="checkbox" checked={roommateForm.consent_visible} onChange={(e) => setRoommateForm({ ...roommateForm, consent_visible: e.target.checked })} />
                  I consent to display my username, department & preferences to verified CUCEK students.
                </label>
                <button type="submit" className="btn btn-primary">Save Roommate Card</button>
              </form>
            )}
          </div>
        </div>
      )}

      {tab === 'maintenance' && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Submit Hostel Maintenance Ticket</h3>
            {!user ? (
              <p style={{ color: 'var(--text-secondary)' }}>Sign in to submit maintenance tickets.</p>
            ) : (
              <form onSubmit={submitMaintenance} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <label className="label">Hostel</label>
                  <select className="select" required value={maintForm.hostel} onChange={(e) => setMaintForm({ ...maintForm, hostel: e.target.value })}>
                    <option value="">Select Hostel</option>
                    {hostels.map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
                  </select>
                </div>
                <div className="grid-2" style={{ gap: 10 }}>
                  <div>
                    <label className="label">Room Number</label>
                    <input className="input" required value={maintForm.room_number} onChange={(e) => setMaintForm({ ...maintForm, room_number: e.target.value })} placeholder="e.g. 204" />
                  </div>
                  <div>
                    <label className="label">Issue Category</label>
                    <select className="select" value={maintForm.category} onChange={(e) => setMaintForm({ ...maintForm, category: e.target.value })}>
                      <option>WiFi / Network</option>
                      <option>Plumbing & Water</option>
                      <option>Electrical / Fan</option>
                      <option>General</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="label">Description</label>
                  <textarea className="textarea" rows={3} required value={maintForm.description} onChange={(e) => setMaintForm({ ...maintForm, description: e.target.value })} />
                </div>
                <button type="submit" className="btn btn-primary">Submit Maintenance Ticket</button>
              </form>
            )}
          </div>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>My Maintenance Tickets</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {maintenance.map((m) => (
                <div key={m.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <strong>{m.hostel_name} — Room {m.room_number}</strong>
                    <span className="badge">{m.status}</span>
                  </div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: 4 }}>{m.category}: {m.description}</div>
                  {m.owner_note && <div style={{ fontSize: '0.78rem', color: '#34d399', marginTop: 4 }}>Warden note: {m.owner_note}</div>}
                </div>
              ))}
              {maintenance.length === 0 && <p style={{ color: 'var(--text-muted)' }}>No maintenance tickets submitted.</p>}
            </div>
          </div>
        </div>
      )}

      {/* Side-by-Side Comparison Modal (FR-53) */}
      {compareData && (
        <div className="modal-backdrop" onClick={() => setCompareData(null)}>
          <div className="modal-panel" style={{ maxWidth: 880 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <h2 style={{ margin: 0, fontFamily: 'var(--font-serif)' }}>Hostel Comparison (Side by Side)</h2>
              <button type="button" onClick={() => setCompareData(null)} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
                <X size={22} />
              </button>
            </div>
            <div className="table-wrap">
              <table className="cc-table">
                <thead>
                  <tr>
                    <th>Attribute</th>
                    {compareData.map((h) => <th key={h.id}>{h.name}</th>)}
                  </tr>
                </thead>
                <tbody>
                  <tr><td>Monthly Rent</td>{compareData.map((h) => <td key={h.id}>₹{Number(h.price_per_month).toLocaleString()}</td>)}</tr>
                  <tr><td>Distance from CUCEK</td>{compareData.map((h) => <td key={h.id}>{h.distance_km} km</td>)}</tr>
                  <tr><td>Category / Room</td>{compareData.map((h) => <td key={h.id}>{h.hostel_type} / {h.room_type}</td>)}</tr>
                  <tr><td>Availability</td>{compareData.map((h) => <td key={h.id}>{h.available_rooms} / {h.total_rooms}</td>)}</tr>
                  <tr><td>Rating</td>{compareData.map((h) => <td key={h.id}>{h.average_rating ? `${h.average_rating}★ (${h.review_count})` : 'No reviews'}</td>)}</tr>
                  <tr><td>Verified</td>{compareData.map((h) => <td key={h.id}>{h.is_verified ? 'Yes' : 'Pending'}</td>)}</tr>
                  <tr><td>Amenities</td>{compareData.map((h) => <td key={h.id}>{(h.amenities || []).join(', ')}</td>)}</tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Hostel Detail Modal */}
      {selectedHostel && (
        <div className="modal-backdrop" onClick={() => setSelectedHostel(null)}>
          <div className="modal-panel" style={{ maxWidth: 820 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
              <div>
                <div className="pill-row" style={{ marginBottom: 6 }}>
                  {selectedHostel.is_verified && <span className="badge"><CheckCircle2 size={12} /> Verified Hostel</span>}
                  <span className="badge badge-muted">{selectedHostel.distance_km} km from CUCEK</span>
                </div>
                <h2 style={{ margin: 0, fontFamily: 'var(--font-serif)', fontSize: '1.8rem' }}>{selectedHostel.name}</h2>
                <p style={{ margin: '4px 0 0', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>{selectedHostel.address}</p>
              </div>
              <button type="button" onClick={() => setSelectedHostel(null)} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
                <X size={22} />
              </button>
            </div>

            <p style={{ marginTop: 14 }}>{selectedHostel.description}</p>
            <div className="pill-row" style={{ marginBottom: 14 }}>
              {(selectedHostel.amenities || []).map((a) => <span key={a} className="badge">{a}</span>)}
            </div>
            {(selectedHostel.rules || []).length > 0 && (
              <div style={{ padding: 12, borderRadius: 10, background: '#08100b', marginBottom: 16 }}>
                <strong style={{ fontSize: '0.84rem', color: 'var(--emerald-bright)' }}>Hostel Rules & Contact</strong>
                <ul style={{ margin: '6px 0 4px 18px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  {selectedHostel.rules.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  Phone: {selectedHostel.contact_phone} • Email: {selectedHostel.contact_email} • Source: {selectedHostel.source}
                </div>
              </div>
            )}

            <div className="grid-2" style={{ gap: 14, marginBottom: 18 }}>
              <form onSubmit={submitEnquiry} className="card" style={{ background: '#09120d', padding: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
                <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}><MessageSquare size={15} color="#34d399" /> Send Booking Enquiry</strong>
                <textarea className="textarea" rows={2} required placeholder="Ask about single/shared availability, mess options..." value={enquiryForm.message} onChange={(e) => setEnquiryForm({ ...enquiryForm, message: e.target.value })} />
                <div className="grid-2" style={{ gap: 8 }}>
                  <input className="input" placeholder="Move-in month" value={enquiryForm.move_in_month} onChange={(e) => setEnquiryForm({ ...enquiryForm, move_in_month: e.target.value })} />
                  <select className="select" value={enquiryForm.preferred_room_type} onChange={(e) => setEnquiryForm({ ...enquiryForm, preferred_room_type: e.target.value })}>
                    <option value="shared">Shared Room</option>
                    <option value="single">Single Room</option>
                  </select>
                </div>
                <button type="submit" className="btn btn-primary btn-sm">Submit Enquiry</button>
              </form>

              <form onSubmit={submitBookingHold} className="card" style={{ background: '#09120d', padding: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
                <strong>Temporary Room Hold (₹{platformCfg?.booking_deposit_amount || 500} deposit)</strong>
                <div className="grid-2" style={{ gap: 8 }}>
                  <input className="input" type="date" required value={bookForm.check_in_date} onChange={(e) => setBookForm({ ...bookForm, check_in_date: e.target.value })} />
                  <input className="input" type="number" min="1" max="12" value={bookForm.duration_months} onChange={(e) => setBookForm({ ...bookForm, duration_months: Number(e.target.value) })} />
                </div>
                <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                  {platformCfg?.cancellation_policy}
                </p>
                <button type="submit" className="btn btn-secondary btn-sm" disabled={selectedHostel.available_rooms <= 0}>
                  Hold Room (30-Min Expiry)
                </button>
              </form>
            </div>

            {/* Reviews + Sentiment Insights */}
            <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8, marginBottom: 10 }}>
                <h3 style={{ margin: 0 }}>Peer Reviews ({hostelReviews.length})</h3>
                {sentiment && sentiment.top_themes?.length > 0 && (
                  <div className="pill-row">
                    <span className="badge"><Sparkles size={12} /> Sentiment Themes:</span>
                    {sentiment.top_themes.map((t) => (
                      <span key={t.theme} className="badge badge-muted">{t.theme} ({t.mentions})</span>
                    ))}
                  </div>
                )}
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 14 }}>
                {hostelReviews.map((rev) => (
                  <div key={rev.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <strong>{rev.user_name}</strong>
                      <span style={{ color: '#fbbf24' }}>{'★'.repeat(rev.rating)}</span>
                    </div>
                    <p style={{ margin: '5px 0', fontSize: '0.86rem' }}>{rev.comment}</p>
                    {rev.owner_reply && (
                      <div style={{ marginTop: 6, padding: 8, borderRadius: 8, background: 'rgba(16,185,129,0.1)', fontSize: '0.8rem', color: '#34d399' }}>
                        <strong>Owner Reply:</strong> {rev.owner_reply}
                      </div>
                    )}
                  </div>
                ))}
                {hostelReviews.length === 0 && <p style={{ color: 'var(--text-muted)', fontSize: '0.86rem' }}>No student reviews yet. Be the first eligible student to review.</p>}
              </div>

              {user && (
                <form onSubmit={submitReview} style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                  <select className="select" style={{ width: 120 }} value={reviewForm.rating} onChange={(e) => setReviewForm({ ...reviewForm, rating: Number(e.target.value) })}>
                    <option value={5}>5 ★</option>
                    <option value={4}>4 ★</option>
                    <option value={3}>3 ★</option>
                    <option value={2}>2 ★</option>
                    <option value={1}>1 ★</option>
                  </select>
                  <input
                    className="input"
                    style={{ flex: 1, minWidth: 200 }}
                    required
                    placeholder="Write an honest review (1 per student, no self-reviews)..."
                    value={reviewForm.comment}
                    onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
                  />
                  <button type="submit" className="btn btn-primary btn-sm">Submit Review</button>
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
