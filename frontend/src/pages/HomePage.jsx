import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight, Bookmark, Building2, Bus, Calendar, CheckCircle2,
  Compass, EyeOff, MapPin, ShoppingBag, Sparkles, Star,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import EmptyState from '../components/EmptyState';
import cucekMain from '../assets/cucek-main.jpg';
import cucekGate from '../assets/cucek-gate.jpg';
import cucekEntrance from '../assets/cucek-entrance.jpg';
import campusSide from '../assets/campus.jpg';
import cucekCanteen from '../assets/cucek-canteen.jpg';
import cucekLab from '../assets/cucek-lab.jpg';
import valiyapallyImg from '../assets/kuttanad/valiyapally-church.jpg';
import backwatersImg from '../assets/kuttanad/pamba-backwaters.jpg';
import boatRaceImg from '../assets/kuttanad/pulincunnu-boat-race.jpg';
import mascotEmblem from '../assets/mascot/meenkothi-emblem.webp';
import mascotFlight from '../assets/mascot/meenkothi-flight.webp';

const CAMPUS_PHOTOS = [
  { img: cucekMain, title: 'Main Academic Block', caption: '4-storey glass-atrium complex at Pulincunnu' },
  { img: cucekEntrance, title: 'Campus Atrium & Porch', caption: 'Main entrance canopy & student courtyard' },
  { img: cucekGate, title: 'CUCEK Main Gate', caption: 'Cochin University College of Engineering Kuttanad' },
  { img: cucekCanteen, title: 'CUCEK Student Canteen', caption: 'Campus dining hall & tea counter' },
  { img: cucekLab, title: 'Computer & Project Labs', caption: 'AC computing & engineering laboratories' },
  { img: campusSide, title: 'Rear Grounds & Courts', caption: 'Basketball court & student walkways' },
];

