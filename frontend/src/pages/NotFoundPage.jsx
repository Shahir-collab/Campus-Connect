import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import mascotEmblem from '../assets/mascot/meenkothi-emblem.webp';

export default function NotFoundPage() {
  return (
    <div className="container" style={{ paddingTop: 48, paddingBottom: 48 }}>
      <div
        className="card"
        style={{
          maxWidth: 640,
          margin: '0 auto',
          textAlign: 'center',
          padding: '44px 28px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 14,
          borderColor: 'var(--border-strong)',
        }}
      >
        <img
          src={mascotEmblem}
          alt="Meenkothi Guardian of CUCEK"
          style={{ width: 170, height: 170, objectFit: 'contain' }}
        />
        <span className="badge" style={{ borderColor: 'rgba(14, 165, 233, 0.4)', color: '#38bdf8', background: 'rgba(14, 165, 233, 0.12)' }}>
          404 • Page Not Found
        </span>
        <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.1rem', margin: '4px 0 0' }}>
          Oops! Looks like you've lost your way.
        </h1>
        <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '1rem', maxWidth: 440 }}>
          Even our guardian couldn't find this page! Let Meenkothi guide you back to CUCEK Pulincunnu.
        </p>
        <Link to="/" className="btn btn-primary" style={{ marginTop: 8 }}>
          <ArrowLeft size={16} /> Return to Homepage
        </Link>
      </div>
    </div>
  );
}
