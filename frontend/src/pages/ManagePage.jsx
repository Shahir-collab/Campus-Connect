import React, { useCallback, useEffect, useState } from 'react';
import { BarChart3, Check, Shield, Sparkles, X } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function ManagePage() {
  const { user, showToast } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [mlStats, setMlStats] = useState(null);
  const [enquiries, setEnquiries] = useState([]);
  const [myHostels, setMyHostels] = useState([]);
  const [myPlaces, setMyPlaces] = useState([]);
  const [analyticsByPlace, setAnalyticsByPlace] = useState({});

  const [hostelForm, setHostelForm] = useState({
    name: '', description: '', address: '', area: 'Pulincunnu',
    hostel_type: 'mens', room_type: 'shared', price_per_month: 6000,
    total_rooms: 15, available_rooms: 5, amenities: 'WiFi, Mess',
    contact_phone: '', contact_email: '',
  });
  const [placeForm, setPlaceForm] = useState({
    name: '', category: 'cafe', description: '', address: 'Pulincunnu',
    latitude: '9.462000', longitude: '76.439000', phone: '',
  });
  const [eventForm, setEventForm] = useState({
    title: '', description: '', event_type: 'technical', organizer_label: 'CUCEK Student Org',
    venue: 'CUCEK Auditorium', start_date: '2027-02-01T10:00', end_date: '2027-02-01T16:00',
    max_participants: 100, contact_email: 'events@ug.cusat.ac.in', contact_phone: '9847011223',
  });
  const [noticeForm, setNoticeForm] = useState({ title: '', content: '', category: 'circular', source: 'CUCEK Organizer', is_pinned: false });
  const [replyDrafts, setReplyDrafts] = useState({});

  const loadWorkspace = useCallback(async () => {
    if (!user) return;
    try {
      if (user.user_type === 'admin') {
        const [dash, ml] = await Promise.all([
          api.get('/moderation/dashboard/'),
          api.get('/recommendations/monitor/'),
        ]);
        setDashboard(dash);
        setMlStats(ml);
      }
      if (user.user_type === 'hostel_owner' || user.user_type === 'admin') {
        const [enqs, hList] = await Promise.all([
          api.get('/hostels/enquiries/'),
          api.get('/hostels/?include_inactive=1'),
        ]);
        setEnquiries(enqs || []);
        setMyHostels((hList?.results || hList || []).filter((h) => user.user_type === 'admin' || h.owner === user.id));
      }
      if (['business_owner', 'business', 'admin'].includes(user.user_type)) {
        const pList = await api.get('/maps/businesses/?include_inactive=1');
        const mine = (pList?.results || pList || []).filter((p) => user.user_type === 'admin' || p.owner === user.id);
        setMyPlaces(mine);
      }
    } catch {
      // ignore
    }
  }, [user]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  if (!user) {
    return (
      <div className="container" style={{ paddingTop: 40 }}>
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          Sign in as a Partner or Moderator to access the management workspace.
        </div>
      </div>
    );
  }

  const verifyDecision = async (uid, decision) => {
    try {
      await api.patch(`/moderation/verifications/${uid}/`, { decision });
      showToast(`Partner ${decision}d.`);
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const resolveReport = async (id, removeTarget) => {
    try {
      await api.patch(`/moderation/reports/${id}/`, {
        status: 'resolved',
        remove_target: removeTarget,
        resolution_note: removeTarget ? 'Removed by moderator' : 'Reviewed and resolved',
      });
      showToast('Report resolved and logged in audit log.');
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const suspendUser = async (uid) => {
    try {
      await api.post(`/moderation/users/${uid}/suspend/`, { suspend: true, reason: 'Moderated by admin' });
      showToast('Account suspended & logged.');
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const updateDeposit = async (amt) => {
    try {
      await api.patch('/moderation/settings/', { booking_deposit_amount: Number(amt) });
      showToast(`Booking deposit updated to ₹${amt}.`);
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const createHostel = async (e) => {
    e.preventDefault();
    try {
      await api.post('/hostels/', {
        ...hostelForm,
        price_per_month: Number(hostelForm.price_per_month),
        amenities: hostelForm.amenities.split(',').map((s) => s.trim()).filter(Boolean),
      });
      showToast('Hostel saved!');
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const toggleHostelActive = async (h) => {
    try {
      if (h.is_active) await api.del(`/hostels/${h.id}/`);
      else await api.patch(`/hostels/${h.id}/`, { is_active: true });
      showToast(h.is_active ? 'Hostel deactivated.' : 'Hostel reactivated.');
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const replyEnquiry = async (id) => {
    try {
      await api.patch(`/hostels/enquiries/${id}/`, { owner_reply: replyDrafts[id] || 'Rooms are available for visit.', status: 'replied' });
      showToast('Reply sent to student!');
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const createPlace = async (e) => {
    e.preventDefault();
    try {
      await api.post('/maps/businesses/', placeForm);
      showToast('Place profile saved!');
      loadWorkspace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const loadAnalytics = async (pid) => {
    try {
      const res = await api.get(`/maps/businesses/${pid}/analytics/`);
      setAnalyticsByPlace((a) => ({ ...a, [pid]: res }));
    } catch (err) {
      showToast(err.message);
    }
  };

  const createEvent = async (e) => {
    e.preventDefault();
    try {
      await api.post('/events/', eventForm);
      showToast('Event published!');
    } catch (err) {
      showToast(err.message);
    }
  };

  const createNotice = async (e) => {
    e.preventDefault();
    try {
      await api.post('/events/notices/', noticeForm);
      showToast('Notice posted to CUCEK board!');
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 24 }}>
      <div>
        <span className="badge"><Shield size={12} /> {user.user_type.replace('_', ' ').toUpperCase()} WORKSPACE</span>
        <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '8px 0 4px' }}>
          Partner & Moderation Hub
        </h1>
      </div>

      {/* Admin Moderation Dashboard */}
      {user.user_type === 'admin' && dashboard && (
        <>
          <div className="grid-4">
            <div className="card"><div className="label">Pending Verifications</div><strong style={{ fontSize: '1.8rem', color: '#34d399' }}>{dashboard.stats.pending_verifications}</strong></div>
            <div className="card"><div className="label">Open Reports</div><strong style={{ fontSize: '1.8rem', color: '#fcd34d' }}>{dashboard.stats.open_reports}</strong></div>
            <div className="card"><div className="label">Active Hostels / Deals</div><strong style={{ fontSize: '1.8rem' }}>{dashboard.stats.active_hostels} / {dashboard.stats.active_deals}</strong></div>
            <div className="card"><div className="label">Suspended Accounts</div><strong style={{ fontSize: '1.8rem', color: '#fca5a5' }}>{dashboard.stats.suspended_users}</strong></div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h3 style={{ marginTop: 0 }}>Pending Partner & Student Verifications</h3>
              {dashboard.pending_verifications.map((u) => (
                <div key={u.id} style={{ padding: 10, borderRadius: 8, background: '#08100b', marginBottom: 8, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <strong>{u.username}</strong> ({u.user_type})<br />
                    <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{u.email} • {u.college_id}</span>
                  </div>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => verifyDecision(u.id, 'approve')}><Check size={13} /> Approve</button>
                    <button type="button" className="btn btn-danger btn-sm" onClick={() => verifyDecision(u.id, 'reject')}><X size={13} /> Reject</button>
                  </div>
                </div>
              ))}
              {dashboard.pending_verifications.length === 0 && <p style={{ color: 'var(--text-muted)' }}>No pending verification requests.</p>}
            </div>

            <div className="card">
              <h3 style={{ marginTop: 0 }}>Reported Content Queue</h3>
              {dashboard.reports.map((r) => (
                <div key={r.id} style={{ padding: 10, borderRadius: 8, background: '#08100b', marginBottom: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <strong>{r.target_type} #{r.target_id}</strong>
                    <span className="badge badge-warn">{r.status}</span>
                  </div>
                  <p style={{ margin: '4px 0', fontSize: '0.82rem' }}>{r.reason}: {r.details}</p>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button type="button" className="btn btn-danger btn-sm" onClick={() => resolveReport(r.id, true)}>Remove Target</button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => resolveReport(r.id, false)}>Resolve Only</button>
                    {r.target_type === 'user' && (
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => suspendUser(r.target_id)}>Suspend User</button>
                    )}
                  </div>
                </div>
              ))}
              {dashboard.reports.length === 0 && <p style={{ color: 'var(--text-muted)' }}>All reports resolved.</p>}
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Sparkles size={17} color="#34d399" /> AI/ML Quality & Bias Monitor (FR-48)
              </h3>
              {mlStats && (
                <div style={{ fontSize: '0.85rem', display: 'flex', flexDirection: 'column', gap: 6 }}>
                  <div>CTR: <strong>{mlStats.ctr}</strong> • Save Rate: <strong>{mlStats.save_rate}</strong> • Dismiss Rate: <strong>{mlStats.dismiss_rate}</strong></div>
                  <div>Average Data Freshness: <strong>{mlStats.avg_listing_age_days} days</strong></div>
                  <div>Sensitive Attributes Used: <strong style={{ color: '#34d399' }}>{String(mlStats.sensitive_attributes_used)}</strong></div>
                  <div>Hostel Coverage: {JSON.stringify(mlStats.hostel_type_coverage)}</div>
                </div>
              )}
              <div style={{ marginTop: 14, display: 'flex', gap: 8, alignItems: 'center' }}>
                <span style={{ fontSize: '0.84rem' }}>Configurable Deposit (₹):</span>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => updateDeposit(500)}>₹500</button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => updateDeposit(1000)}>₹1,000</button>
              </div>
            </div>

            <div className="card">
              <h3 style={{ marginTop: 0 }}>Immutable Audit Log (FR-66)</h3>
              <div style={{ maxHeight: 240, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 6 }}>
                {dashboard.audit_logs.map((lg) => (
                  <div key={lg.id} style={{ fontSize: '0.78rem', padding: 8, borderRadius: 6, background: '#08100b' }}>
                    <strong style={{ color: '#34d399' }}>{lg.actor_username}</strong> → {lg.action} ({lg.target_type} #{lg.target_id})
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}

      {/* Hostel Owner Section */}
      {(user.user_type === 'hostel_owner' || user.user_type === 'admin') && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>My Hostels & Enquiries</h3>
            {myHostels.map((h) => (
              <div key={h.id} style={{ padding: 10, borderRadius: 8, background: '#08100b', marginBottom: 8, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <strong>{h.name}</strong> ({h.is_verified ? 'Verified' : 'Unverified'}) • ₹{h.price_per_month}
                </div>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => toggleHostelActive(h)}>
                  {h.is_active ? 'Deactivate' : 'Reactivate'}
                </button>
              </div>
            ))}
            <h4 style={{ marginBottom: 8 }}>Student Enquiries</h4>
            {enquiries.map((eq) => (
              <div key={eq.id} style={{ padding: 10, borderRadius: 8, background: '#08100b', marginBottom: 8 }}>
                <div style={{ fontSize: '0.84rem' }}><strong>{eq.student_username}</strong> → {eq.hostel_name}: "{eq.message}" ({eq.status})</div>
                <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
                  <input className="input" placeholder="Reply to student..." value={replyDrafts[eq.id] || ''} onChange={(e) => setReplyDrafts({ ...replyDrafts, [eq.id]: e.target.value })} />
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => replyEnquiry(eq.id)}>Reply</button>
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={createHostel} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h3 style={{ marginTop: 0 }}>Create Hostel Listing</h3>
            <input className="input" required placeholder="Hostel Name" value={hostelForm.name} onChange={(e) => setHostelForm({ ...hostelForm, name: e.target.value })} />
            <textarea className="textarea" rows={2} required placeholder="Description" value={hostelForm.description} onChange={(e) => setHostelForm({ ...hostelForm, description: e.target.value })} />
            <input className="input" required placeholder="Address in Pulincunnu" value={hostelForm.address} onChange={(e) => setHostelForm({ ...hostelForm, address: e.target.value })} />
            <div className="grid-3" style={{ gap: 8 }}>
              <input className="input" type="number" required placeholder="Rent" value={hostelForm.price_per_month} onChange={(e) => setHostelForm({ ...hostelForm, price_per_month: e.target.value })} />
              <input className="input" type="number" required placeholder="Total" value={hostelForm.total_rooms} onChange={(e) => setHostelForm({ ...hostelForm, total_rooms: e.target.value })} />
              <input className="input" type="number" required placeholder="Available" value={hostelForm.available_rooms} onChange={(e) => setHostelForm({ ...hostelForm, available_rooms: e.target.value })} />
            </div>
            <div className="grid-2" style={{ gap: 8 }}>
              <input className="input" required placeholder="Contact phone" value={hostelForm.contact_phone} onChange={(e) => setHostelForm({ ...hostelForm, contact_phone: e.target.value })} />
              <input className="input" type="email" required placeholder="Contact email" value={hostelForm.contact_email} onChange={(e) => setHostelForm({ ...hostelForm, contact_email: e.target.value })} />
            </div>
            <button type="submit" className="btn btn-primary">Save Hostel</button>
          </form>
        </div>
      )}

      {/* Business Owner Section */}
      {['business_owner', 'business', 'admin'].includes(user.user_type) && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>My Local Places & Aggregated Analytics (No PII)</h3>
            {myPlaces.map((p) => (
              <div key={p.id} style={{ padding: 10, borderRadius: 8, background: '#08100b', marginBottom: 8 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong>{p.name} ({p.is_verified ? 'Verified' : 'Unverified'})</strong>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => loadAnalytics(p.id)}>
                    <BarChart3 size={13} /> View Metrics
                  </button>
                </div>
                {analyticsByPlace[p.id] && (
                  <div style={{ fontSize: '0.8rem', color: '#34d399', marginTop: 5 }}>
                    Views: {analyticsByPlace[p.id].views} • Saves: {analyticsByPlace[p.id].saves} • Reviews: {analyticsByPlace[p.id].review_count}
                  </div>
                )}
              </div>
            ))}
          </div>

          <form onSubmit={createPlace} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h3 style={{ marginTop: 0 }}>Add Local Place Profile</h3>
            <input className="input" required placeholder="Business / Place Name" value={placeForm.name} onChange={(e) => setPlaceForm({ ...placeForm, name: e.target.value })} />
            <select className="select" value={placeForm.category} onChange={(e) => setPlaceForm({ ...placeForm, category: e.target.value })}>
              <option value="food">Food & Mess</option>
              <option value="cafe">Cafe</option>
              <option value="stationery">Stationery</option>
              <option value="groceries">Groceries</option>
              <option value="health">Health</option>
              <option value="recreation">Recreation</option>
            </select>
            <textarea className="textarea" rows={2} placeholder="Description" value={placeForm.description} onChange={(e) => setPlaceForm({ ...placeForm, description: e.target.value })} />
            <input className="input" required placeholder="Address" value={placeForm.address} onChange={(e) => setPlaceForm({ ...placeForm, address: e.target.value })} />
            <button type="submit" className="btn btn-primary">Save Place Profile</button>
          </form>
        </div>
      )}

      {/* Event Organizer Section */}
      {(user.user_type === 'event_organizer' || user.user_type === 'admin') && (
        <div className="grid-2">
          <form onSubmit={createEvent} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h3 style={{ marginTop: 0 }}>Publish Campus Event</h3>
            <input className="input" required placeholder="Event Title" value={eventForm.title} onChange={(e) => setEventForm({ ...eventForm, title: e.target.value })} />
            <textarea className="textarea" rows={2} required placeholder="Description" value={eventForm.description} onChange={(e) => setEventForm({ ...eventForm, description: e.target.value })} />
            <div className="grid-2" style={{ gap: 8 }}>
              <input className="input" required placeholder="Venue" value={eventForm.venue} onChange={(e) => setEventForm({ ...eventForm, venue: e.target.value })} />
              <select className="select" value={eventForm.event_type} onChange={(e) => setEventForm({ ...eventForm, event_type: e.target.value })}>
                <option value="technical">Technical</option>
                <option value="cultural">Cultural</option>
                <option value="sports">Sports</option>
                <option value="workshop">Workshop</option>
              </select>
            </div>
            <div className="grid-2" style={{ gap: 8 }}>
              <input className="input" type="datetime-local" required value={eventForm.start_date} onChange={(e) => setEventForm({ ...eventForm, start_date: e.target.value })} />
              <input className="input" type="datetime-local" required value={eventForm.end_date} onChange={(e) => setEventForm({ ...eventForm, end_date: e.target.value })} />
            </div>
            <button type="submit" className="btn btn-primary">Publish Event</button>
          </form>

          <form onSubmit={createNotice} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h3 style={{ marginTop: 0 }}>Post Notice Board Circular</h3>
            <input className="input" required placeholder="Notice Title" value={noticeForm.title} onChange={(e) => setNoticeForm({ ...noticeForm, title: e.target.value })} />
            <select className="select" value={noticeForm.category} onChange={(e) => setNoticeForm({ ...noticeForm, category: e.target.value })}>
              <option value="circular">Student Circular</option>
              <option value="academic">Academic & Timetable</option>
              <option value="exam">Exam Schedule</option>
              <option value="hostel">Hostel & Transport</option>
            </select>
            <textarea className="textarea" rows={3} required placeholder="Notice content..." value={noticeForm.content} onChange={(e) => setNoticeForm({ ...noticeForm, content: e.target.value })} />
            <button type="submit" className="btn btn-secondary">Publish Circular</button>
          </form>
        </div>
      )}
    </div>
  );
}
