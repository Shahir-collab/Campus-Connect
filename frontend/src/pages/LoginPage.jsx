import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { KeyRound, Mail, ShieldCheck, UserPlus, X } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import cucekGate from '../assets/cucek-gate.jpg';
import mascotEmblem from '../assets/mascot/meenkothi-emblem.webp';
import MascotLogo from '../components/MascotBrand';

export default function LoginPage() {
  const { login, register, googleLogin, showToast } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState('login'); // login | register | reset
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  // Registration state
  const [regForm, setRegForm] = useState({
    username: '',
    email: '',
    password: '',
    password_confirm: '',
    first_name: '',
    last_name: '',
    user_type: 'student',
    department: 'Computer Science & Engineering',
    semester: 'S4',
    college_id: '',
    phone: '',
  });

  // Google Gmail chooser modal
  const [gmailModalOpen, setGmailModalOpen] = useState(false);
  const [gmailEmail, setGmailEmail] = useState('');
  const [gmailName, setGmailName] = useState('');

  // Password reset state
  const [resetEmail, setResetEmail] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [resetStage, setResetStage] = useState('request');

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await login(identifier, password);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await register(regForm);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleGoogleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await googleLogin({ email: gmailEmail, name: gmailName });
      setGmailModalOpen(false);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const quickDemoLogin = async (u, p) => {
    setError('');
    setBusy(true);
    try {
      await login(u, p);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleResetRequest = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const res = await api.post('/auth/password-reset/', { email: resetEmail }, { auth: false });
      if (res.reset_token) setResetToken(res.reset_token);
      setResetStage('confirm');
      showToast(res.message);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleResetConfirm = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const res = await api.post('/auth/password-reset/confirm/', {
        token: resetToken,
        new_password: newPassword,
      }, { auth: false });
      showToast(res.message);
      setMode('login');
      setResetStage('request');
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 36 }}>
      <div
        className="grid-2"
        style={{
          border: '1px solid var(--border-strong)',
          borderRadius: 24,
          overflow: 'hidden',
          background: 'var(--bg-card)',
          boxShadow: '0 26px 70px rgba(0,0,0,0.65)',
          gap: 0,
        }}
      >
        {/* Left CUCEK Showcase Panel */}
        <div style={{ position: 'relative', minHeight: 480, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', padding: 34 }}>
          <img
            src={cucekGate}
            alt="CUCEK Main Gate"
            style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(0.45)' }}
          />
          <div
            style={{
              position: 'absolute', inset: 0,
              background: 'linear-gradient(180deg, rgba(4,12,8,0.75) 0%, rgba(3,8,5,0.94) 100%)',
            }}
          />
          <div style={{ position: 'relative', zIndex: 2 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, marginBottom: 14 }}>
              <MascotLogo variant="horizontal" subtitle="Pulincunnu • Kuttanad" />
              <img
                src={mascotEmblem}
                alt="Meenkothi Mascot"
                style={{ width: 84, height: 84, objectFit: 'contain' }}
              />
            </div>
            <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.15rem', margin: '10px 0 10px' }}>
              Your Student Pass to Pulincunnu Life
            </h1>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.94rem', maxWidth: 420 }}>
              One dark-emerald student companion for hostels, peer reviews, second-hand textbooks, local Kuttanad discovery, and campus events.
            </p>
          </div>

          <div style={{ position: 'relative', zIndex: 2, display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ fontSize: '0.78rem', color: 'var(--emerald-bright)', fontWeight: 700, textTransform: 'uppercase' }}>
              Quick Demo Access (CUCEK Seed Accounts)
            </div>
            <div className="pill-row">
              <button type="button" className="pill-btn" onClick={() => quickDemoLogin('arjun_cse', 'Student@123')}>
                Student (Arjun CSE)
              </button>
              <button type="button" className="pill-btn" onClick={() => quickDemoLogin('sh_warden', 'Owner@1234')}>
                Hostel Owner
              </button>
              <button type="button" className="pill-btn" onClick={() => quickDemoLogin('mc_books', 'Vendor@123')}>
                Local Vendor
              </button>
              <button type="button" className="pill-btn" onClick={() => quickDemoLogin('ieee_cucek', 'Events@123')}>
                Event Organizer
              </button>
              <button type="button" className="pill-btn" onClick={() => quickDemoLogin('admin', 'Admin@1234')}>
                Moderator
              </button>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div style={{ padding: 34, display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div className="pill-row">
            <button type="button" className={`pill-btn ${mode === 'login' ? 'active' : ''}`} onClick={() => { setMode('login'); setError(''); }}>
              Sign In
            </button>
            <button type="button" className={`pill-btn ${mode === 'register' ? 'active' : ''}`} onClick={() => { setMode('register'); setError(''); }}>
              Create Account
            </button>
            <button type="button" className={`pill-btn ${mode === 'reset' ? 'active' : ''}`} onClick={() => { setMode('reset'); setError(''); }}>
              Recover Access
            </button>
          </div>

          <button type="button" className="btn btn-google" onClick={() => { setError(''); setGmailModalOpen(true); }}>
            <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
              <path fill="#EA4335" d="M12 10.2v3.9h5.4c-.2 1.3-1.5 3.9-5.4 3.9-3.3 0-6-2.7-6-6s2.7-6 6-6c1.9 0 3.1.8 3.8 1.5l2.6-2.5C16.8 3.5 14.6 2.5 12 2.5 6.8 2.5 2.5 6.8 2.5 12s4.3 9.5 9.5 9.5c5.5 0 9.1-3.8 9.1-9.2 0-.6-.1-1.1-.2-1.6H12z" />
            </svg>
            Continue with Google / Gmail
          </button>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10, color: 'var(--text-muted)', fontSize: '0.8rem' }}>
            <div style={{ flex: 1, height: 1, background: 'var(--border-subtle)' }} />
            <span>OR USE CAMPUS CREDENTIALS</span>
            <div style={{ flex: 1, height: 1, background: 'var(--border-subtle)' }} />
          </div>

          {error && (
            <div style={{ padding: 12, borderRadius: 10, background: 'var(--danger-soft)', border: '1px solid rgba(239,68,68,0.4)', color: '#fca5a5', fontSize: '0.86rem' }}>
              {error}
            </div>
          )}

          {mode === 'login' && (
            <form onSubmit={handleLoginSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div>
                <label className="label">Username or Email (@gmail.com / @ug.cusat.ac.in)</label>
                <input
                  className="input"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="arjun_cse or arjun.k@ug.cusat.ac.in"
                />
              </div>
              <div>
                <label className="label">Password</label>
                <input
                  className="input"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                />
              </div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <Mail size={17} /> {busy ? 'Signing in...' : 'Sign In to CUCEK Connect'}
              </button>
            </form>
          )}

          {mode === 'register' && (
            <form onSubmit={handleRegisterSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div className="grid-2" style={{ gap: 12 }}>
                <div>
                  <label className="label">First Name</label>
                  <input className="input" required value={regForm.first_name} onChange={(e) => setRegForm({ ...regForm, first_name: e.target.value })} />
                </div>
                <div>
                  <label className="label">Last Name</label>
                  <input className="input" value={regForm.last_name} onChange={(e) => setRegForm({ ...regForm, last_name: e.target.value })} />
                </div>
              </div>
              <div className="grid-2" style={{ gap: 12 }}>
                <div>
                  <label className="label">Username</label>
                  <input className="input" required value={regForm.username} onChange={(e) => setRegForm({ ...regForm, username: e.target.value })} placeholder="e.g. ananya_it" />
                </div>
                <div>
                  <label className="label">Account Role</label>
                  <select className="select" value={regForm.user_type} onChange={(e) => setRegForm({ ...regForm, user_type: e.target.value })}>
                    <option value="student">CUCEK Student</option>
                    <option value="hostel_owner">Hostel Owner / Manager</option>
                    <option value="business_owner">Local Business / Vendor</option>
                    <option value="event_organizer">Event Organizer / Club</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="label">Email (use @ug.cusat.ac.in for instant student verification)</label>
                <input className="input" type="email" required value={regForm.email} onChange={(e) => setRegForm({ ...regForm, email: e.target.value })} placeholder="name@gmail.com or name@ug.cusat.ac.in" />
              </div>
              <div className="grid-2" style={{ gap: 12 }}>
                <div>
                  <label className="label">Department / Branch</label>
                  <select className="select" value={regForm.department} onChange={(e) => setRegForm({ ...regForm, department: e.target.value })}>
                    <option>Computer Science & Engineering</option>
                    <option>Information Technology</option>
                    <option>Electronics & Communication</option>
                    <option>Electrical & Electronics</option>
                    <option>Mechanical Engineering</option>
                    <option>Civil Engineering</option>
                    <option>MCA</option>
                  </select>
                </div>
                <div>
                  <label className="label">CUCEK Admission / College ID</label>
                  <input className="input" value={regForm.college_id} onChange={(e) => setRegForm({ ...regForm, college_id: e.target.value })} placeholder="Optional (e.g. CUCEK25CS012)" />
                </div>
              </div>
              <div className="grid-2" style={{ gap: 12 }}>
                <div>
                  <label className="label">Password (min 8 chars)</label>
                  <input className="input" type="password" required minLength={8} value={regForm.password} onChange={(e) => setRegForm({ ...regForm, password: e.target.value })} />
                </div>
                <div>
                  <label className="label">Confirm Password</label>
                  <input className="input" type="password" required minLength={8} value={regForm.password_confirm} onChange={(e) => setRegForm({ ...regForm, password_confirm: e.target.value })} />
                </div>
              </div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <UserPlus size={17} /> {busy ? 'Creating Account...' : 'Create Account'}
              </button>
            </form>
          )}

          {mode === 'reset' && (
            resetStage === 'request' ? (
              <form onSubmit={handleResetRequest} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div>
                  <label className="label">Registered Email or Username</label>
                  <input className="input" required value={resetEmail} onChange={(e) => setResetEmail(e.target.value)} placeholder="arjun.k@ug.cusat.ac.in" />
                </div>
                <button type="submit" className="btn btn-primary">
                  <KeyRound size={17} /> Generate Recovery Token
                </button>
              </form>
            ) : (
              <form onSubmit={handleResetConfirm} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div>
                  <label className="label">Recovery Token</label>
                  <input className="input" required value={resetToken} onChange={(e) => setResetToken(e.target.value)} />
                </div>
                <div>
                  <label className="label">New Password (min 8 chars)</label>
                  <input className="input" type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
                </div>
                <button type="submit" className="btn btn-primary">Reset Password</button>
              </form>
            )
          )}
        </div>
      </div>

      {/* Gmail / Google Login Modal */}
      {gmailModalOpen && (
        <div className="modal-backdrop" onClick={() => setGmailModalOpen(false)}>
          <div className="modal-panel" style={{ maxWidth: 460 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
                <ShieldCheck size={20} color="#34d399" /> Sign in with Google / Gmail
              </h3>
              <button type="button" onClick={() => setGmailModalOpen(false)} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', marginTop: 0 }}>
              Enter your <strong>@gmail.com</strong> or <strong>@ug.cusat.ac.in</strong> Google account to sign in or automatically create your CUCEK student profile.
            </p>
            <form onSubmit={handleGoogleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div>
                <label className="label">Gmail / Google Email</label>
                <input
                  className="input"
                  type="email"
                  required
                  value={gmailEmail}
                  onChange={(e) => setGmailEmail(e.target.value)}
                  placeholder="yourname@gmail.com"
                />
              </div>
              <div>
                <label className="label">Display Name</label>
                <input
                  className="input"
                  required
                  value={gmailName}
                  onChange={(e) => setGmailName(e.target.value)}
                  placeholder="e.g. Karthik S"
                />
              </div>
              <div className="pill-row">
                <button
                  type="button"
                  className="pill-btn"
                  onClick={() => { setGmailEmail('student.cucek@gmail.com'); setGmailName('Adithya Menon'); }}
                >
                  Fill Sample Gmail
                </button>
                <button
                  type="button"
                  className="pill-btn"
                  onClick={() => { setGmailEmail('lakshmi.s6@ug.cusat.ac.in'); setGmailName('Lakshmi Priya'); }}
                >
                  Fill CUSAT Google Email
                </button>
              </div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? 'Authenticating...' : 'Continue with Google Account'}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
