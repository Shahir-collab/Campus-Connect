import React from 'react';
import { Link } from 'react-router-dom';
import MascotLogo from './MascotBrand';

export default function Footer() {
  return (
    <footer
      style={{
        background: '#030604',
        borderTop: '1px solid var(--border-subtle)',
        padding: '38px 20px',
        marginTop: 'auto',
      }}
    >
      <div className="container grid-4" style={{ gap: 28 }}>
        <div>
          <MascotLogo variant="horizontal" subtitle="Meenkothi × Nelkavalan" />
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', marginTop: 12 }}>
            Independent student companion built for Cochin University College of Engineering Kuttanad (Pulincunnu P.O., Alappuzha 688504).
          </p>
        </div>
        <div>
          <h4 style={{ margin: '0 0 10px', color: 'var(--emerald-bright)', fontSize: '0.86rem' }}>Student Hubs</h4>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: '0.84rem' }}>
            <Link to="/hostels">Hostel Hub & Compare</Link>
            <Link to="/deals">Campus Deals Marketplace</Link>
            <Link to="/map">Pulincunnu Map & Ferry Timings</Link>
            <Link to="/events">Events, Notices & Clubs</Link>
            <Link to="/campus-guide">Faculty & Kuttanad Heritage</Link>
          </div>
        </div>
        <div>
          <h4 style={{ margin: '0 0 10px', color: 'var(--emerald-bright)', fontSize: '0.86rem' }}>Safety & Trust</h4>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
            <span>Verified Partners & Student IDs</span>
            <span>Prohibited-Items & Moderation Policy</span>
            <span>Zero Sensitive Data in AI Ranking</span>
            <span>No Fares Handled on Ride Shares</span>
          </div>
        </div>
        <div>
          <h4 style={{ margin: '0 0 10px', color: 'var(--emerald-bright)', fontSize: '0.86rem' }}>Pulincunnu Helpdesk</h4>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', margin: 0 }}>
            CUCEK Campus Gate: +91 477 270 7500<br />
            Offline PWA Ready (Cached Saved & Events)<br />
            Coordinates: 9.4608° N, 76.4380° E
          </p>
        </div>
      </div>
    </footer>
  );
}
