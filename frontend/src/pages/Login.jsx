import React, { useState } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { UserCircle, Shield, Building2, Store, ArrowRight, KeyRound } from 'lucide-react';
import LocationPicker from '../components/LocationPicker';

export default function Login({ onLogin }) {
  const navigate = useNavigate();
  const [isRegister, setIsRegister] = useState(false);
  const [activeRoleTab, setActiveRoleTab] = useState('restaurant'); // 'restaurant', 'ngo', 'admin'
  const [formData, setFormData] = useState({
    username: '', password: '', role: 'restaurant', name: '', lat: '', lon: ''
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const API_URL = `http://${window.location.hostname}:8000`;

  const getRolePath = (role) => {
    switch (role) {
      case 'admin': return '/admin';
      case 'ngo': return '/receiver';
      case 'restaurant': return '/donor';
      default: return '/donor';
    }
  };

  const getErrorMessage = (err) => {
    if (err.response?.data?.detail) {
      return err.response.data.detail;
    }
    if (!err.response) {
      return `Cannot connect to backend server at ${API_URL}. Please ensure backend is running!`;
    }
    return "Authentication failed";
  };

  const handleQuickLogin = async (username, password) => {
    setError('');
    setLoading(true);
    try {
      const res = await axios.post(`${API_URL}/auth/login`, new URLSearchParams({
        username,
        password
      }));

      const userRes = await axios.get(`${API_URL}/users/me`, {
        headers: { Authorization: `Bearer ${res.data.access_token}` }
      });

      const role = userRes.data.role;
      const name = userRes.data.name || userRes.data.username;
      
      onLogin(res.data.access_token, role, name);
      navigate(getRolePath(role), { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isRegister) {
        await axios.post(`${API_URL}/auth/register`, {
          username: formData.username,
          password: formData.password,
          role: activeRoleTab,
          name: formData.name || formData.username,
          latitude: (formData.lat !== '' && formData.lat !== null && !isNaN(parseFloat(formData.lat))) ? parseFloat(formData.lat) : 28.6139,
          longitude: (formData.lon !== '' && formData.lon !== null && !isNaN(parseFloat(formData.lon))) ? parseFloat(formData.lon) : 77.2090
        });
        
        const res = await axios.post(`${API_URL}/auth/login`, new URLSearchParams({
          username: formData.username,
          password: formData.password
        }));
        onLogin(res.data.access_token, activeRoleTab, formData.name || formData.username);
        navigate(getRolePath(activeRoleTab), { replace: true });
      } else {
        const res = await axios.post(`${API_URL}/auth/login`, new URLSearchParams({
          username: formData.username,
          password: formData.password
        }));
        
        const userRes = await axios.get(`${API_URL}/users/me`, {
          headers: { Authorization: `Bearer ${res.data.access_token}` }
        });
        
        const role = userRes.data.role;
        const name = userRes.data.name || userRes.data.username;
        onLogin(res.data.access_token, role, name);
        navigate(getRolePath(role), { replace: true });
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '520px', margin: '3rem auto' }}>
      <div className="glass-panel" style={{ padding: '2.5rem' }}>
        
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <h2 className="text-gradient" style={{ fontSize: '2.2rem', marginBottom: '0.5rem' }}>
            {isRegister ? 'Join EcoRoute' : 'Welcome to EcoRoute'}
          </h2>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem' }}>
            Multi-Agent Surplus Food Redistribution Network
          </p>
        </div>

        {/* Quick Demo Accounts Selector */}
        {!isRegister && (
          <div style={{ background: 'rgba(0, 0, 0, 0.25)', padding: '1.2rem', borderRadius: '12px', marginBottom: '2rem', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <p style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.8rem', textAlign: 'center', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              ⚡ 1-Click Quick Demo Login
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.6rem' }}>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={loading}
                onClick={() => handleQuickLogin('spice_garden', 'rest123')}
                style={{ padding: '10px 6px', fontSize: '0.8rem', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', border: '1px solid rgba(245, 158, 11, 0.4)' }}
              >
                <Store size={18} style={{ color: '#f59e0b' }} />
                <span>Donor</span>
                <span style={{ fontSize: '0.7rem', color: '#f59e0b' }}>Spice Garden</span>
              </button>

              <button
                type="button"
                className="btn btn-secondary"
                disabled={loading}
                onClick={() => handleQuickLogin('hope_foundation', 'ngo123')}
                style={{ padding: '10px 6px', fontSize: '0.8rem', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', border: '1px solid rgba(16, 185, 129, 0.4)' }}
              >
                <Building2 size={18} style={{ color: '#10b981' }} />
                <span>Receiver</span>
                <span style={{ fontSize: '0.7rem', color: '#10b981' }}>Hope NGO</span>
              </button>

              <button
                type="button"
                className="btn btn-secondary"
                disabled={loading}
                onClick={() => handleQuickLogin('admin', 'admin123')}
                style={{ padding: '10px 6px', fontSize: '0.8rem', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', border: '1px solid rgba(139, 92, 246, 0.4)' }}
              >
                <Shield size={18} style={{ color: '#8b5cf6' }} />
                <span>Admin</span>
                <span style={{ fontSize: '0.7rem', color: '#8b5cf6' }}>System Admin</span>
              </button>
            </div>
          </div>
        )}

        {isRegister && (
          <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.5rem', background: 'rgba(0,0,0,0.3)', padding: '4px', borderRadius: '10px' }}>
            <button
              type="button"
              onClick={() => setActiveRoleTab('restaurant')}
              style={{
                flex: 1, padding: '8px', borderRadius: '8px', border: 'none', cursor: 'pointer', fontWeight: 600, fontSize: '0.85rem',
                background: activeRoleTab === 'restaurant' ? 'var(--primary)' : 'transparent',
                color: activeRoleTab === 'restaurant' ? '#fff' : 'var(--text-muted)'
              }}
            >
              Donor / Restaurant
            </button>
            <button
              type="button"
              onClick={() => setActiveRoleTab('ngo')}
              style={{
                flex: 1, padding: '8px', borderRadius: '8px', border: 'none', cursor: 'pointer', fontWeight: 600, fontSize: '0.85rem',
                background: activeRoleTab === 'ngo' ? 'var(--success)' : 'transparent',
                color: activeRoleTab === 'ngo' ? '#fff' : 'var(--text-muted)'
              }}
            >
              Receiver / NGO
            </button>
          </div>
        )}
        
        {error && (
          <div style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.15)', color: 'var(--danger)', borderRadius: '8px', marginBottom: '1.5rem', textAlign: 'center', fontSize: '0.9rem' }}>
            {error}
          </div>
        )}
        
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="Username"
            className="input-field"
            value={formData.username}
            onChange={(e) => setFormData({...formData, username: e.target.value})}
            required
          />
          <input
            type="password"
            placeholder="Password"
            className="input-field"
            value={formData.password}
            onChange={(e) => setFormData({...formData, password: e.target.value})}
            required
          />
          
          {isRegister && (
            <>
              <input
                type="text"
                placeholder="Organization Name"
                className="input-field"
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
              />
              
              <LocationPicker 
                onLocationSelect={(lat, lon) => {
                  setFormData(prev => ({ ...prev, lat: lat, lon: lon }));
                }} 
              />
            </>
          )}
          
          <button type="submit" className="btn btn-primary" disabled={loading} style={{ marginTop: '1rem', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px' }}>
            {loading ? 'Authenticating...' : (isRegister ? 'Register & Launch Portal' : 'Login')} <ArrowRight size={18} />
          </button>
        </form>
        
        <p style={{ textAlign: 'center', marginTop: '1.8rem', color: 'var(--text-muted)', fontSize: '0.9rem' }}>
          {isRegister ? 'Already have an account? ' : "Don't have an account? "}
          <span 
            style={{ color: 'var(--primary)', cursor: 'pointer', fontWeight: 'bold', textDecoration: 'underline' }}
            onClick={() => setIsRegister(!isRegister)}
          >
            {isRegister ? 'Sign In' : 'Register New Account'}
          </span>
        </p>

      </div>
    </div>
  );
}
