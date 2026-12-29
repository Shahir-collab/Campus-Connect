import React from 'react';
import mascotEmblem from '../assets/mascot/meenkothi-emblem.webp';
import mascotIcon from '../assets/mascot/meenkothi-icon.webp';

export default function MascotLogo({ variant = 'horizontal', subtitle = 'Pulincunnu • Kuttanad' }) {
  if (variant === 'compact') {
    return (
      <div
        style={{
          width: 38,
          height: 38,
          borderRadius: 10,
          background: '#081810',
          border: '1px solid var(--border-strong)',
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: 4,
          flexShrink: 0,
        }}
      >
        <img
          src={mascotIcon}
          alt="CUCEK Meenkothi Kingfisher Icon"
          style={{ width: '100%', height: '100%', objectFit: 'contain' }}
        />
      </div>
    );
  }

  if (variant === 'emblem') {
    return (
      <img
        src={mascotEmblem}
        alt="CUCEK Meenkothi × Nelkavalan Mascot Emblem"
        style={{ width: '100%', maxWidth: 260, height: 'auto', objectFit: 'contain' }}
      />
    );
  }

  return (
    <div className="brand-mark">
      <div
        style={{
          width: 40,
          height: 40,
          borderRadius: 11,
          background: '#081810',
          border: '1px solid var(--border-strong)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: 4,
          flexShrink: 0,
        }}
      >
        <img
          src={mascotIcon}
          alt="CUCEK Mascot Icon"
          style={{ width: '100%', height: '100%', objectFit: 'contain' }}
        />
      </div>
      <div>
        <div className="brand-title">CUCEK</div>
        <div className="brand-sub">{subtitle}</div>
      </div>
    </div>
  );
}
