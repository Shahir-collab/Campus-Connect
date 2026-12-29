import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Ban, Bookmark, Car, Flag, MessageCircle, Search,
  Send, Shield, ThumbsUp, Trash2,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import ReportModal from '../components/ReportModal';
import EmptyState from '../components/EmptyState';

export default function CommunityPage() {
  const { user, savedItems, toggleSave, showToast } = useAuth();
  const [params] = useSearchParams();
  const [tab, setTab] = useState(params.get('tab') || 'forum'); // forum | messages | lostfound | rides | saved

  const [posts, setPosts] = useState([]);
  const [topicFilter, setTopicFilter] = useState('');
  const [postForm, setPostForm] = useState({ topic: 'general', title: '', body: '' });
  const [commentText, setCommentText] = useState({});

  const [messages, setMessages] = useState([]);
  const [blocks, setBlocks] = useState([]);
  const [dmForm, setDmForm] = useState({ recipient: '', subject: '', body: '' });

  const [lostItems, setLostItems] = useState([]);
  const [lfForm, setLfForm] = useState({ mode: 'lost', title: '', description: '', location: 'CUCEK Main Block', item_date: '2026-12-29', contact_note: '' });
  const [claimText, setClaimText] = useState({});
  const [claimsByItem, setClaimsByItem] = useState({});

  const [rides, setRides] = useState([]);
  const [rideForm, setRideForm] = useState({
    origin: 'CUCEK Main Gate, Pulincunnu',
    destination: 'Alappuzha KSRTC / Railway Station',
    departure_time: '2027-01-10T08:00',
    seats_total: 3,
    vehicle_note: 'Shared cab — no fares handled on platform',
  });

  const [savedSearches, setSavedSearches] = useState([]);
  const [reportTarget, setReportTarget] = useState(null);

  useEffect(() => {
    const t = params.get('tab');
    if (t) setTab(t);
  }, [params]);

  const loadData = useCallback(async () => {
    if (!user) return;
    try {
      const [fPosts, dms, blk, lf, rds, sSearches] = await Promise.all([
        api.get(`/community/forum/${topicFilter ? `?topic=${topicFilter}` : ''}`),
        api.get('/community/messages/'),
        api.get('/community/block/'),
        api.get('/community/lost-found/'),
        api.get('/community/rides/'),
        api.get('/saved-searches/'),
      ]);
      setPosts(fPosts || []);
      setMessages(dms || []);
      setBlocks(blk || []);
      setLostItems(lf || []);
      setRides(rds || []);
      setSavedSearches(sSearches || []);
    } catch {
      // ignore
    }
  }, [user, topicFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const createPost = async (e) => {
    e.preventDefault();
    try {
      await api.post('/community/forum/', postForm);
      setPostForm({ topic: 'general', title: '', body: '' });
      showToast('Forum post published!');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const addComment = async (postId) => {
    const body = (commentText[postId] || '').trim();
    if (!body) return;
    try {
      await api.post(`/community/forum/${postId}/comments/`, { body });
      setCommentText({ ...commentText, [postId]: '' });
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const upvote = async (postId) => {
    try {
      await api.post(`/community/forum/${postId}/upvote/`, {});
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const sendDm = async (e) => {
    e.preventDefault();
    try {
      await api.post('/community/messages/', { ...dmForm, recipient: Number(dmForm.recipient) });
      setDmForm({ recipient: '', subject: '', body: '' });
      showToast('Message sent!');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const blockUser = async (uid) => {
    try {
      await api.post('/community/block/', { user_id: uid });
      showToast('User blocked.');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const unblockUser = async (uid) => {
    try {
      await api.del('/community/block/', { user_id: uid });
      showToast('User unblocked.');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const postLostFound = async (e) => {
    e.preventDefault();
    try {
      await api.post('/community/lost-found/', lfForm);
      setLfForm({ mode: 'lost', title: '', description: '', location: 'CUCEK Main Block', item_date: '2026-12-29', contact_note: '' });
      showToast('Posted to Lost & Found (contact hidden until you accept a claim).');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const submitClaim = async (itemId) => {
    const detail = (claimText[itemId] || '').trim();
    if (!detail) return;
    try {
      await api.post(`/community/lost-found/${itemId}/claim/`, { verification_detail: detail });
      setClaimText({ ...claimText, [itemId]: '' });
      showToast('Claim submitted to poster.');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const loadClaimsForPoster = async (itemId) => {
    try {
      const res = await api.get(`/community/lost-found/${itemId}/claim/`);
      setClaimsByItem((c) => ({ ...c, [itemId]: res }));
    } catch (err) {
      showToast(err.message);
    }
  };

  const decideClaim = async (claimId, statusVal, itemId) => {
    try {
      await api.patch(`/community/lost-found/claims/${claimId}/decide/`, { status: statusVal });
      showToast(`Claim ${statusVal}.`);
      loadClaimsForPoster(itemId);
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const createRide = async (e) => {
    e.preventDefault();
    try {
      await api.post('/community/rides/', rideForm);
      showToast('Shared ride posted!');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const joinRide = async (rideId) => {
    try {
      const res = await api.post(`/community/rides/${rideId}/join/`, {});
      showToast(res.message);
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const deleteSavedSearch = async (id) => {
    try {
      await api.del(`/saved-searches/${id}/`);
      showToast('Saved search removed.');
      loadData();
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 22 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <span className="badge">CUCEK Student Network</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '8px 0 4px' }}>
            Community & Saved Hub
          </h1>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
            Discuss CUCEK life, message peers safely, recover lost items, coordinate shared rides, and access your saved items offline.
          </p>
        </div>
        <div className="pill-row">
          <button type="button" className={`pill-btn ${tab === 'forum' ? 'active' : ''}`} onClick={() => setTab('forum')}>Student Forum</button>
          <button type="button" className={`pill-btn ${tab === 'messages' ? 'active' : ''}`} onClick={() => setTab('messages')}>Messages</button>
          <button type="button" className={`pill-btn ${tab === 'lostfound' ? 'active' : ''}`} onClick={() => setTab('lostfound')}>Lost & Found</button>
          <button type="button" className={`pill-btn ${tab === 'rides' ? 'active' : ''}`} onClick={() => setTab('rides')}>Shared Rides</button>
          <button type="button" className={`pill-btn ${tab === 'saved' ? 'active' : ''}`} onClick={() => setTab('saved')}>
            <Bookmark size={13} style={{ verticalAlign: 'middle' }} /> Saved ({savedItems.length})
          </button>
        </div>
      </div>

      {!user && tab !== 'saved' ? (
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <p style={{ color: 'var(--text-secondary)' }}>Sign in with your Gmail or CUCEK account to participate in the forum, messaging, lost & found, and rides.</p>
        </div>
      ) : null}

      {user && tab === 'forum' && (
        <div className="grid-2" style={{ alignItems: 'start' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div className="pill-row">
              {['', 'general', 'academics', 'hostel_life', 'travel', 'clubs'].map((t) => (
                <button key={t || 'all'} type="button" className={`pill-btn ${topicFilter === t ? 'active' : ''}`} onClick={() => setTopicFilter(t)}>
                  {t || 'All Topics'}
                </button>
              ))}
            </div>
            {posts.map((p) => (
              <div key={p.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span className="badge">{p.topic}</span>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => upvote(p.id)}>
                      <ThumbsUp size={13} /> {p.upvotes}
                    </button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReportTarget({ type: 'forum_post', id: p.id, label: p.title })}>
                      <Flag size={13} />
                    </button>
                  </div>
                </div>
                <h3 style={{ margin: 0 }}>{p.title}</h3>
                <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.88rem' }}>{p.body}</p>
                <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>By {p.author_username}</div>

                {(p.comments || []).map((c) => (
                  <div key={c.id} style={{ padding: 8, borderRadius: 8, background: '#08100b', fontSize: '0.82rem' }}>
                    <strong style={{ color: '#34d399' }}>{c.author_username}:</strong> {c.body}
                  </div>
                ))}

                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    className="input"
                    placeholder="Add a comment..."
                    value={commentText[p.id] || ''}
                    onChange={(e) => setCommentText({ ...commentText, [p.id]: e.target.value })}
                  />
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => addComment(p.id)}>Reply</button>
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={createPost} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <h3 style={{ margin: 0 }}>Start a CUCEK Discussion</h3>
            <select className="select" value={postForm.topic} onChange={(e) => setPostForm({ ...postForm, topic: e.target.value })}>
              <option value="general">General Campus</option>
              <option value="academics">Academics & Labs</option>
              <option value="hostel_life">Hostel & Mess</option>
              <option value="travel">Pulincunnu Travel & Ferry</option>
              <option value="clubs">Clubs & Tech</option>
            </select>
            <input className="input" required placeholder="Topic title" value={postForm.title} onChange={(e) => setPostForm({ ...postForm, title: e.target.value })} />
            <textarea className="textarea" rows={4} required placeholder="Share helpful info or ask peers..." value={postForm.body} onChange={(e) => setPostForm({ ...postForm, body: e.target.value })} />
            <button type="submit" className="btn btn-primary">Publish Post</button>
          </form>
        </div>
      )}

      {user && tab === 'messages' && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Direct Messages</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {messages.map((m) => (
                <div key={m.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong style={{ fontSize: '0.86rem' }}>
                      {m.sender_username} → {m.recipient_username}
                    </strong>
                    <div style={{ display: 'flex', gap: 6 }}>
                      {m.sender !== user.id && (
                        <button type="button" className="btn btn-danger btn-sm" onClick={() => blockUser(m.sender)}>
                          <Ban size={12} /> Block
                        </button>
                      )}
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReportTarget({ type: 'message', id: m.id, label: `Message from ${m.sender_username}` })}>
                        <Flag size={12} />
                      </button>
                    </div>
                  </div>
                  <p style={{ margin: '5px 0 0', fontSize: '0.86rem' }}>{m.body}</p>
                </div>
              ))}
              {messages.length === 0 && <p style={{ color: 'var(--text-muted)' }}>No messages yet.</p>}
            </div>

            {blocks.length > 0 && (
              <div style={{ marginTop: 18 }}>
                <h4>Blocked Users</h4>
                <div className="pill-row">
                  {blocks.map((b) => (
                    <button key={b.user_id} type="button" className="btn btn-secondary btn-sm" onClick={() => unblockUser(b.user_id)}>
                      Unblock {b.username}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          <form onSubmit={sendDm} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <MessageCircle size={17} color="#34d399" /> Send Direct Message
            </h3>
            <input className="input" type="number" required placeholder="Recipient User ID (e.g. 2)" value={dmForm.recipient} onChange={(e) => setDmForm({ ...dmForm, recipient: e.target.value })} />
            <input className="input" placeholder="Subject" value={dmForm.subject} onChange={(e) => setDmForm({ ...dmForm, subject: e.target.value })} />
            <textarea className="textarea" rows={3} required placeholder="Write message..." value={dmForm.body} onChange={(e) => setDmForm({ ...dmForm, body: e.target.value })} />
            <button type="submit" className="btn btn-primary"><Send size={14} /> Send Message</button>
          </form>
        </div>
      )}

      {user && tab === 'lostfound' && (
        <div className="grid-2" style={{ alignItems: 'start' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {lostItems.map((it) => (
              <div key={it.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span className={`badge ${it.mode === 'lost' ? 'badge-warn' : ''}`} style={{ textTransform: 'uppercase' }}>{it.mode}</span>
                  <span className="badge badge-muted">{it.status}</span>
                </div>
                <h3 style={{ margin: 0 }}>{it.title}</h3>
                <p style={{ margin: 0, fontSize: '0.86rem', color: 'var(--text-secondary)' }}>{it.description}</p>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  Location: {it.location} • Date: {it.item_date} • Poster: {it.poster_username}
                </div>
                {it.contact_note ? (
                  <div className="badge" style={{ width: 'fit-content' }}>Unlocked Contact: {it.contact_note}</div>
                ) : (
                  <div style={{ fontSize: '0.76rem', color: '#fcd34d' }}>Contact details hidden until poster accepts claim.</div>
                )}

                {it.poster === user.id ? (
                  <div>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => loadClaimsForPoster(it.id)}>
                      View Claims ({it.claims_count})
                    </button>
                    {(claimsByItem[it.id] || []).map((cl) => (
                      <div key={cl.id} style={{ marginTop: 8, padding: 10, borderRadius: 8, background: '#08100b' }}>
                        <div style={{ fontSize: '0.82rem' }}><strong>{cl.claimant_username}:</strong> {cl.verification_detail} ({cl.status})</div>
                        {cl.status === 'pending' && (
                          <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => decideClaim(cl.id, 'accepted', it.id)}>Accept & Reveal Contact</button>
                            <button type="button" className="btn btn-danger btn-sm" onClick={() => decideClaim(cl.id, 'rejected', it.id)}>Reject</button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div style={{ display: 'flex', gap: 8 }}>
                    <input
                      className="input"
                      placeholder="Describe identifying details to claim..."
                      value={claimText[it.id] || ''}
                      onChange={(e) => setClaimText({ ...claimText, [it.id]: e.target.value })}
                    />
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => submitClaim(it.id)}>Claim</button>
                  </div>
                )}
              </div>
            ))}
          </div>

          <form onSubmit={postLostFound} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <h3 style={{ marginTop: 0 }}>Post Lost or Found Item</h3>
            <select className="select" value={lfForm.mode} onChange={(e) => setLfForm({ ...lfForm, mode: e.target.value })}>
              <option value="lost">Lost Item</option>
              <option value="found">Found Item</option>
            </select>
            <input className="input" required placeholder="Item name (e.g. Lab coat, ID card)" value={lfForm.title} onChange={(e) => setLfForm({ ...lfForm, title: e.target.value })} />
            <textarea className="textarea" rows={3} required placeholder="General description (keep secret mark for verification)" value={lfForm.description} onChange={(e) => setLfForm({ ...lfForm, description: e.target.value })} />
            <input className="input" required placeholder="Where near CUCEK?" value={lfForm.location} onChange={(e) => setLfForm({ ...lfForm, location: e.target.value })} />
            <input className="input" type="date" required value={lfForm.item_date} onChange={(e) => setLfForm({ ...lfForm, item_date: e.target.value })} />
            <input className="input" required placeholder="Private contact note (hidden until claim accepted)" value={lfForm.contact_note} onChange={(e) => setLfForm({ ...lfForm, contact_note: e.target.value })} />
            <button type="submit" className="btn btn-primary">Post to Lost & Found</button>
          </form>
        </div>
      )}

      {user && tab === 'rides' && (
        <div className="grid-2" style={{ alignItems: 'start' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div className="card" style={{ background: 'rgba(245,158,11,0.08)', borderColor: 'rgba(245,158,11,0.3)' }}>
              <strong style={{ color: '#fcd34d', fontSize: '0.86rem' }}>
                <Shield size={14} style={{ verticalAlign: 'middle' }} /> Safety Notice:
              </strong>{' '}
              <span style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                Verified students only. Campus Connect does NOT handle or collect fares — always meet at CUCEK Main Gate.
              </span>
            </div>
            {rides.map((r) => (
              <div key={r.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong><Car size={15} color="#34d399" style={{ verticalAlign: 'middle' }} /> {r.origin} → {r.destination}</strong>
                  <span className="badge">{r.seats_remaining} seats left</span>
                </div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Departs: {new Date(r.departure_time).toLocaleString()} • Host: {r.poster_username}
                </div>
                {r.vehicle_note && <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{r.vehicle_note}</div>}
                <div style={{ display: 'flex', gap: 8 }}>
                  <button type="button" disabled={r.has_joined || r.poster === user.id} className="btn btn-primary btn-sm" onClick={() => joinRide(r.id)}>
                    {r.has_joined ? 'Joined ✓' : r.poster === user.id ? 'Your Ride' : 'Join Ride'}
                  </button>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReportTarget({ type: 'ride', id: r.id, label: `${r.origin} -> ${r.destination}` })}>
                    <Flag size={13} />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={createRide} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <h3 style={{ marginTop: 0 }}>Post a Shared Ride</h3>
            <input className="input" required value={rideForm.origin} onChange={(e) => setRideForm({ ...rideForm, origin: e.target.value })} />
            <input className="input" required placeholder="Destination (e.g. Changanassery, Kochi)" value={rideForm.destination} onChange={(e) => setRideForm({ ...rideForm, destination: e.target.value })} />
            <input className="input" type="datetime-local" required value={rideForm.departure_time} onChange={(e) => setRideForm({ ...rideForm, departure_time: e.target.value })} />
            <input className="input" type="number" min="1" max="6" value={rideForm.seats_total} onChange={(e) => setRideForm({ ...rideForm, seats_total: Number(e.target.value) })} />
            <input className="input" value={rideForm.vehicle_note} onChange={(e) => setRideForm({ ...rideForm, vehicle_note: e.target.value })} />
            <button type="submit" className="btn btn-primary">Publish Ride</button>
          </form>
        </div>
      )}

      {tab === 'saved' && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Saved Items ({savedItems.length}) — Offline Cached Ready</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {savedItems.map((s) => (
                <div key={s.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span className="badge" style={{ marginBottom: 4, textTransform: 'uppercase' }}>{s.item_type}</span>
                    <div style={{ fontWeight: 700 }}>{s.detail?.title || `Item #${s.item_id}`}</div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{s.detail?.subtitle || ''}</div>
                  </div>
                  <button type="button" className="btn btn-danger btn-sm" onClick={() => toggleSave(s.item_type, s.item_id)}>
                    <Trash2 size={13} /> Remove
                  </button>
                </div>
              ))}
              {savedItems.length === 0 && (
                <EmptyState
                  compact
                  title="Nothing here for now!"
                  message="Bookmark any hostel, deal, place, or event to view it here offline."
                />
              )}
            </div>
          </div>

          <div className="card">
            <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Search size={17} color="#34d399" /> Saved Searches
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {savedSearches.map((ss) => (
                <div key={ss.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <strong>{ss.name}</strong>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>Type: {ss.target_type} • Alerts: {ss.notify_on_match ? 'On' : 'Off'}</div>
                  </div>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => deleteSavedSearch(ss.id)}>Delete</button>
                </div>
              ))}
              {savedSearches.length === 0 && <p style={{ color: 'var(--text-muted)' }}>Save a filter in Hostel Hub to get notified on matching openings.</p>}
            </div>
          </div>
        </div>
      )}

      <ReportModal target={reportTarget} onClose={() => setReportTarget(null)} />
    </div>
  );
}
