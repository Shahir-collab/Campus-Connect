import React, { useCallback, useEffect, useState } from 'react';
import {
  Bookmark, CheckCircle2, Flag, MessageCircle, Plus, RefreshCw,
  ShieldAlert, Upload, X,
} from 'lucide-react';
import { api, apiRequest, getMediaUrl } from '../api/client';
import { useAuth } from '../context/AuthContext';
import ReportModal from '../components/ReportModal';
import EmptyState from '../components/EmptyState';
import bookImg from '../assets/Book1.jpg';
import calcImg from '../assets/calci1.jpg';
import staImg from '../assets/sta0.jpg';
import campusImg from '../assets/campus.jpg';

const FALLBACK_IMAGES = {
  books: bookImg,
  electronics: calcImg,
  stationary: staImg,
  vehicles: campusImg,
};

const CATEGORIES = [
  { id: 'all', label: 'All Deals' },
  { id: 'books', label: 'Books & Notes' },
  { id: 'electronics', label: 'Calculators & Tech' },
  { id: 'stationary', label: 'Stationery & Drafters' },
  { id: 'vehicles', label: 'Cycles & Commute' },
  { id: 'furniture', label: 'Hostel Gear' },
  { id: 'other', label: 'Other' },
];

export default function MarketplacePage() {
  const { user, isSaved, toggleSave, showToast } = useAuth();
  const [tab, setTab] = useState('browse'); // browse | my-items | enquiries | policy
  const [items, setItems] = useState([]);
  const [myItems, setMyItems] = useState([]);
  const [enquiries, setEnquiries] = useState([]);
  const [spots, setSpots] = useState([]);
  const [policy, setPolicy] = useState(null);

  const [filters, setFilters] = useState({ search: '', category: 'all', listing_type: 'all', sort: 'newest' });
  const [createOpen, setCreateOpen] = useState(false);
  const [enquiryItem, setEnquiryItem] = useState(null);
  const [enquiryText, setEnquiryText] = useState('');
  const [offeredPrice, setOfferedPrice] = useState('');
  const [reportTarget, setReportTarget] = useState(null);

  const [form, setForm] = useState({
    title: '', description: '', category: 'books', listing_type: 'sale',
    price: '', condition: 'Good', location: 'CUCEK Main Block',
    meetup_spot: '', return_terms: '', availability_start: '', availability_end: '',
    images: [], policyAccepted: true,
  });
  const [uploading, setUploading] = useState(false);

  const loadMarketplace = useCallback(async () => {
    try {
      const qs = new URLSearchParams();
      if (filters.search) qs.set('search', filters.search);
      if (filters.category !== 'all') qs.set('category', filters.category);
      if (filters.listing_type !== 'all') qs.set('listing_type', filters.listing_type);
      if (filters.sort) qs.set('sort', filters.sort);

      const [res, sp, pol] = await Promise.all([
        api.get(`/marketplace/?${qs.toString()}`, { auth: false }),
        api.get('/marketplace/meetup-spots/', { auth: false }),
        api.get('/marketplace/policy/', { auth: false }),
      ]);
      setItems(res?.results || res || []);
      setSpots(sp || []);
      setPolicy(pol);
    } catch (err) {
      showToast(err.message);
    }
  }, [filters, showToast]);

  useEffect(() => {
    loadMarketplace();
  }, [loadMarketplace]);

  const loadPrivateTabs = useCallback(async () => {
    if (!user) return;
    try {
      const [mine, enqs] = await Promise.all([
        api.get('/marketplace/my-items/'),
        api.get('/marketplace/enquiries/'),
      ]);
      setMyItems(mine?.results || mine || []);
      setEnquiries(enqs || []);
    } catch {
      // ignore
    }
  }, [user]);

  useEffect(() => {
    if (tab === 'my-items' || tab === 'enquiries') loadPrivateTabs();
  }, [tab, loadPrivateTabs]);

  const handleUploadImage = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('image', file);
      const res = await apiRequest('/marketplace/upload-image/', { method: 'POST', body: fd, isFormData: true });
      setForm((f) => ({ ...f, images: [...f.images, res.url].slice(0, 6) }));
      showToast('Image uploaded!');
    } catch (err) {
      showToast(err.message);
    } finally {
      setUploading(false);
    }
  };

  const createListing = async (e) => {
    e.preventDefault();
    if (!user) return showToast('Please sign in to post a deal.');
    if (!form.policyAccepted) return showToast('Please accept the prohibited-items policy.');
    try {
      const payload = {
        ...form,
        price: Number(form.price || 0),
        meetup_spot: form.meetup_spot || null,
        availability_start: form.availability_start || null,
        availability_end: form.availability_end || null,
      };
      await api.post('/marketplace/', payload);
      showToast('Campus Deal published!');
      setCreateOpen(false);
      setForm({
        title: '', description: '', category: 'books', listing_type: 'sale',
        price: '', condition: 'Good', location: 'CUCEK Main Block',
        meetup_spot: '', return_terms: '', availability_start: '', availability_end: '',
        images: [], policyAccepted: true,
      });
      loadMarketplace();
      loadPrivateTabs();
    } catch (err) {
      showToast(err.message);
    }
  };

  const updateListingStatus = async (id, newStatus) => {
    try {
      await api.patch(`/marketplace/${id}/`, { status: newStatus });
      showToast(`Listing marked as ${newStatus}.`);
      loadMarketplace();
      loadPrivateTabs();
    } catch (err) {
      showToast(err.message);
    }
  };

  const renewListing = async (id) => {
    try {
      await api.post(`/marketplace/${id}/renew/`, {});
      showToast('Listing renewed for another 60 days!');
      loadPrivateTabs();
      loadMarketplace();
    } catch (err) {
      showToast(err.message);
    }
  };

  const sendEnquiry = async (e) => {
    e.preventDefault();
    if (!user) return showToast('Please sign in to contact the seller.');
    try {
      await api.post('/marketplace/express-interest/', {
        item_id: enquiryItem.id,
        message: enquiryText,
        offered_price: offeredPrice ? Number(offeredPrice) : null,
      });
      showToast('Private enquiry sent! Seller notified without exposing private contact details.');
      setEnquiryItem(null);
      setEnquiryText('');
      setOfferedPrice('');
    } catch (err) {
      showToast(err.message);
    }
  };

  const replyEnquiry = async (id, reply, statusVal) => {
    try {
      await api.patch(`/marketplace/enquiries/${id}/`, { seller_reply: reply, status: statusVal });
      showToast('Reply sent!');
      loadPrivateTabs();
    } catch (err) {
      showToast(err.message);
    }
  };

  return (
    <div className="container" style={{ paddingTop: 28, display: 'flex', flexDirection: 'column', gap: 22 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <span className="badge">CUCEK Student Exchange</span>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: '2.2rem', margin: '8px 0 4px' }}>Campus Deals</h1>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.94rem' }}>
            Buy, rent, lend or swap CUSAT books, scientific calculators & campus gear. Private contact details stay hidden until you choose.
          </p>
        </div>
        <div className="pill-row">
          <button type="button" className="btn btn-primary btn-sm" onClick={() => (user ? setCreateOpen(true) : showToast('Sign in to post a deal.'))}>
            <Plus size={15} /> Post Deal
          </button>
          <button type="button" className={`pill-btn ${tab === 'browse' ? 'active' : ''}`} onClick={() => setTab('browse')}>Browse</button>
          <button type="button" className={`pill-btn ${tab === 'my-items' ? 'active' : ''}`} onClick={() => setTab('my-items')}>My Listings</button>
          <button type="button" className={`pill-btn ${tab === 'enquiries' ? 'active' : ''}`} onClick={() => setTab('enquiries')}>Enquiries</button>
          <button type="button" className={`pill-btn ${tab === 'policy' ? 'active' : ''}`} onClick={() => setTab('policy')}>Safety & Spots</button>
        </div>
      </div>

      {tab === 'browse' && (
        <>
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div className="grid-3" style={{ gap: 12 }}>
              <input
                className="input"
                placeholder="Search Grewal, Casio fx-991EX, drafter..."
                value={filters.search}
                onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              />
              <select className="select" value={filters.listing_type} onChange={(e) => setFilters({ ...filters, listing_type: e.target.value })}>
                <option value="all">All Types (Sale / Rent / Lend / Swap)</option>
                <option value="sale">For Sale</option>
                <option value="rent">For Rent</option>
                <option value="lend">Lending</option>
                <option value="exchange">Exchange / Swap</option>
              </select>
              <select className="select" value={filters.sort} onChange={(e) => setFilters({ ...filters, sort: e.target.value })}>
                <option value="newest">Newest First</option>
                <option value="price_asc">Price: Low to High</option>
                <option value="price_desc">Price: High to Low</option>
              </select>
            </div>
            <div className="pill-row">
              {CATEGORIES.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  className={`pill-btn ${filters.category === c.id ? 'active' : ''}`}
                  onClick={() => setFilters({ ...filters, category: c.id })}
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid-3">
            {items.map((item) => {
              const imgSrc = item.images?.[0] ? getMediaUrl(item.images[0]) : (FALLBACK_IMAGES[item.category] || bookImg);
              return (
                <article key={item.id} className="card" style={{ padding: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                  <div style={{ position: 'relative', height: 180 }}>
                    <img src={imgSrc} alt={item.title} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                    <div style={{ position: 'absolute', top: 10, left: 10, display: 'flex', gap: 6 }}>
                      <span className="badge" style={{ textTransform: 'uppercase' }}>{item.listing_type}</span>
                      <span className="badge badge-muted">{item.condition}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleSave('marketplace', item.id)}
                      className="btn btn-secondary btn-sm"
                      style={{ position: 'absolute', top: 10, right: 10, padding: 7 }}
                    >
                      <Bookmark size={14} fill={isSaved('marketplace', item.id) ? '#34d399' : 'none'} />
                    </button>
                  </div>
                  <div style={{ padding: 18, display: 'flex', flexDirection: 'column', gap: 8, flex: 1 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                      <h3 style={{ margin: 0, fontSize: '1.04rem' }}>{item.title}</h3>
                      <strong style={{ color: '#34d399', whiteSpace: 'nowrap' }}>₹{Number(item.price).toLocaleString()}</strong>
                    </div>
                    <p style={{ margin: 0, fontSize: '0.83rem', color: 'var(--text-secondary)' }}>{item.description}</p>
                    <div style={{ fontSize: '0.77rem', color: 'var(--text-muted)' }}>
                      Seller: <strong>{item.seller_name}</strong> • {item.meetup_spot_detail?.name || item.location}
                    </div>
                    {item.return_terms && (
                      <div style={{ fontSize: '0.76rem', color: '#fcd34d' }}>Terms: {item.return_terms}</div>
                    )}
                    <div style={{ marginTop: 'auto', display: 'flex', gap: 8, paddingTop: 8 }}>
                      <button type="button" className="btn btn-primary btn-sm" style={{ flex: 1 }} onClick={() => setEnquiryItem(item)}>
                        <MessageCircle size={14} /> Express Interest
                      </button>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReportTarget({ type: 'marketplace', id: item.id, label: item.title })}>
                        <Flag size={13} />
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
            {items.length === 0 && (
              <div className="card" style={{ gridColumn: '1 / -1' }}>
                <EmptyState
                  title="We couldn't find what you're looking for."
                  message="No Campus Deals match your current category or search filter."
                />
              </div>
            )}
          </div>
        </>
      )}

      {tab === 'my-items' && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>My Marketplace Listings</h3>
          {!user ? (
            <p style={{ color: 'var(--text-secondary)' }}>Sign in to manage your listings.</p>
          ) : (
            <div className="grid-2">
              {myItems.map((it) => (
                <div key={it.id} style={{ padding: 14, borderRadius: 12, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>{it.title}</strong>
                    <span className={`badge ${it.status === 'available' ? '' : 'badge-warn'}`}>{it.status}</span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', margin: '6px 0' }}>
                    ₹{it.price} • Expires: {new Date(it.expires_at).toLocaleDateString()}
                  </div>
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    {it.status === 'available' && (
                      <>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => updateListingStatus(it.id, 'sold')}>Mark Sold</button>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => updateListingStatus(it.id, 'unavailable')}>Mark Unavailable</button>
                      </>
                    )}
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => renewListing(it.id)}>
                      <RefreshCw size={13} /> Renew +60d
                    </button>
                  </div>
                </div>
              ))}
              {myItems.length === 0 && <p style={{ color: 'var(--text-muted)' }}>You haven't posted any Campus Deals yet.</p>}
            </div>
          )}
        </div>
      )}

      {tab === 'enquiries' && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Private Buyer & Seller Enquiries</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {enquiries.map((eq) => (
              <div key={eq.id} style={{ padding: 14, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong>{eq.item_title} — from {eq.buyer_name}</strong>
                  <span className="badge">{eq.status}</span>
                </div>
                <p style={{ margin: '6px 0', fontSize: '0.84rem' }}>
                  {eq.message} {eq.offered_price ? `(Offer: ₹${eq.offered_price})` : ''}
                </p>
                {eq.seller_reply && (
                  <div style={{ fontSize: '0.82rem', color: '#34d399' }}>Seller Reply: {eq.seller_reply}</div>
                )}
                {user && eq.buyer !== user.id && eq.status === 'sent' && (
                  <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => replyEnquiry(eq.id, 'Available — let us meet at CUCEK Main Gate Booth.', 'accepted')}>
                      Accept & Suggest Meetup
                    </button>
                    <button type="button" className="btn btn-danger btn-sm" onClick={() => replyEnquiry(eq.id, 'Sorry, no longer available.', 'declined')}>
                      Decline
                    </button>
                  </div>
                )}
              </div>
            ))}
            {enquiries.length === 0 && <p style={{ color: 'var(--text-muted)' }}>No enquiries yet.</p>}
          </div>
        </div>
      )}

      {tab === 'policy' && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
              <ShieldAlert size={18} color="#fcd34d" /> Prohibited-Items Policy
            </h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{policy?.prohibited_items_policy}</p>
            <div className="pill-row">
              <span className="badge">Max {policy?.max_images_per_listing || 6} images/listing</span>
              <span className="badge">Max {policy?.max_image_size_mb || 5} MB/image</span>
              <span className="badge">Auto-expire {policy?.listing_expiry_days || 60} days</span>
            </div>
          </div>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Approved CUCEK Meetup Spots</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {spots.map((s) => (
                <div key={s.id} style={{ padding: 12, borderRadius: 10, background: '#08100b', border: '1px solid var(--border-subtle)' }}>
                  <strong>{s.name}</strong>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{s.landmark} — {s.description}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Create Listing Modal */}
      {createOpen && (
        <div className="modal-backdrop" onClick={() => setCreateOpen(false)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <h3 style={{ margin: 0 }}>Post a Campus Deal</h3>
              <button type="button" onClick={() => setCreateOpen(false)} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <form onSubmit={createListing} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div>
                <label className="label">Item Title</label>
                <input className="input" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Digital Signal Processing Textbook" />
              </div>
              <div className="grid-3" style={{ gap: 10 }}>
                <div>
                  <label className="label">Category</label>
                  <select className="select" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                    <option value="books">Books & Notes</option>
                    <option value="electronics">Electronics</option>
                    <option value="stationary">Stationery</option>
                    <option value="vehicles">Bicycles & Commute</option>
                    <option value="furniture">Hostel Gear</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="label">Type</label>
                  <select className="select" value={form.listing_type} onChange={(e) => setForm({ ...form, listing_type: e.target.value })}>
                    <option value="sale">Sale</option>
                    <option value="rent">Rent</option>
                    <option value="lend">Lend</option>
                    <option value="exchange">Exchange</option>
                  </select>
                </div>
                <div>
                  <label className="label">Price (INR)</label>
                  <input className="input" type="number" min="0" required value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="label">Description</label>
                <textarea className="textarea" rows={2} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
              <div className="grid-2" style={{ gap: 10 }}>
                <div>
                  <label className="label">Condition</label>
                  <select className="select" value={form.condition} onChange={(e) => setForm({ ...form, condition: e.target.value })}>
                    <option>Like New</option>
                    <option>Excellent</option>
                    <option>Good</option>
                    <option>Used</option>
                  </select>
                </div>
                <div>
                  <label className="label">Suggested Safe CUCEK Meetup Spot</label>
                  <select className="select" value={form.meetup_spot} onChange={(e) => setForm({ ...form, meetup_spot: e.target.value })}>
                    <option value="">Select approved campus spot</option>
                    {spots.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                </div>
              </div>
              {(form.listing_type === 'rent' || form.listing_type === 'lend' || form.listing_type === 'exchange') && (
                <div className="grid-3" style={{ gap: 10 }}>
                  <input className="input" type="date" value={form.availability_start} onChange={(e) => setForm({ ...form, availability_start: e.target.value })} />
                  <input className="input" type="date" value={form.availability_end} onChange={(e) => setForm({ ...form, availability_end: e.target.value })} />
                  <input className="input" placeholder="Return / swap terms" value={form.return_terms} onChange={(e) => setForm({ ...form, return_terms: e.target.value })} />
                </div>
              )}
              <div>
                <label className="label">Upload Photos (JPEG/PNG/WEBP, max 5 MB)</label>
                <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
                  <Upload size={14} /> {uploading ? 'Uploading...' : `Add Photo (${form.images.length}/6)`}
                  <input type="file" accept="image/*" hidden onChange={handleUploadImage} />
                </label>
              </div>
              <label style={{ fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                <input type="checkbox" checked={form.policyAccepted} onChange={(e) => setForm({ ...form, policyAccepted: e.target.checked })} />
                <span><CheckCircle2 size={12} color="#34d399" /> I confirm this item complies with Campus Deals Prohibited-Items Policy.</span>
              </label>
              <button type="submit" className="btn btn-primary">Publish Listing</button>
            </form>
          </div>
        </div>
      )}

      {/* Private Enquiry Modal */}
      {enquiryItem && (
        <div className="modal-backdrop" onClick={() => setEnquiryItem(null)}>
          <div className="modal-panel" style={{ maxWidth: 460 }} onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Enquire: {enquiryItem.title}</h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
              Your message goes privately to {enquiryItem.seller_name} without exposing personal phone numbers publicly.
            </p>
            <form onSubmit={sendEnquiry} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <textarea className="textarea" rows={3} required placeholder="Is this available after 4:30 PM at Main Gate?" value={enquiryText} onChange={(e) => setEnquiryText(e.target.value)} />
              <input className="input" type="number" placeholder="Optional offer price (INR)" value={offeredPrice} onChange={(e) => setOfferedPrice(e.target.value)} />
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setEnquiryItem(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Send Private Enquiry</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ReportModal target={reportTarget} onClose={() => setReportTarget(null)} />
    </div>
  );
}
