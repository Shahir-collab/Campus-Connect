import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Compass, ExternalLink, GraduationCap, Landmark, Search } from 'lucide-react';
import { api } from '../api/client';
import EmptyState from '../components/EmptyState';
import mascotFlight from '../assets/mascot/meenkothi-flight.webp';
import canteenImg from '../assets/cucek-canteen.jpg';
import labImg from '../assets/cucek-lab.jpg';
import valiyapallyImg from '../assets/kuttanad/valiyapally-church.jpg';
import backwatersImg from '../assets/kuttanad/pamba-backwaters.jpg';
import boatRaceImg from '../assets/kuttanad/pulincunnu-boat-race.jpg';

const KUTTANAD_LANDMARKS = [
  {
    rank: 1,
    name: "St. Mary's Forane Church (Valiyapally)",
    subtitle: 'Established 1557 • Pamba Riverfront',
    image: valiyapallyImg,
    highlights: [
      'Historic Portuguese-influenced architecture beside the Pamba River.',
      'Associated with several Malayalam film shoots.',
      "One of Pulincunnu's most recognisable landmarks.",
    ],
  },
  {
    rank: 2,
    name: 'Vattakkayal (Kayalpuram)',
    subtitle: 'Backwater Sunset Lake • Kayalpuram',
    image: backwatersImg,
    highlights: [
      'Expansive backwater scenery minutes from campus.',
      'Famous locally for peaceful sunset views and village atmosphere.',
      'Popular photography spot for CUCEK students.',
    ],
  },
  {
    rank: 3,
    name: "St. Joseph's Church, Kayalpuram",
    subtitle: 'Scenic Lakeside Landmark',
    highlights: [
      'Important local religious landmark in Kayalpuram.',
      'Serene lakeside surroundings along the Kuttanad canals.',
    ],
  },
  {
    rank: 4,
    name: "St. Sebastian's Monastery (Koventha)",
    subtitle: 'Historic CMI Institution • Pulincunnu',
    highlights: [
      'Historic religious institution associated with the CMI congregation.',
      "Part of Pulincunnu's longstanding cultural heritage.",
    ],
  },
  {
    rank: 5,
    name: 'Pamba River & Pulincunnu Backwaters',
    subtitle: 'Heart of Kuttanad Landscape',
    image: backwatersImg,
    highlights: [
      'Traditional kettuvallams, canals, and coconut-lined banks.',
      'Everyday glimpse into Kuttanad backwater village life.',
    ],
  },
  {
    rank: 6,
    name: 'Pulincunnu Snake Boat Race (Rajiv Gandhi Trophy)',
    subtitle: "Champions Boat League • Pamba River",
    image: boatRaceImg,
    highlights: [
      "One of Pulincunnu's signature annual cultural events.",
      "Held on the Pamba River as part of Kerala's Champions Boat League.",
    ],
  },
  {
    rank: 7,
    name: 'Pulincunnu Boat Jetty',
    subtitle: 'SWTD Public Water Transport Hub',
    highlights: [
      'Traditional State Water Transport Department boat jetty.',
      'Connects Pulincunnu to Alappuzha and canal stops.',
    ],
  },
  {
    rank: 8,
    name: 'Koyical Bhadrakali Temple',
    subtitle: 'Traditional Kerala Temple Architecture',
    highlights: [
      'Prominent local Hindu religious landmark.',
      'Known for classic temple architecture and seasonal festivals.',
    ],
  },
  {
    rank: 9,
    name: 'Thuravasserry Bridge',
    subtitle: 'Kuttanad Waterway Crossing',
    highlights: [
      'Local landmark bridge connecting Pulincunnu village zones.',
      'Surrounded by panoramic Kuttanad paddy fields and canals.',
    ],
  },
  {
    rank: 10,
    name: "St. Anthony's Church, Kayalpuram",
    subtitle: 'Kayalpuram Cultural Heritage',
    highlights: [
      'Historic local parish reflecting Kayalpuram riverside heritage.',
    ],
  },
];

