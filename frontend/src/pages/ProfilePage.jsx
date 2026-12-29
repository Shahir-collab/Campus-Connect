import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2, Download, LogOut, ShieldAlert, Sparkles, Trash2, User,
} from 'lucide-react';
import { api, setTokens } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function ProfilePage() {
  const { user, setUser, showToast } = useAuth();
  const navigate = useNavigate();

  const [profileForm, setProfileForm] = useState(null);
  const [aiPrefs, setAiPrefs] = useState(null);
  const [appeals, setAppeals] = useState([]);
  const [appealForm, setAppealForm] = useState({ appeal_type: 'content_removal', reason: '' });
  const [verifyId, setVerifyId] = useState('');

  useEffect(() => {
    if (!user) return;
    setProfileForm({
      first_name: user.first_name || '',
      last_name: user.last_name || '',
      phone: user.phone || '',
      college_id: user.college_id || '',
      department: user.department || '',
      semester: user.semester || '',
      bio: user.bio || '',
      notification_preferences: user.notification_preferences || {},
    });
    api.get('/recommendations/preferences/').then(setAiPrefs).catch(() => null);
    api.get('/moderation/appeals/').then(setAppeals).catch(() => null);
  }, [user]);

  if (!user || !profileForm) {
    return (
      <div className="container" style={{ paddingTop: 40 }}>
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <p>Please sign in to manage your CUCEK profile, preferences, and privacy settings.</p>
        </div>
      </div>
    );
  }

  const saveProfile = async (e) => {
    e.preventDefault();
    try {
      const updated = await api.patch('/auth/me/', profileForm);
      setUser(updated);
      showToast('Profile and notification channels saved.');
    } catch (err) {
      showToast(err.message);
    }
  };

  const saveAiPrefs = async (e) => {
    e.preventDefault();
    try {
      const updated = await api.put('/recommendations/preferences/', aiPrefs);
      setAiPrefs(updated);
      setUser({ ...user, personalization_opt_out: updated.personalization_opt_out });
      showToast(updated.personalization_opt_out ? 'Personalization opted out (generic mode active).' : 'AI ranking preferences updated.');
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitStudentVerify = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post('/auth/verify-student/', { college_id: verifyId, cusat_email: user.email });
      setUser(res.user);
      showToast(res.message);
    } catch (err) {
      showToast(err.message);
    }
  };

  const exportPersonalData = async () => {
    try {
      const data = await api.get('/auth/me/export/');
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cucek_campus_connect_${user.username}_data.json`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Personal data exported.');
    } catch (err) {
      showToast(err.message);
    }
  };

  const revokeAllSessions = async () => {
    try {
      await api.post('/auth/sessions/revoke-all/', {});
      setTokens(null);
      setUser(null);
      showToast('All active sessions ended. Please sign in again.');
      navigate('/login');
    } catch (err) {
      showToast(err.message);
    }
  };

  const deleteAccount = async () => {
    if (!window.confirm('Permanently delete your account and anonymize personal data per retention policy?')) return;
    try {
      await api.del('/auth/me/');
      setTokens(null);
      setUser(null);
      showToast('Account deleted and PII anonymized.');
      navigate('/');
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitAppeal = async (e) => {
    e.preventDefault();
    try {
      await api.post('/moderation/appeals/', appealForm);
      setAppealForm({ appeal_type: 'content_removal', reason: '' });
      const updated = await api.get('/moderation/appeals/');
      setAppeals(updated);
      showToast('Appeal submitted to moderation.');
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 22 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <span className="badge" style={{ textTransform: 'capitalize' }}>{user.user_type.replace('_', ' ')}</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '6px 0 4px' }}>
            {user.display_name || user.username}
          </h1>
          <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <span>{user.email}</span>
            <span>•</span>
            <span>Auth: {user.auth_provider}</span>
            <span>•</span>
            <span>
              Verification: <strong style={{ color: user.is_student_verified || user.is_partner_verified ? '#34d399' : '#fcd34d' }}>
                {user.verification_status}
              </strong>
            </span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={exportPersonalData}>
            <Download size={14} /> Export My Data
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={revokeAllSessions}>
            <LogOut size={14} /> End All Sessions
          </button>
          <button type="button" className="btn btn-danger btn-sm" onClick={deleteAccount}>
            <Trash2 size={14} /> Delete Account
          </button>
        </div>
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <form onSubmit={saveProfile} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
            <User size={17} color="#34d399" /> Profile & Notification Channels
          </h3>
          <div className="grid-2" style={{ gap: 10 }}>
            <div>
              <label className="label">First Name</label>
              <input className="input" value={profileForm.first_name} onChange={(e) => setProfileForm({ ...profileForm, first_name: e.target.value })} />
            </div>
            <div>
              <label className="label">Last Name</label>
              <input className="input" value={profileForm.last_name} onChange={(e) => setProfileForm({ ...profileForm, last_name: e.target.value })} />
            </div>
          </div>
          <div className="grid-2" style={{ gap: 10 }}>
            <div>
              <label className="label">Department</label>
              <input className="input" value={profileForm.department} onChange={(e) => setProfileForm({ ...profileForm, department: e.target.value })} />
            </div>
            <div>
              <label className="label">Semester / Batch</label>
              <input className="input" value={profileForm.semester} onChange={(e) => setProfileForm({ ...profileForm, semester: e.target.value })} />
            </div>
          </div>
          <div className="grid-2" style={{ gap: 10 }}>
            <div>
              <label className="label">Phone</label>
              <input className="input" value={profileForm.phone} onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })} />
            </div>
            <div>
              <label className="label">CUCEK College ID</label>
              <input className="input" value={profileForm.college_id} onChange={(e) => setProfileForm({ ...profileForm, college_id: e.target.value })} />
            </div>
          </div>

          <div style={{ padding: 12, borderRadius: 10, background: '#08100b', display: 'flex', flexDirection: 'column', gap: 8 }}>
            <strong style={{ fontSize: '0.84rem', color: 'var(--emerald-bright)' }}>Notification Channels (FR-51)</strong>
            {[
              ['in_app', 'In-App Alerts'],
              ['email', 'Email Notifications'],
              ['booking_updates', 'Hostel Booking & Enquiry Updates'],
              ['event_reminders', 'Event Reminders'],
              ['saved_searches', 'Saved Search Matches'],
            ].map(([key, lbl]) => (
              <label key={key} style={{ fontSize: '0.83rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                <input
                  type="checkbox"
                  checked={Boolean(profileForm.notification_preferences?.[key])}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      notification_preferences: { ...profileForm.notification_preferences, [key]: e.target.checked },
                    })
                  }
                />
                {lbl}
              </label>
            ))}
          </div>
          <button type="submit" className="btn btn-primary">Save Profile & Preferences</button>
        </form>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          {aiPrefs && (
            <form onSubmit={saveAiPrefs} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Sparkles size={17} color="#34d399" /> AI Recommendation Controls (FR-46, FR-47)
              </h3>
              <label style={{ fontSize: '0.84rem', display: 'flex', alignItems: 'center', gap: 8, padding: 10, borderRadius: 10, background: '#08100b' }}>
                <input
                  type="checkbox"
                  checked={Boolean(aiPrefs.personalization_opt_out)}
                  onChange={(e) => setAiPrefs({ ...aiPrefs, personalization_opt_out: e.target.checked })}
                />
                Opt out of personalization (use generic non-personalized popular listings)
              </label>
              <div className="grid-2" style={{ gap: 10 }}>
                <div>
                  <label className="label">Max Hostel Budget (INR)</label>
                  <input className="input" type="number" value={aiPrefs.preferred_price_range_max} onChange={(e) => setAiPrefs({ ...aiPrefs, preferred_price_range_max: e.target.value })} />
                </div>
                <div>
                  <label className="label">Max Distance from CUCEK (km)</label>
                  <input className="input" type="number" step="0.5" value={aiPrefs.max_distance_km} onChange={(e) => setAiPrefs({ ...aiPrefs, max_distance_km: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="label">Preferred Amenities (comma-separated)</label>
                <input
                  className="input"
                  value={(aiPrefs.preferred_amenities || []).join(', ')}
                  onChange={(e) => setAiPrefs({ ...aiPrefs, preferred_amenities: e.target.value.split(',').map((s) => s.trim()).filter(Boolean) })}
                />
              </div>
              <p style={{ margin: 0, fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Privacy guarantee: No sensitive personal attributes are collected or used in ranking.
              </p>
              <button type="submit" className="btn btn-primary btn-sm">Update AI Preferences</button>
            </form>
          )}

          {!user.is_student_verified && user.user_type === 'student' && (
            <form onSubmit={submitStudentVerify} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <h4 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 6 }}>
                <CheckCircle2 size={16} color="#34d399" /> Verify CUCEK Student ID (FR-05)
              </h4>
              <input className="input" required placeholder="CUCEK Admission / Register ID" value={verifyId} onChange={(e) => setVerifyId(e.target.value)} />
              <button type="submit" className="btn btn-secondary btn-sm">Submit for Verification</button>
            </form>
          )}

          <form onSubmit={submitAppeal} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h4 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 6 }}>
              <ShieldAlert size={16} color="#fcd34d" /> Moderation Appeals (FR-65)
            </h4>
            <select className="select" value={appealForm.appeal_type} onChange={(e) => setAppealForm({ ...appealForm, appeal_type: e.target.value })}>
              <option value="content_removal">Content Removal Appeal</option>
              <option value="suspension">Account Suspension Appeal</option>
            </select>
            <textarea className="textarea" rows={2} required placeholder="Explain why moderation decision should be reconsidered..." value={appealForm.reason} onChange={(e) => setAppealForm({ ...appealForm, reason: e.target.value })} />
            <button type="submit" className="btn btn-secondary btn-sm">Submit Appeal</button>
            {appeals.map((a) => (
              <div key={a.id} style={{ padding: 8, borderRadius: 8, background: '#08100b', fontSize: '0.8rem' }}>
                <strong>{a.appeal_type}</strong> — <span className="badge">{a.status}</span> {a.admin_response && `(${a.admin_response})`}
              </div>
            ))}
          </form>
        </div>
      </div>
    </div>
  );
}
