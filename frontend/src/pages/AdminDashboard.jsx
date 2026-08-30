import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { BarChart3, Users, Route, Zap, Package, CheckCircle2, AlertTriangle, Clock, MapPin } from 'lucide-react';

export default function AdminDashboard() {
  const [metrics, setMetrics] = useState({ 
    total_offers: 0, assigned: 0, available: 0, hub: 0, wasted: 0, 
    locations: [], users: [], offers: [], bids: [] 
  });
  const [activeTab, setActiveTab] = useState('overview');
  const token = localStorage.getItem('token');
  const API_URL = `http://${window.location.hostname}:8000`;

  const fetchMetrics = async () => {
    try {
      const res = await axios.get(`${API_URL}/admin/metrics`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setMetrics(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchMetrics();
    const interval = setInterval(fetchMetrics, 5000);
    return () => clearInterval(interval);
  }, []);

  const statusBadge = (status) => {
    const styles = {
      assigned:    { bg: 'rgba(16,185,129,0.15)', color: '#10b981', icon: <CheckCircle2 size={14}/> },
      negotiating: { bg: 'rgba(245,158,11,0.15)', color: '#f59e0b', icon: <Clock size={14}/> },
      available:   { bg: 'rgba(59,130,246,0.15)',  color: '#3b82f6', icon: <Clock size={14}/> },
      hub:         { bg: 'rgba(99,102,241,0.15)',  color: '#6366f1', icon: <Package size={14}/> },
      wasted:      { bg: 'rgba(239,68,68,0.15)',   color: '#ef4444', icon: <AlertTriangle size={14}/> },
      accepted:    { bg: 'rgba(16,185,129,0.15)',  color: '#10b981', icon: <CheckCircle2 size={14}/> },
      pending:     { bg: 'rgba(245,158,11,0.15)',  color: '#f59e0b', icon: <Clock size={14}/> },
      rejected:    { bg: 'rgba(239,68,68,0.15)',   color: '#ef4444', icon: <AlertTriangle size={14}/> },
    };
    const s = styles[status] || styles.pending;
    return (
      <span style={{ background: s.bg, color: s.color, padding: '4px 10px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
        {s.icon} {status.toUpperCase()}
      </span>
    );
  };

  const roleBadge = (role) => {
    const colors = { restaurant: '#f59e0b', ngo: '#10b981', admin: '#8b5cf6' };
    const labels = { restaurant: 'DONOR', ngo: 'RECEIVER', admin: 'ADMIN' };
    return (
      <span style={{ background: `${colors[role]}22`, color: colors[role], padding: '3px 8px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700 }}>
        {labels[role] || role.toUpperCase()}
      </span>
    );
  };

  const tabStyle = (tab) => ({
    padding: '10px 20px', cursor: 'pointer', fontWeight: 600, fontSize: '0.95rem',
    background: activeTab === tab ? 'rgba(79,70,229,0.2)' : 'transparent',
    color: activeTab === tab ? 'var(--primary)' : 'var(--text-muted)',
    border: 'none', borderBottom: activeTab === tab ? '2px solid var(--primary)' : '2px solid transparent',
    transition: 'all 0.2s ease'
  });

  return (
    <div style={{ marginTop: '2rem' }}>
      <h2 className="text-gradient" style={{ fontSize: '2rem', display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '2rem' }}>
        <Zap /> Multi-Agent Orchestrator Control
      </h2>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '1rem', marginBottom: '2rem' }}>
        <div className="glass-panel" style={{ textAlign: 'center', padding: '1.2rem' }}>
          <BarChart3 size={28} style={{ color: 'var(--primary)' }} />
          <h3 style={{ fontSize: '2rem', fontWeight: 800, margin: '0.3rem 0 0' }}>{metrics.total_offers}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Total Offers</p>
        </div>
        <div className="glass-panel" style={{ textAlign: 'center', padding: '1.2rem', borderTop: '3px solid #10b981' }}>
          <CheckCircle2 size={28} style={{ color: '#10b981' }} />
          <h3 style={{ fontSize: '2rem', fontWeight: 800, margin: '0.3rem 0 0', color: '#10b981' }}>{metrics.assigned}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Assigned</p>
        </div>
        <div className="glass-panel" style={{ textAlign: 'center', padding: '1.2rem', borderTop: '3px solid #f59e0b' }}>
          <Clock size={28} style={{ color: '#f59e0b' }} />
          <h3 style={{ fontSize: '2rem', fontWeight: 800, margin: '0.3rem 0 0', color: '#f59e0b' }}>{metrics.negotiating || 0}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Negotiating</p>
        </div>
        <div className="glass-panel" style={{ textAlign: 'center', padding: '1.2rem', borderTop: '3px solid #3b82f6' }}>
          <Package size={28} style={{ color: '#3b82f6' }} />
          <h3 style={{ fontSize: '2rem', fontWeight: 800, margin: '0.3rem 0 0', color: '#3b82f6' }}>{metrics.hub}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Sent to Hub</p>
        </div>
        <div className="glass-panel" style={{ textAlign: 'center', padding: '1.2rem', borderTop: '3px solid #ef4444' }}>
          <AlertTriangle size={28} style={{ color: '#ef4444' }} />
          <h3 style={{ fontSize: '2rem', fontWeight: 800, margin: '0.3rem 0 0', color: '#ef4444' }}>{metrics.wasted}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Wasted</p>
        </div>
      </div>

      {/* Tab Navigation */}
      <div style={{ display: 'flex', gap: '0', borderBottom: '1px solid rgba(255,255,255,0.1)', marginBottom: '1.5rem' }}>
        <button style={tabStyle('overview')} onClick={() => setActiveTab('overview')}>📊 Overview</button>
        <button style={tabStyle('users')} onClick={() => setActiveTab('users')}>👥 All Users ({metrics.users?.length || 0})</button>
        <button style={tabStyle('offers')} onClick={() => setActiveTab('offers')}>📦 All Offers ({metrics.offers?.length || 0})</button>
        <button style={tabStyle('bids')} onClick={() => setActiveTab('bids')}>🤝 All Bids ({metrics.bids?.length || 0})</button>
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && (
        <div className="glass-panel animate-fade">
          <h3 style={{ marginBottom: '1.5rem' }}>Metropolitan Active Agents</h3>
          <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: '12px', padding: '1.5rem', minHeight: '250px' }}>
            {metrics.locations?.length === 0 ? (
              <p style={{ textAlign: 'center', color: 'var(--text-muted)', marginTop: '4rem' }}>No active agents with locations registered.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                {metrics.locations.map((loc, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(255,255,255,0.05)', padding: '10px 15px', borderRadius: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                      <span style={{ display: 'inline-block', width: '12px', height: '12px', borderRadius: '50%',
                        background: loc.role === 'restaurant' ? '#f59e0b' : loc.role === 'ngo' ? '#10b981' : '#8b5cf6'
                      }}></span>
                      <strong style={{ minWidth: '150px' }}>{loc.name}</strong>
                      {roleBadge(loc.role)}
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-muted)', fontSize: '0.85rem', fontFamily: 'monospace' }}>
                      <MapPin size={14}/> [{loc.lat?.toFixed(4)}, {loc.lon?.toFixed(4)}]
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <p style={{ marginTop: '1rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            🟡 Donors &nbsp; 🟢 Receivers &nbsp; 🟣 Admins
          </p>
        </div>
      )}

      {activeTab === 'users' && (
        <div className="glass-panel animate-fade">
          <h3 style={{ marginBottom: '1rem' }}>Registered Users</h3>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                  <th style={thStyle}>ID</th>
                  <th style={thStyle}>Username</th>
                  <th style={thStyle}>Name</th>
                  <th style={thStyle}>Role</th>
                  <th style={thStyle}>Trust</th>
                  <th style={thStyle}>Location</th>
                </tr>
              </thead>
              <tbody>
                {metrics.users?.map(u => (
                  <tr key={u.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <td style={tdStyle}>{u.id}</td>
                    <td style={tdStyle}>{u.username}</td>
                    <td style={tdStyle}><strong>{u.name}</strong></td>
                    <td style={tdStyle}>{roleBadge(u.role)}</td>
                    <td style={tdStyle}>{u.trust?.toFixed(2) || '—'}</td>
                    <td style={{ ...tdStyle, fontFamily: 'monospace', fontSize: '0.8rem' }}>
                      {u.lat && u.lon ? `${u.lat.toFixed(4)}, ${u.lon.toFixed(4)}` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeTab === 'offers' && (
        <div className="glass-panel animate-fade">
          <h3 style={{ marginBottom: '1rem' }}>All Food Offers</h3>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                  <th style={thStyle}>ID</th>
                  <th style={thStyle}>Restaurant</th>
                  <th style={thStyle}>Food</th>
                  <th style={thStyle}>Qty</th>
                  <th style={thStyle}>Expiry</th>
                  <th style={thStyle}>Status</th>
                  <th style={thStyle}>Created</th>
                </tr>
              </thead>
              <tbody>
                {metrics.offers?.map(o => (
                  <tr key={o.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <td style={tdStyle}>{o.id}</td>
                    <td style={tdStyle}><strong>{o.restaurant}</strong></td>
                    <td style={tdStyle}>{o.food_type}</td>
                    <td style={tdStyle}>{o.quantity}</td>
                    <td style={tdStyle}>{o.expiry_hours}h</td>
                    <td style={tdStyle}>{statusBadge(o.status)}</td>
                    <td style={{ ...tdStyle, fontSize: '0.8rem', color: 'var(--text-muted)' }}>{o.created_at || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {metrics.offers?.length === 0 && <p style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '2rem' }}>No offers created yet.</p>}
          </div>
        </div>
      )}

      {activeTab === 'bids' && (
        <div className="glass-panel animate-fade">
          <h3 style={{ marginBottom: '1rem' }}>All Automated Bids</h3>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                  <th style={thStyle}>Bid ID</th>
                  <th style={thStyle}>NGO</th>
                  <th style={thStyle}>Food</th>
                  <th style={thStyle}>Qty</th>
                  <th style={thStyle}>Confidence</th>
                  <th style={thStyle}>Status</th>
                </tr>
              </thead>
              <tbody>
                {metrics.bids?.map(b => (
                  <tr key={b.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <td style={tdStyle}>{b.id}</td>
                    <td style={tdStyle}><strong>{b.ngo_name}</strong></td>
                    <td style={tdStyle}>{b.food_type}</td>
                    <td style={tdStyle}>{b.quantity}</td>
                    <td style={tdStyle}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ width: '60px', height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                          <div style={{ width: `${(b.confidence || 0) * 100}%`, height: '100%', background: (b.confidence || 0) > 0.7 ? '#10b981' : '#f59e0b' }}></div>
                        </div>
                        <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{((b.confidence || 0) * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td style={tdStyle}>{statusBadge(b.status)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {metrics.bids?.length === 0 && <p style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '2rem' }}>No bids placed yet by the orchestrator.</p>}
          </div>
        </div>
      )}
    </div>
  );
}

const thStyle = { textAlign: 'left', padding: '10px 12px', color: '#94a3b8', fontWeight: 600, fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.05em' };
const tdStyle = { padding: '10px 12px', verticalAlign: 'middle' };