export default function CampusGuidePage() {
  const [tab, setTab] = useState('faculty'); // faculty | kuttanad | spaces
  const [departments, setDepartments] = useState([]);
  const [selectedDept, setSelectedDept] = useState('all');
  const [search, setSearch] = useState('');
  const [faculty, setFaculty] = useState([]);

  useEffect(() => {
    const qs = new URLSearchParams();
    if (selectedDept !== 'all') qs.set('department', selectedDept);
    if (search.trim()) qs.set('search', search.trim());
    api.get(`/events/faculty/?${qs.toString()}`, { auth: false })
      .then((res) => {
        setDepartments(res?.departments || []);
        setFaculty(res?.results || []);
      })
      .catch(() => null);
  }, [selectedDept, search]);

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 24 }}>
      {/* Header Banner with Flying Kingfisher Mascot */}
      <div
        className="card"
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr auto',
          alignItems: 'center',
          gap: 20,
          background: 'linear-gradient(135deg, rgba(10,24,17,0.98), rgba(6,14,10,0.98))',
          borderColor: 'var(--border-strong)',
        }}
      >
        <div>
          <span className="badge">CUCEK Academics & Kuttanad Culture</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.15rem', margin: '8px 0 6px' }}>
            CUCEK Faculty, Campus & Pulincunnu Heritage
          </h1>
          <p style={{ margin: '0 0 14px', color: 'var(--text-secondary)', fontSize: '0.94rem', maxWidth: 680 }}>
            Browse all 8 CUCEK engineering & computer applications departments, inspect campus labs & canteen spaces, and explore 10 iconic landmarks across Kuttanad.
          </p>
          <div className="pill-row">
            <button type="button" className={`pill-btn ${tab === 'faculty' ? 'active' : ''}`} onClick={() => setTab('faculty')}>
              <GraduationCap size={14} style={{ verticalAlign: 'middle' }} /> Faculty & Departments
            </button>
            <button type="button" className={`pill-btn ${tab === 'kuttanad' ? 'active' : ''}`} onClick={() => setTab('kuttanad')}>
              <Landmark size={14} style={{ verticalAlign: 'middle' }} /> 10 Kuttanad Landmarks
            </button>
            <button type="button" className={`pill-btn ${tab === 'spaces' ? 'active' : ''}`} onClick={() => setTab('spaces')}>
              <Compass size={14} style={{ verticalAlign: 'middle' }} /> Canteen & Labs
            </button>
          </div>
        </div>
        <img
          src={mascotFlight}
          alt="Meenkothi Kingfisher in Flight"
          style={{ width: 120, height: 120, objectFit: 'contain' }}
        />
      </div>

      {tab === 'faculty' && (
        <>
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
              <strong>Departments ({departments.length}) • {faculty.length} Faculty Shown</strong>
              <div className="search-input-box" style={{ maxWidth: 290, width: '100%', borderRadius: 10 }}>
                <Search size={14} color="#34d399" />
                <input
                  placeholder="Search professor or department..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
            </div>
            <div className="pill-row">
              <button type="button" className={`pill-btn ${selectedDept === 'all' ? 'active' : ''}`} onClick={() => setSelectedDept('all')}>
                All Departments
              </button>
              {departments.map((d) => (
                <button key={d} type="button" className={`pill-btn ${selectedDept === d ? 'active' : ''}`} onClick={() => setSelectedDept(d)}>
                  {d}
                </button>
              ))}
            </div>
          </div>

          {faculty.length === 0 ? (
            <div className="card">
              <EmptyState title="We couldn't find what you're looking for." message="Try another faculty name or clear your department filter." />
            </div>
          ) : (
            <div className="grid-3">
              {faculty.map((f) => (
                <article key={f.profile_id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <span className="badge" style={{ width: 'fit-content' }}>{f.department}</span>
                  <h3 style={{ margin: '2px 0 0', fontSize: '1.05rem' }}>{f.name}</h3>
                  <div style={{ fontSize: '0.84rem', color: 'var(--emerald-bright)', fontWeight: 600 }}>{f.designation}</div>
                  {f.bio && <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-secondary)' }}>{f.bio}</p>}
                  <a
                    href={f.profile_url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-secondary btn-sm"
                    style={{ marginTop: 'auto', width: 'fit-content' }}
                  >
                    Official CUSAT Profile <ExternalLink size={13} />
                  </a>
                </article>
              ))}
            </div>
          )}
        </>
      )}

      {tab === 'kuttanad' && (
        <div className="grid-2">
          {KUTTANAD_LANDMARKS.map((lm) => (
            <article key={lm.rank} className="card" style={{ padding: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
              {lm.image && (
                <img src={lm.image} alt={lm.name} style={{ width: '100%', height: 210, objectFit: 'cover' }} />
              )}
              <div style={{ padding: 20, display: 'flex', flexDirection: 'column', gap: 8, flex: 1 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                  <span className="badge">#{lm.rank} Kuttanad Heritage</span>
                  <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{lm.subtitle}</span>
                </div>
                <h3 style={{ margin: 0, fontFamily: 'var(--font-serif)', fontSize: '1.35rem' }}>{lm.name}</h3>
                <ul style={{ margin: '4px 0 10px 18px', padding: 0, color: 'var(--text-secondary)', fontSize: '0.86rem' }}>
                  {lm.highlights.map((h, i) => <li key={i}>{h}</li>)}
                </ul>
                <Link to="/map" className="btn btn-secondary btn-sm" style={{ marginTop: 'auto', width: 'fit-content' }}>
                  <Compass size={14} /> Locate on Pulincunnu Map
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}

      {tab === 'spaces' && (
        <div className="grid-2">
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <img src={canteenImg} alt="CUCEK Campus Canteen" style={{ width: '100%', height: 240, objectFit: 'cover' }} />
            <div style={{ padding: 20 }}>
              <span className="badge" style={{ marginBottom: 8 }}>Campus Dining</span>
              <h3 style={{ margin: '0 0 6px', fontFamily: 'var(--font-serif)', fontSize: '1.4rem' }}>CUCEK Student Canteen</h3>
              <p style={{ margin: '0 0 12px', color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
                Fresh Kerala breakfast, lunch meals, snacks, tea, and evening tiffins right next to the academic courtyard. Check live menu prices on the Campus Map page.
              </p>
              <Link to="/map" className="btn btn-primary btn-sm">View Canteen Menu & Prices</Link>
            </div>
          </div>

          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <img src={labImg} alt="CUCEK Computer & Programming Lab" style={{ width: '100%', height: 240, objectFit: 'cover' }} />
            <div style={{ padding: 20 }}>
              <span className="badge" style={{ marginBottom: 8 }}>Engineering Labs</span>
              <h3 style={{ margin: '0 0 6px', fontFamily: 'var(--font-serif)', fontSize: '1.4rem' }}>Central Computer & Department Labs</h3>
              <p style={{ margin: '0 0 12px', color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
                Air-conditioned computing laboratories across CSE, IT, ECE, EEE, MCA, Civil, and Mechanical departments supporting practical sessions, hackathons, and project work.
              </p>
              <Link to="/map" className="btn btn-secondary btn-sm">View on Campus Blueprint</Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