export default function HomePage() {
  const { user, isSaved, toggleSave, showToast } = useAuth();
  const [activePhotoIdx, setActivePhotoIdx] = useState(0);
  const [recs, setRecs] = useState(null);
  const [events, setEvents] = useState([]);
  const [notices, setNotices] = useState([]);
  const [transit, setTransit] = useState([]);

  const loadHome = async () => {
    try {
      const [recData, evData, noticeData, mapData] = await Promise.all([
        api.get('/recommendations/'),
        api.get('/events/', { auth: false }),
        api.get('/events/notices/', { auth: false }),
        api.get('/maps/nearby/', { auth: false }),
      ]);
      setRecs(recData);
      setEvents((evData?.results || evData || []).slice(0, 3));
      setNotices((noticeData || []).slice(0, 3));
      setTransit(mapData?.bus_stops || []);
    } catch {
      // keep silent gracefully
    }
  };

  useEffect(() => {
    loadHome();
  }, [user]);

  const dismissRec = async (itemType, itemId) => {
    if (!user) {
      showToast('Sign in to customize recommendations.');
      return;
    }
    try {
      await api.post('/recommendations/feedback/', {
        item_type: itemType,
        item_id: itemId,
        feedback_type: 'dismiss',
        ranking_mode: recs?.mode || 'personalized',
      });
      showToast('Suggestion dismissed.');
      loadHome();
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 24, display: 'flex', flexDirection: 'column', gap: 36 }}>
      {/* Welcome Banner Featuring CUCEK & Meenkothi Mascot */}
      <section className="hero-banner" style={{ minHeight: 430 }}>
        <img
          src={CAMPUS_PHOTOS[activePhotoIdx].img}
          alt={CAMPUS_PHOTOS[activePhotoIdx].title}
          className="hero-bg-img"
        />
        <div
          className="hero-overlay"
          style={{
            background:
              'linear-gradient(100deg, rgba(3, 8, 5, 0.96) 0%, rgba(5, 16, 10, 0.86) 58%, rgba(6, 36, 23, 0.68) 100%)',
          }}
        />
        <div
          style={{
            position: 'relative',
            zIndex: 2,
            width: '100%',
            padding: '36px 38px',
            display: 'grid',
            gridTemplateColumns: 'minmax(0, 1.45fr) minmax(200px, 0.75fr)',
            alignItems: 'center',
            gap: 28,
          }}
          className="welcome-grid"
        >
          <div>
            <div className="pill-row">
              <span className="badge">CUSAT • Pulincunnu, Kuttanad</span>
              <span
                className="badge"
                style={{
                  background: 'rgba(14, 165, 233, 0.14)',
                  color: '#38bdf8',
                  borderColor: 'rgba(14, 165, 233, 0.35)',
                }}
              >
                Meenkothi × Nelkavalan
              </span>
            </div>
            <h1 className="hero-title" style={{ marginBottom: 8 }}>Welcome to CUCEK</h1>
            <p
              style={{
                fontFamily: 'var(--font-serif)',
                fontSize: '1.25rem',
                color: '#f97316',
                margin: '0 0 12px',
                fontWeight: 600,
              }}
            >
              "Rooted in Kuttanad. Driven by Innovation."
            </p>
            <p style={{ color: '#c4dfd0', fontSize: '0.98rem', maxWidth: 600, margin: '0 0 22px' }}>
              Cochin University College of Engineering Kuttanad brings engineering life to the serene backwaters and paddy fields of Pulincunnu. Discover verified hostels, student-to-student deals, campus maps, and campus events in one place.
            </p>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
              <Link to="/map" className="btn btn-primary">
                <Compass size={17} /> Explore CUCEK Map
              </Link>
              <Link to="/hostels" className="btn btn-secondary">
                <Building2 size={17} /> Find & Compare Hostels
              </Link>
              {!user && (
                <Link to="/login" className="btn btn-secondary" style={{ borderColor: 'var(--emerald-bright)' }}>
                  Sign In with Gmail / Create Account
                </Link>
              )}
            </div>
          </div>

          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <img
              src={mascotEmblem}
              alt="CUCEK Guardian Mascot Meenkothi × Nelkavalan"
              style={{
                width: '100%',
                maxWidth: 260,
                height: 'auto',
                objectFit: 'contain',
              }}
            />
          </div>
        </div>
      </section>

      {/* CUCEK Campus Photography Gallery (Images 1, 2, Gate, Grounds) */}
      <section className="card" style={{ padding: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10, marginBottom: 14 }}>
          <div>
            <h2 style={{ margin: 0, fontFamily: 'var(--font-serif)', fontSize: '1.45rem' }}>
              Inside CUCEK Pulincunnu
            </h2>
            <p style={{ margin: '2px 0 0', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
              Click any campus photo to preview it in the welcome banner above.
            </p>
          </div>
          <span className="badge badge-muted">{CAMPUS_PHOTOS[activePhotoIdx].title}</span>
        </div>
        <div className="grid-3" style={{ gap: 14 }}>
          {CAMPUS_PHOTOS.map((photo, idx) => (
            <button
              key={photo.title}
              type="button"
              onClick={() => setActivePhotoIdx(idx)}
              style={{
                textAlign: 'left',
                padding: 0,
                background: '#08100b',
                borderRadius: 12,
                overflow: 'hidden',
                cursor: 'pointer',
                border: idx === activePhotoIdx ? '2px solid #34d399' : '1px solid var(--border-subtle)',
              }}
            >
              <img
                src={photo.img}
                alt={photo.title}
                style={{ width: '100%', height: 140, objectFit: 'cover', display: 'block' }}
              />
              <div style={{ padding: '10px 12px' }}>
                <div style={{ fontWeight: 700, fontSize: '0.84rem', color: '#eef6f1' }}>{photo.title}</div>
                <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>{photo.caption}</div>
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* Kuttanad Heritage & Faculty Quick Showcase */}
      <section className="card" style={{ padding: 22 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12, marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <img src={mascotFlight} alt="Meenkothi in Flight" style={{ width: 52, height: 52, objectFit: 'contain' }} />
            <div>
              <h2 style={{ margin: 0, fontFamily: 'var(--font-serif)', fontSize: '1.5rem' }}>
                Explore Kuttanad & CUCEK Academics
              </h2>
              <p style={{ margin: '2px 0 0', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                10 iconic Pulincunnu landmarks around campus plus all 8 CUCEK departments & 62 faculty profiles.
              </p>
            </div>
          </div>
          <Link to="/campus-guide" className="btn btn-primary btn-sm">
            Open Faculty & Heritage Guide <ArrowRight size={14} />
          </Link>
        </div>
        <div className="grid-3" style={{ gap: 14 }}>
          {[
            { img: valiyapallyImg, title: "St. Mary's Forane Church (Valiyapally)", note: 'Est. 1557 beside the Pamba River' },
            { img: backwatersImg, title: 'Pamba River & Pulincunnu Backwaters', note: 'Traditional houseboats & Kuttanad canals' },
            { img: boatRaceImg, title: 'Pulincunnu Snake Boat Race', note: 'Rajiv Gandhi Trophy / Champions Boat League' },
          ].map((item) => (
            <Link
              key={item.title}
              to="/campus-guide"
              style={{
                display: 'block',
                borderRadius: 12,
                overflow: 'hidden',
                background: '#08100b',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <img src={item.img} alt={item.title} style={{ width: '100%', height: 145, objectFit: 'cover', display: 'block' }} />
              <div style={{ padding: 12 }}>
                <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#eef6f1' }}>{item.title}</div>
                <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>{item.note}</div>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* Wells-Inspired 3 Feature Portal Cards */}
      <section className="grid-3">
        <Link to="/map" className="portal-card">
          <img src={cucekGate} alt="CUCEK Gate & Pulincunnu Map" />
          <div className="portal-card-tint" />
          <div className="portal-card-content">
            <span className="badge" style={{ marginBottom: 8 }}>5 KM DISCOVERY</span>
            <h2 className="portal-card-title">Campus Map</h2>
            <p style={{ margin: 0, fontSize: '0.88rem', color: '#c4dfd0' }}>
              CUCEK blocks, labs, canteen menu, SWTD ferry jetty & student offers nearby.
            </p>
          </div>
        </Link>

        <Link to="/hostels" className="portal-card">
          <img src={campusSide} alt="Hostel Hub near CUCEK" />
          <div className="portal-card-tint" />
          <div className="portal-card-content">
            <span className="badge" style={{ marginBottom: 8 }}>VERIFIED STAYS</span>
            <h2 className="portal-card-title">Hostel Hub</h2>
            <p style={{ margin: 0, fontSize: '0.88rem', color: '#c4dfd0' }}>
              Compare up to 3 Pulincunnu hostels side-by-side, read reviews & send enquiries.
            </p>
          </div>
        </Link>

        <Link to="/deals" className="portal-card">
          <img src={cucekEntrance} alt="Campus Deals & Resources" />
          <div className="portal-card-tint" />
          <div className="portal-card-content">
            <span className="badge" style={{ marginBottom: 8 }}>STUDENT MARKETPLACE</span>
            <h2 className="portal-card-title">Campus Deals</h2>
            <p style={{ margin: 0, fontSize: '0.88rem', color: '#c4dfd0' }}>
              Buy, rent or swap CUSAT textbooks, calculators, cycles & drawing kits safely.
            </p>
          </div>
        </Link>
      </section>

      {/* Mascot Introduction Section */}
      <section
        className="card"
        style={{
          padding: 28,
          background: 'linear-gradient(135deg, rgba(10, 24, 17, 0.98), rgba(7, 15, 11, 0.98))',
          borderColor: 'var(--border-strong)',
        }}
      >
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(180px, 240px) 1fr',
            gap: 28,
            alignItems: 'center',
          }}
          className="mascot-intro-grid"
        >
          <div
            style={{
              background: '#06110b',
              border: '1px solid var(--border-subtle)',
              borderRadius: 16,
              padding: 16,
              display: 'flex',
              justifyContent: 'center',
            }}
          >
            <img
              src={mascotEmblem}
              alt="Meenkothi Guardian of CUCEK"
              style={{ width: '100%', maxWidth: 200, height: 'auto', objectFit: 'contain' }}
            />
          </div>
          <div>
            <div className="pill-row" style={{ marginBottom: 10 }}>
              <span className="badge" style={{ background: 'rgba(14, 165, 233, 0.14)', color: '#38bdf8', borderColor: 'rgba(14, 165, 233, 0.35)' }}>
                Kingfisher Speed & Precision
              </span>
              <span className="badge" style={{ background: 'rgba(249, 115, 22, 0.14)', color: '#fb923c', borderColor: 'rgba(249, 115, 22, 0.35)' }}>
                Nelkavalan Heritage
              </span>
              <span className="badge">Kuttanad Emerald</span>
            </div>
            <h2 style={{ margin: '0 0 10px', fontFamily: 'var(--font-serif)', fontSize: '1.8rem' }}>
              Meet Our Guardian – Meenkothi
            </h2>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.96rem', maxWidth: 720 }}>
              Inspired by the kingfisher and the agricultural heritage of Kuttanad, our mascot represents curiosity, intelligence, adaptability, and innovation. It reflects our connection to the land while looking towards a future driven by technology and engineering.
            </p>
          </div>
        </div>
      </section>

      {/* Explainable Recommendations Section */}
      {recs && (
        <section className="card" style={{ padding: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12, marginBottom: 16 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <Sparkles size={20} color="#34d399" />
                <h2 style={{ margin: 0, fontFamily: 'var(--font-serif)', fontSize: '1.6rem' }}>
                  Recommended for You at CUCEK
                </h2>
                <span className="badge">
                  {recs.mode === 'personalized'
                    ? 'Personalized Ranking'
                    : recs.mode === 'opted_out'
                      ? 'Personalization Opted Out (Generic)'
                      : 'Popular Near CUCEK (Cold Start)'}
                </span>
              </div>
              <p style={{ margin: '6px 0 0', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                {recs.disclaimer}
              </p>
            </div>
            <Link to="/profile" className="btn btn-secondary btn-sm">
              Tune Preferences / Opt-Out
            </Link>
          </div>

          <div className="grid-3">
            {(recs.hostels || []).slice(0, 2).map((h) => (
              <div key={`rec-h-${h.id}`} className="card" style={{ background: '#09120d', padding: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                  <span className="badge">Hostel • {h.distance_km} km</span>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      title="Save hostel"
                      onClick={() => toggleSave('hostel', h.id)}
                    >
                      <Bookmark size={14} fill={isSaved('hostel', h.id) ? '#34d399' : 'none'} />
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      title="Dismiss suggestion"
                      onClick={() => dismissRec('hostel', h.id)}
                    >
                      <EyeOff size={14} />
                    </button>
                  </div>
                </div>
                <h3 style={{ margin: '10px 0 4px', fontSize: '1.05rem' }}>{h.name}</h3>
                <div style={{ fontSize: '0.86rem', color: '#34d399', fontWeight: 700, marginBottom: 8 }}>
                  ₹{Number(h.price_per_month).toLocaleString()}/month • {h.available_rooms} rooms open
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
                  {(h.explanation_reasons || []).map((r, i) => (
                    <span key={i} className="badge badge-muted" style={{ fontSize: '0.72rem' }}>
                      <CheckCircle2 size={11} color="#34d399" /> {r}
                    </span>
                  ))}
                </div>
                <Link to="/hostels" style={{ fontSize: '0.84rem', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  Inspect Hostel <ArrowRight size={14} />
                </Link>
              </div>
            ))}

            {(recs.businesses || []).slice(0, 1).map((p) => (
              <div key={`rec-p-${p.id}`} className="card" style={{ background: '#09120d', padding: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                  <span className="badge">Local Place • {p.distance_km} km</span>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => toggleSave('place', p.id)}>
                      <Bookmark size={14} fill={isSaved('place', p.id) ? '#34d399' : 'none'} />
                    </button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => dismissRec('place', p.id)}>
                      <EyeOff size={14} />
                    </button>
                  </div>
                </div>
                <h3 style={{ margin: '10px 0 4px', fontSize: '1.05rem' }}>{p.name}</h3>
                <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', marginBottom: 8 }}>
                  {p.address} {p.average_rating ? `• ${p.average_rating}★` : ''}
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
                  {(p.explanation_reasons || []).map((r, i) => (
                    <span key={i} className="badge badge-muted" style={{ fontSize: '0.72rem' }}>
                      <Star size={11} color="#34d399" /> {r}
                    </span>
                  ))}
                </div>
                <Link to="/map" style={{ fontSize: '0.84rem', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  Open on Map <ArrowRight size={14} />
                </Link>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Campus Pulse: Upcoming Events, Notices & Static Pulincunnu Transit */}
      <section className="grid-3">
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
            <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Calendar size={18} color="#34d399" /> Upcoming at CUCEK
            </h3>
            <Link to="/events" style={{ fontSize: '0.8rem' }}>View all</Link>
          </div>
          {events.length === 0 ? (
            <EmptyState compact title="Looks like there are no upcoming events." message="Check back soon for tech fests and club workshops." />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {events.map((ev) => (
                <div key={ev.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ fontWeight: 700, fontSize: '0.92rem' }}>{ev.title}</div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 3 }}>
                    <MapPin size={12} style={{ verticalAlign: 'middle' }} /> {ev.venue} • {new Date(ev.start_date).toLocaleDateString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
            <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <ShoppingBag size={18} color="#34d399" /> Notice Board
            </h3>
            <Link to="/events" style={{ fontSize: '0.8rem' }}>Circulars</Link>
          </div>
          {notices.length === 0 ? (
            <EmptyState compact title="Nothing here for now!" message="No campus announcements posted yet." />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {notices.map((n) => (
                <div key={n.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6 }}>
                    <strong style={{ fontSize: '0.88rem' }}>{n.title}</strong>
                    {n.is_pinned && <span className="badge" style={{ fontSize: '0.68rem' }}>Pinned</span>}
                  </div>
                  <p style={{ margin: '4px 0 0', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{n.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Bus size={18} color="#34d399" /> Pulincunnu Transit
            </h3>
            <span className="badge badge-warn" style={{ fontSize: '0.68rem' }}>Static Schedule</span>
          </div>
          {transit.length === 0 ? (
            <EmptyState compact title="Nothing here for now!" message="Transit timetables are temporarily unavailable." />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {transit.slice(0, 2).map((stop) => (
                <div key={stop.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ fontWeight: 700, fontSize: '0.88rem' }}>{stop.name}</div>
                  {(stop.schedules || []).slice(0, 2).map((sc) => (
                    <div key={sc.id} style={{ fontSize: '0.77rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                      <strong style={{ color: '#34d399' }}>{sc.route_number}</strong> → {sc.destination}: {(sc.arrival_times || []).slice(0, 4).join(', ')}
                    </div>
                  ))}
                </div>
              ))}
              <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                Not live GPS — timetable shown with source timestamp on Map page.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
