import React, { useCallback, useEffect, useState } from 'react';
import { Bell, Bookmark, Calendar, Flag, MapPin, Users } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import ReportModal from '../components/ReportModal';
import EmptyState from '../components/EmptyState';

export default function EventsPage() {
  const { user, isSaved, toggleSave, showToast } = useAuth();
  const [tab, setTab] = useState('events'); // events | notices | clubs | rsvps
  const [events, setEvents] = useState([]);
  const [notices, setNotices] = useState([]);
  const [clubs, setClubs] = useState([]);
  const [myRsvps, setMyRsvps] = useState([]);
  const [typeFilter, setTypeFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [reportTarget, setReportTarget] = useState(null);

  const loadAll = useCallback(async () => {
    try {
      const qs = new URLSearchParams();
      if (typeFilter !== 'all') qs.set('type', typeFilter);
      if (search) qs.set('search', search);
      const [ev, nots, clb] = await Promise.all([
        api.get(`/events/?${qs.toString()}`),
        api.get('/events/notices/', { auth: false }),
        api.get('/events/clubs/'),
      ]);
      setEvents(ev?.results || ev || []);
      setNotices(nots || []);
      setClubs(clb || []);
      if (user) {
        const mine = await api.get('/events/my-registrations/');
        setMyRsvps(mine?.results || mine || []);
      }
    } catch (err) {
      showToast(err.message);
    }
  }, [typeFilter, search, user, showToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const toggleRsvp = async (ev) => {
    if (!user) return showToast('Sign in to RSVP for events.');
    try {
      if (ev.is_registered) {
        await api.del(`/events/${ev.id}/rsvp/`, {});
        showToast('RSVP cancelled.');
      } else {
        await api.post(`/events/${ev.id}/rsvp/`, {});
        showToast(`RSVP confirmed for ${ev.title}!`);
      }
      loadAll();
    } catch (err) {
      showToast(err.message);
    }
  };

  const joinClub = async (clubId) => {
    if (!user) return showToast('Sign in to join CUCEK clubs.');
    try {
      const res = await api.post(`/events/clubs/${clubId}/join/`, {});
      showToast(res.message);
      loadAll();
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 22 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <span className="badge">CUCEK Campus Life</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '8px 0 4px' }}>
            Events, Notice Board & Clubs
          </h1>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.93rem' }}>
            Stay synced with hackathons, cultural nights, student circulars, and technical clubs at CUCEK.
          </p>
        </div>
        <div className="pill-row">
          <button type="button" className={`pill-btn ${tab === 'events' ? 'active' : ''}`} onClick={() => setTab('events')}>Event Chart</button>
          <button type="button" className={`pill-btn ${tab === 'notices' ? 'active' : ''}`} onClick={() => setTab('notices')}>Notice Board</button>
          <button type="button" className={`pill-btn ${tab === 'clubs' ? 'active' : ''}`} onClick={() => setTab('clubs')}>Clubs & Societies</button>
          <button type="button" className={`pill-btn ${tab === 'rsvps' ? 'active' : ''}`} onClick={() => setTab('rsvps')}>My RSVPs ({myRsvps.filter((r) => r.status === 'confirmed').length})</button>
        </div>
      </div>

      {tab === 'events' && (
        <>
          <div className="card" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div className="pill-row">
              {['all', 'technical', 'cultural', 'sports', 'workshop', 'academic'].map((t) => (
                <button key={t} type="button" className={`pill-btn ${typeFilter === t ? 'active' : ''}`} onClick={() => setTypeFilter(t)} style={{ textTransform: 'capitalize' }}>
                  {t}
                </button>
              ))}
            </div>
            <input className="input" style={{ maxWidth: 260 }} placeholder="Filter by title or venue..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>

          <div className="grid-3">
            {events.map((ev) => (
              <article key={ev.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span className="badge" style={{ textTransform: 'uppercase' }}>{ev.event_type}</span>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => toggleSave('event', ev.id)}>
                      <Bookmark size={14} fill={isSaved('event', ev.id) ? '#34d399' : 'none'} />
                    </button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReportTarget({ type: 'event', id: ev.id, label: ev.title })}>
                      <Flag size={13} />
                    </button>
                  </div>
                </div>
                <h3 style={{ margin: 0 }}>{ev.title}</h3>
                <div style={{ fontSize: '0.8rem', color: 'var(--emerald-bright)' }}>{ev.organizer_label}</div>
                <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--text-secondary)' }}>{ev.description}</p>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: 4 }}>
                  <span><Calendar size={13} style={{ verticalAlign: 'middle' }} /> {new Date(ev.start_date).toLocaleString()}</span>
                  <span><MapPin size={13} style={{ verticalAlign: 'middle' }} /> {ev.venue}</span>
                  <span><Users size={13} style={{ verticalAlign: 'middle' }} /> {ev.participant_count}{ev.max_participants ? ` / ${ev.max_participants}` : ''} registered</span>
                </div>
                {ev.registration_instructions && (
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>{ev.registration_instructions}</div>
                )}
                <button
                  type="button"
                  onClick={() => toggleRsvp(ev)}
                  className={`btn btn-sm ${ev.is_registered ? 'btn-secondary' : 'btn-primary'}`}
                  style={{ marginTop: 'auto' }}
                >
                  {ev.is_registered ? 'Registered ✓ (Cancel)' : 'RSVP Now'}
                </button>
              </article>
            ))}
            {events.length === 0 && (
              <div className="card" style={{ gridColumn: '1 / -1' }}>
                <EmptyState
                  title="Looks like there are no upcoming events."
                  message="No events match your current filter. Check back soon or browse student clubs!"
                />
              </div>
            )}
          </div>
        </>
      )}

      {tab === 'notices' && (
        <div className="grid-2">
          {notices.length === 0 && (
            <div className="card" style={{ gridColumn: '1 / -1' }}>
              <EmptyState
                title="Nothing here for now!"
                message="No announcements or circulars have been posted yet."
              />
            </div>
          )}
          {notices.map((n) => (
            <div key={n.id} className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <span className="badge" style={{ textTransform: 'uppercase' }}>{n.category}</span>
                {n.is_pinned && <span className="badge badge-warn"><Bell size={11} /> Pinned</span>}
              </div>
              <h3 style={{ margin: '6px 0' }}>{n.title}</h3>
              <p style={{ margin: '0 0 8px', color: 'var(--text-secondary)', fontSize: '0.88rem' }}>{n.content}</p>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                Source: {n.source} • {new Date(n.published_at).toLocaleDateString()}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'clubs' && (
        <div className="grid-2">
          {clubs.map((c) => (
            <div key={c.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="badge">{c.category}</span>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{c.members_count} members</span>
              </div>
              <h3 style={{ margin: 0 }}>{c.name}</h3>
              <div style={{ color: 'var(--emerald-bright)', fontSize: '0.85rem' }}>{c.tagline}</div>
              <p style={{ margin: 0, fontSize: '0.86rem', color: 'var(--text-secondary)' }}>{c.description}</p>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                Schedule: {c.meeting_schedule} • Contact: {c.lead_contact}
              </div>
              <button
                type="button"
                disabled={c.is_member}
                className={`btn btn-sm ${c.is_member ? 'btn-secondary' : 'btn-primary'}`}
                onClick={() => joinClub(c.id)}
              >
                {c.is_member ? 'Member ✓' : 'Join Club'}
              </button>
            </div>
          ))}
        </div>
      )}

      {tab === 'rsvps' && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>My Event Registrations</h3>
          {myRsvps.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)' }}>You haven't registered for any events yet.</p>
          ) : (
            <div className="grid-2">
              {myRsvps.map((r) => (
                <div key={r.id} style={{ padding: 14, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <strong>{r.event_title}</strong>
                    <span className={`badge ${r.status === 'confirmed' ? '' : 'badge-danger'}`}>{r.status}</span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                    {r.event_venue} • {new Date(r.event_start).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <ReportModal target={reportTarget} onClose={() => setReportTarget(null)} />
    </div>
  );
}
