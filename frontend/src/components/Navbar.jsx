import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Bell, Bookmark, Building2, Calendar, Compass, GraduationCap, Home, LogIn,
  LogOut, Menu, Search, Shield, ShoppingBag, Sparkles, User, Users, X,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import MascotLogo from './MascotBrand';
import EmptyState from './EmptyState';

export default function Navbar() {
  const { user, savedItems, notifications, syncSavedAndNotifications, logout, showToast } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchQ, setSearchQ] = useState('');
  const [searchRes, setSearchRes] = useState(null);
  const [notifOpen, setNotifOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const t = setTimeout(async () => {
      if (searchQ.trim().length < 2) {
        setSearchRes(null);
        return;
      }
      try {
        const res = await api.get(`/search/?q=${encodeURIComponent(searchQ.trim())}`, { auth: false });
        setSearchRes(res);
      } catch {
        setSearchRes(null);
      }
    }, 240);
    return () => clearTimeout(t);
  }, [searchQ]);

  const markAllRead = async () => {
    try {
      await api.patch('/community/notifications/read-all/', {});
      await syncSavedAndNotifications();
      showToast('All notifications marked read');
    } catch {
      // ignore
    }
  };

  const canManage = user && ['hostel_owner', 'business_owner', 'business', 'event_organizer', 'admin'].includes(user.user_type);

  const navItems = [
    { to: '/', label: 'Home', icon: Home },
    { to: '/hostels', label: 'Hostels', icon: Building2 },
    { to: '/deals', label: 'Deals', icon: ShoppingBag },
    { to: '/map', label: 'Map', icon: Compass },
    { to: '/events', label: 'Events', icon: Calendar },
    { to: '/community', label: 'Community', icon: Users },
    { to: '/campus-guide', label: 'Faculty & Kuttanad', icon: GraduationCap },
  ];

  const jumpTo = (path) => {
    setSearchQ('');
    setSearchRes(null);
    navigate(path);
  };

  return (
    <>
      <div className="utility-strip">
        <div className="utility-inner">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <span className="badge" style={{ padding: '2px 8px', fontSize: '0.7rem' }}>CUCEK • Pulincunnu</span>
            <span>Student Companion App (Built for CUCEK students — not an official university portal)</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <Link to="/community?tab=saved" style={{ display: 'inline-flex', alignItems: 'center', gap: 5, color: '#a4c3b2' }}>
              <Bookmark size={14} /> Saved ({savedItems.length})
            </Link>

            {user && (
              <div style={{ position: 'relative' }}>
                <button
                  type="button"
                  onClick={() => setNotifOpen((o) => !o)}
                  style={{
                    background: 'transparent', border: 'none', color: '#eef6f1',
                    cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: '0.78rem',
                  }}
                >
                  <Bell size={14} color="#34d399" />
                  <span>Alerts</span>
                  {notifications.unread_count > 0 && (
                    <span className="badge" style={{ padding: '1px 6px', fontSize: '0.68rem' }}>
                      {notifications.unread_count}
                    </span>
                  )}
                </button>
                {notifOpen && (
                  <div className="search-dropdown" style={{ width: 330, right: 0 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                      <strong style={{ fontSize: '0.86rem' }}>Notifications</strong>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={markAllRead}>
                        Mark all read
                      </button>
                    </div>
                    {(notifications.results || []).length === 0 ? (
                      <EmptyState
                        compact
                        title="Nothing here for now!"
                        message="You have no new notifications."
                      />
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {notifications.results.slice(0, 8).map((n) => (
                          <div
                            key={n.id}
                            style={{
                              padding: 9,
                              borderRadius: 8,
                              background: n.is_read ? 'rgba(255,255,255,0.03)' : 'rgba(16,185,129,0.12)',
                              border: '1px solid var(--border-subtle)',
                            }}
                          >
                            <div style={{ fontWeight: 700, fontSize: '0.8rem', color: '#eef6f1' }}>{n.title}</div>
                            <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>{n.message}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {user ? (
              <div style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }}>
                <Link to="/profile" style={{ display: 'inline-flex', alignItems: 'center', gap: 5, color: '#34d399', fontWeight: 600 }}>
                  <User size={14} /> {user.display_name || user.username}
                </Link>
                <button
                  type="button"
                  onClick={() => { logout(); navigate('/'); }}
                  style={{
                    background: 'transparent', border: 'none', color: '#fca5a5',
                    cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: '0.78rem',
                  }}
                >
                  <LogOut size={13} /> Sign Out
                </button>
              </div>
            ) : (
              <Link to="/login" style={{ display: 'inline-flex', alignItems: 'center', gap: 5, color: '#34d399', fontWeight: 700 }}>
                <LogIn size={14} /> Sign In / Gmail
              </Link>
            )}
          </div>
        </div>
      </div>

      <header className="nav-header">
        <div className="nav-inner">
          <Link to="/" aria-label="CUCEK Campus Connect Home">
            <MascotLogo variant="horizontal" subtitle="Pulincunnu • CUSAT" />
          </Link>

          <nav className={`nav-links ${menuOpen ? 'open' : ''}`} aria-label="Main navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                >
                  <Icon size={16} />
                  {item.label}
                </NavLink>
              );
            })}
            {canManage && (
              <NavLink
                to="/manage"
                onClick={() => setMenuOpen(false)}
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                <Shield size={16} />
                {user.user_type === 'admin' ? 'Admin' : 'Partner Hub'}
              </NavLink>
            )}
          </nav>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div className="unified-search-wrap">
              <div className="search-input-box">
                <Search size={15} color="#34d399" />
                <input
                  type="search"
                  aria-label="Search hostels, deals, places, and events"
                  placeholder="Search hostels, books, ferry..."
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                />
                {searchQ && (
                  <button
                    type="button"
                    onClick={() => { setSearchQ(''); setSearchRes(null); }}
                    style={{ background: 'none', border: 'none', color: '#9ec0ae', cursor: 'pointer', padding: 0 }}
                  >
                    <X size={14} />
                  </button>
                )}
              </div>

              {searchRes && (
                <div className="search-dropdown">
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                    <span>Unified results for "{searchRes.query}"</span>
                    <Sparkles size={13} color="#34d399" />
                  </div>
                  {[
                    { key: 'hostels', label: 'Hostels', path: '/hostels' },
                    { key: 'deals', label: 'Campus Deals', path: '/deals' },
                    { key: 'places', label: 'Places & Services', path: '/map' },
                    { key: 'events', label: 'Events', path: '/events' },
                  ].map((grp) =>
                    (searchRes[grp.key] || []).length > 0 ? (
                      <div key={grp.key} style={{ marginBottom: 10 }}>
                        <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: '#34d399', fontWeight: 700, marginBottom: 4 }}>
                          {grp.label}
                        </div>
                        {searchRes[grp.key].map((item) => (
                          <button
                            key={`${grp.key}-${item.id}`}
                            type="button"
                            onClick={() => jumpTo(grp.path)}
                            className="map-sidebar-item"
                            style={{ padding: '7px 8px', borderRadius: 8 }}
                          >
                            <div>
                              <div style={{ fontWeight: 600, fontSize: '0.84rem' }}>{item.title}</div>
                              <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>{item.subtitle}</div>
                            </div>
                          </button>
                        ))}
                      </div>
                    ) : null
                  )}
                  {['hostels', 'deals', 'places', 'events'].every((k) => (searchRes[k] || []).length === 0) && (
                    <EmptyState
                      compact
                      title="We couldn't find what you're looking for."
                      message="Try searching hostels, books, Pulincunnu places, or events."
                    />
                  )}
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setMenuOpen((o) => !o)}
              aria-label="Toggle mobile menu"
              className="btn btn-secondary btn-sm mobile-menu-btn"
            >
              {menuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>
      </header>
    </>
  );
}
