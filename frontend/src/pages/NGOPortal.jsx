import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Settings, CheckCircle2, Navigation, Clock, XCircle } from 'lucide-react';

export default function NGOPortal() {
  const [bids, setBids] = useState([]);
  const [formData, setFormData] = useState({ requested_food_types: 'all', max_distance_km: 20.0 });
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');
  
  const token = localStorage.getItem('token');
  const API_URL = `http://${window.location.hostname}:8000`;

  const fetchBids = async () => {
    try {
      const res = await axios.get(`${API_URL}/bids/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setBids(res.data);
    } catch (err) {
      console.error("Error fetching bids", err);
    }
  };

  const fetchAgentConfig = async () => {
    try {
      const res = await axios.get(`${API_URL}/agent/config`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.data) {
        setFormData({
          requested_food_types: res.data.requested_food_types || 'all',
          max_distance_km: res.data.max_distance_km || 20.0
        });
      }
    } catch (err) {
      console.error("Error fetching agent config", err);
    }
  };

  useEffect(() => {
    fetchAgentConfig();
    fetchBids();
    const interval = setInterval(fetchBids, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleConfigSubmit = async (e) => {
    e.preventDefault();
    setStatusMsg('');
    setError('');
    try {
      await axios.post(`${API_URL}/agent/config`, {
        requested_food_types: formData.requested_food_types,
        max_distance_km: parseFloat(formData.max_distance_km)
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setStatusMsg('Agent configuration updated successfully. Your agent is now scouting for matches.');
      fetchBids();
    } catch (err) {
      setStatusMsg('');
      const errorMsg = err.response?.data?.detail || 'Error updating agent.';
      setError(errorMsg);
    }
  };

  const renderBidStatus = (bid) => {
    if (bid.status === 'accepted') {
      return (
        <span style={{ color: 'var(--success)', display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 'bold' }}>
          <CheckCircle2 size={18}/> Secured
        </span>
      );
    }
    if (bid.status === 'pending') {
      return (
        <span style={{ color: '#f59e0b', display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 'bold' }}>
          <Clock size={18}/> Pending Approval
        </span>
      );
    }
    return (
      <span style={{ color: 'var(--danger)', display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 'bold' }}>
        <XCircle size={18}/> Declined
      </span>
    );
  };

  return (
    <div className="grid grid-cols-2" style={{ marginTop: '2rem' }}>
      <div className="glass-panel">
        <h2 className="text-gradient" style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Settings /> Configure Negotiator Agent
        </h2>
        <p style={{ color: 'var(--text-muted)', marginBottom: '1.5rem' }}>
          Set your agent's parameters. It will autonomously bid on incoming food offers across the metropolitan colonies based on distance and your trust score.
        </p>
        
        {statusMsg && <div style={{ padding: '10px', background: 'rgba(16, 185, 129, 0.1)', color: 'var(--success)', borderRadius: '8px', marginBottom: '1rem' }}>{statusMsg}</div>}
        {error && <div style={{ padding: '10px', background: 'rgba(239, 68, 68, 0.1)', color: 'var(--danger)', borderRadius: '8px', marginBottom: '1rem', fontSize: '0.9rem' }}>{error}</div>}
        
        <form onSubmit={handleConfigSubmit}>
          <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-muted)', fontSize: '0.9rem' }}>Requested Food Types (comma separated, or "all")</label>
          <input
            type="text"
            className="input-field"
            value={formData.requested_food_types}
            onChange={(e) => setFormData({...formData, requested_food_types: e.target.value})}
          />
          
          <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-muted)', fontSize: '0.9rem' }}>Maximum Distance Range (km)</label>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Navigation size={18} style={{ color: 'var(--text-muted)' }}/>
            <input
              type="number"
              step="0.1"
              className="input-field"
              value={formData.max_distance_km}
              onChange={(e) => setFormData({...formData, max_distance_km: e.target.value})}
              style={{ marginBottom: 0 }}
            />
          </div>
          
          <button type="submit" className="btn btn-primary" style={{ marginTop: '1.5rem' }}>Update Agent Instructions</button>
        </form>
      </div>

      <div className="glass-panel" style={{ maxHeight: '80vh', overflowY: 'auto' }}>
        <h2 style={{ marginBottom: '1.5rem' }}>Incoming Resources Secured</h2>
        {bids.length === 0 ? (
          <p style={{ color: 'var(--text-muted)' }}>Your agent is actively scouting for food...</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {bids.map(bid => (
              <div key={bid.bid_id} className="card" style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                borderLeft: bid.status === 'accepted' ? '4px solid var(--success)' : bid.status === 'pending' ? '4px solid #f59e0b' : '4px solid var(--danger)'
              }}>
                <div>
                  <h3 style={{ fontSize: '1.2rem', marginBottom: '0.2rem' }}>{bid.offer.food_type}</h3>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Quantity: {bid.offer.quantity} units</span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>• Match Confidence: {((bid.confidence || 0) * 100).toFixed(0)}%</span>
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  {renderBidStatus(bid)}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

