import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import { Leaf, LogOut, Shield, Store, Building2, User } from 'lucide-react';
import Login from './pages/Login';
import RestaurantPortal from './pages/RestaurantPortal';
import NGOPortal from './pages/NGOPortal';
import AdminDashboard from './pages/AdminDashboard';

function App() {
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [role, setRole] = useState(localStorage.getItem('role'));
  const [userName, setUserName] = useState(localStorage.getItem('userName') || '');

  const API_URL = `http://${window.location.hostname}:8000`;

  // Fetch fresh user details when token exists
  useEffect(() => {
    if (token && !userName) {
      axios.get(`${API_URL}/users/me`, {
        headers: { Authorization: `Bearer ${token}` }
      }).then(res => {
        const name = res.data.name || res.data.username;
        setUserName(name);
        localStorage.setItem('userName', name);
        if (res.data.role !== role) {
          setRole(res.data.role);
          localStorage.setItem('role', res.data.role);
        }
      }).catch(err => {
        console.error("Token invalid or expired", err);
        handleLogout();
      });
    }
  }, [token]);

  const handleLogin = (newToken, newRole, name = '') => {
    localStorage.setItem('token', newToken);
    localStorage.setItem('role', newRole);
    if (name) localStorage.setItem('userName', name);
    setToken(newToken);
    setRole(newRole);
    setUserName(name);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('role');
    localStorage.removeItem('userName');
    setToken(null);
    setRole(null);
    setUserName('');
  };

  const getRolePath = (userRole) => {
    switch (userRole) {
      case 'admin': return '/admin';
      case 'ngo': return '/receiver';
      case 'restaurant': return '/donor';
      default: return '/login';
    }
  };

  const renderRoleBadge = () => {
    if (!role) return null;
    const config = {
      admin: { label: 'ADMINISTRATOR', color: '#8b5cf6', icon: <Shield size={14} /> },
      ngo: { label: 'RECEIVER (NGO)', color: '#10b981', icon: <Building2 size={14} /> },
      restaurant: { label: 'DONOR (RESTAURANT)', color: '#f59e0b', icon: <Store size={14} /> },
    };
    const c = config[role] || config.restaurant;

    return (
      <span style={{
        background: `${c.color}22`,
        color: c.color,
        border: `1px solid ${c.color}44`,
        padding: '4px 12px',
        borderRadius: '20px',
        fontSize: '0.8rem',
        fontWeight: 700,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '6px'
      }}>
        {c.icon} {c.label}
      </span>
    );
  };

  return (
    <BrowserRouter>
      {token && (
        <nav style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 2rem' }}>
          <div className="brand text-gradient" style={{ fontSize: '1.6rem', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <Leaf size={28} style={{ color: 'var(--primary)' }} />
            EcoRoute
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
            {renderRoleBadge()}

            {userName && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.9rem', color: 'var(--text)' }}>
                <User size={16} style={{ color: 'var(--text-muted)' }} />
                <strong>{userName}</strong>
              </div>
            )}

            <button 
              onClick={handleLogout} 
              className="btn btn-secondary" 
              style={{ padding: '8px 16px', width: 'auto', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem' }}
            >
              <LogOut size={16} /> Logout
            </button>
          </div>
        </nav>
      )}

      <div className="container animate-fade">
        <Routes>
          {/* Root Path Redirect */}
          <Route path="/" element={token ? <Navigate to={getRolePath(role)} replace /> : <Navigate to="/login" replace />} />
          
          {/* Login Path */}
          <Route path="/login" element={token ? <Navigate to={getRolePath(role)} replace /> : <Login onLogin={handleLogin} />} />
          
          {/* Donor / Restaurant Portal */}
          <Route 
            path="/donor" 
            element={
              !token ? <Navigate to="/login" replace /> : 
              role === 'restaurant' ? <RestaurantPortal /> : 
              <Navigate to={getRolePath(role)} replace />
            } 
          />

          {/* Receiver / NGO Portal */}
          <Route 
            path="/receiver" 
            element={
              !token ? <Navigate to="/login" replace /> : 
              role === 'ngo' ? <NGOPortal /> : 
              <Navigate to={getRolePath(role)} replace />
            } 
          />

          {/* Admin Dashboard */}
          <Route 
            path="/admin" 
            element={
              !token ? <Navigate to="/login" replace /> : 
              role === 'admin' ? <AdminDashboard /> : 
              <Navigate to={getRolePath(role)} replace />
            } 
          />

          {/* Catch-all Fallback */}
          <Route path="*" element={<Navigate to={token ? getRolePath(role) : "/login"} replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
