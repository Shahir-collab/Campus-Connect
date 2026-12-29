import React, { useState } from 'react';
import { Flag, X } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function ReportModal({ target, onClose }) {
  const { user, showToast } = useAuth();
  const [reason, setReason] = useState('Inaccurate or outdated details');
  const [details, setDetails] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (!target) return null;

  const submit = async (e) => {
    e.preventDefault();
    if (!user) {
      showToast('Please sign in to submit a report.');
      return;
    }
    setSubmitting(true);
    try {
      await api.post('/reports/', {
        target_type: target.type,
        target_id: target.id,
        reason,
        details,
      });
      showToast('Report submitted for moderator review.');
      onClose();
    } catch (err) {
      showToast(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 480 }} onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Flag size={18} color="#fca5a5" /> Report {target.label}
          </h3>
          <button type="button" onClick={onClose} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
            <X size={20} />
          </button>
        </div>
        <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div>
            <label className="label">Reason</label>
            <select className="select" value={reason} onChange={(e) => setReason(e.target.value)}>
              <option>Inaccurate or outdated details</option>
              <option>Prohibited or unsafe item</option>
              <option>Suspected fraud or scam</option>
              <option>Abusive or spam content</option>
            </select>
          </div>
          <div>
            <label className="label">Details for Moderator</label>
            <textarea
              className="textarea"
              rows={3}
              required
              placeholder="Explain what looks wrong or unsafe..."
              value={details}
              onChange={(e) => setDetails(e.target.value)}
            />
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn btn-danger" disabled={submitting}>
              {submitting ? 'Submitting...' : 'Submit Report'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
