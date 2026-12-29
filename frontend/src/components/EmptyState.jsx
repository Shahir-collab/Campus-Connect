import React from 'react';
import mascotIcon from '../assets/mascot/meenkothi-icon.webp';
import mascotEmblem from '../assets/mascot/meenkothi-emblem.webp';

export default function EmptyState({
  title = 'Nothing here for now!',
  message = "We couldn't find what you're looking for.",
  useEmblem = false,
  compact = false,
  action = null,
}) {
  return (
    <div
      style={{
        textAlign: 'center',
        padding: compact ? '16px 12px' : '32px 20px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: compact ? 6 : 10,
      }}
    >
      <img
        src={useEmblem ? mascotEmblem : mascotIcon}
        alt="CUCEK Meenkothi Guardian"
        style={{
          width: compact ? 48 : useEmblem ? 110 : 72,
          height: compact ? 48 : useEmblem ? 110 : 72,
          objectFit: 'contain',
          opacity: 0.92,
        }}
      />
      <div style={{ fontWeight: 700, fontSize: compact ? '0.88rem' : '1.05rem', color: 'var(--text-primary)' }}>
        {title}
      </div>
      <p style={{ margin: 0, maxWidth: 380, fontSize: compact ? '0.78rem' : '0.86rem', color: 'var(--text-secondary)' }}>
        {message}
      </p>
      {action && <div style={{ marginTop: 6 }}>{action}</div>}
    </div>
  );
}
