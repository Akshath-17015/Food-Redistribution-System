import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { PlusCircle, Clock, PackageCheck, AlertTriangle, Trash2, Edit3, UserCheck, XCircle } from 'lucide-react';

export default function RestaurantPortal() {
  const [offers, setOffers] = useState([]);
  const [formData, setFormData] = useState({ food_type: '', quantity: '', expiry_hours: '', auto_accept: true });
  const [error, setError] = useState('');
  const [editingId, setEditingId] = useState(null);
  
  const token = localStorage.getItem('token');
  const API_URL = `http://${window.location.hostname}:8000`;

  const fetchOffers = async () => {
    try {
      const res = await axios.get(`${API_URL}/offers/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      // For manual mode, we also need to see if there are any bids for our negotiating offers
      // The backend returns offers. Let's fetch all bids if we have negotiating offers.
      setOffers(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchOffers();
    const interval = setInterval(fetchOffers, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editingId) {
        await axios.put(`${API_URL}/offers/${editingId}`, {
          food_type: formData.food_type,
          quantity: parseInt(formData.quantity, 10),
          expiry_hours: parseInt(formData.expiry_hours, 10)
        }, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setEditingId(null);
      } else {
        await axios.post(`${API_URL}/offers`, {
          food_type: formData.food_type,
          quantity: parseInt(formData.quantity, 10),
          expiry_hours: parseInt(formData.expiry_hours, 10),
          auto_accept: formData.auto_accept
        }, {
          headers: { Authorization: `Bearer ${token}` }
        });
      }
      setFormData({ food_type: '', quantity: '', expiry_hours: '', auto_accept: true });
      fetchOffers();
    } catch (err) {
      setError(err.response?.data?.detail || "Error deploying agent.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Are you sure you want to delete this offer?")) return;
    try {
      await axios.delete(`${API_URL}/offers/${id}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchOffers();
    } catch (err) {
      console.error(err);
    }
  };

  const handleEdit = (offer) => {
    setEditingId(offer.id);
    setFormData({ 
      food_type: offer.food_type, 
      quantity: offer.quantity, 
      expiry_hours: offer.expiry_hours,
      auto_accept: offer.auto_accept 
    });
  };

  const handleBidResponse = async (bidId, accept) => {
    try {
      await axios.post(`${API_URL}/bids/${bidId}/respond?accept=${accept}`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchOffers();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="grid grid-cols-2" style={{ marginTop: '2rem' }}>
      <div className="glass-panel">
        <h2 className="text-gradient" style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <PlusCircle /> {editingId ? 'Update Food Offer' : 'Post Surplus Food'}
        </h2>
        
        {error && <div style={{ padding: '10px', background: 'rgba(239, 68, 68, 0.1)', color: 'var(--danger)', borderRadius: '8px', marginBottom: '1rem', fontSize: '0.9rem' }}>{error}</div>}
        
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="Food Item (e.g., Rice, Bread)"
            className="input-field"
            value={formData.food_type}
            onChange={(e) => setFormData({...formData, food_type: e.target.value})}
            required
          />
          <div style={{ display: 'flex', gap: '1rem' }}>
            <input
              type="number"
              placeholder="Quantity"
              className="input-field"
              value={formData.quantity}
              onChange={(e) => setFormData({...formData, quantity: e.target.value})}
              required
            />
            <input
              type="number"
              placeholder="Expiry (Hrs)"
              className="input-field"
              value={formData.expiry_hours}
              onChange={(e) => setFormData({...formData, expiry_hours: e.target.value})}
              required
            />
          </div>

          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer' }}>
              <input 
                type="checkbox" 
                checked={formData.auto_accept} 
                onChange={(e) => setFormData({...formData, auto_accept: e.target.checked})}
                style={{ width: '18px', height: '18px' }}
              />
              <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                <strong>Enable Agent-Based Acceptance</strong> (Automatic matching)
              </span>
            </label>
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button type="submit" className="btn btn-primary" style={{ flex: 1 }}>
              {editingId ? 'Update Offer' : 'Deploy Agent'}
            </button>
            {editingId && (
              <button type="button" className="btn btn-secondary" onClick={() => {
                setEditingId(null);
                setFormData({ food_type: '', quantity: '', expiry_hours: '', auto_accept: true });
              }}>Cancel</button>
            )}
          </div>
        </form>
      </div>

      <div className="glass-panel" style={{ maxHeight: '80vh', overflowY: 'auto' }}>
        <h2 style={{ marginBottom: '1.5rem' }}>Active Inventory & Agent Tasks</h2>
        {offers.length === 0 ? (
          <p style={{ color: 'var(--text-muted)' }}>Your inventory is currently empty.</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {offers.map(offer => (
              <div key={offer.id} className="card" style={{ borderLeft: offer.status === 'negotiating' ? '4px solid #f59e0b' : offer.status === 'assigned' ? '4px solid var(--success)' : '4px solid transparent' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <h3 style={{ fontSize: '1.2rem', marginBottom: '0.2rem' }}>{offer.quantity}x {offer.food_type}</h3>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Status: {offer.status.toUpperCase()}</p>
                  </div>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button className="icon-btn" onClick={() => handleEdit(offer)}><Edit3 size={16}/></button>
                    <button className="icon-btn" style={{ color: 'var(--danger)' }} onClick={() => handleDelete(offer.id)}><Trash2 size={16}/></button>
                  </div>
                </div>

                {offer.status === 'negotiating' && (
                  <div style={{ marginTop: '1rem', padding: '10px', background: 'rgba(245, 158, 11, 0.05)', borderRadius: '8px' }}>
                    <p style={{ fontSize: '0.8rem', fontWeight: 600, marginBottom: '8px' }}>Agent found a match! Manual approval required:</p>
                    {offer.bids && offer.bids.filter(b => b.status === 'pending').map(bid => (
                      <div key={bid.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(255,255,255,0.05)', padding: '8px', borderRadius: '4px' }}>
                        <div>
                          <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{bid.ngo_name || `NGO #${bid.ngo_id}`}</div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Match Confidence: {((bid.confidence || 0) * 100).toFixed(0)}%</div>
                        </div>
                        <div style={{ display: 'flex', gap: '5px' }}>
                          <button className="btn btn-primary" style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => handleBidResponse(bid.id, true)}>Accept</button>
                          <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => handleBidResponse(bid.id, false)}>Reject</button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
