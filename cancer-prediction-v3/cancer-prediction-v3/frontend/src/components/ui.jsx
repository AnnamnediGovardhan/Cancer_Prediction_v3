import React from 'react';
import { Loader2 } from 'lucide-react';

// Shared chart palette + tooltip — clean, flat, no glow.
export const PALETTE = ['#2563eb', '#7c3aed', '#0891b2', '#d97706', '#16a34a', '#dc2626', '#db2777'];
export const tooltipStyle = {
  background: '#ffffff', border: '1px solid #e6e9f0', borderRadius: 10,
  fontSize: 12.5, color: '#1f2937', boxShadow: '0 4px 12px rgba(16,24,40,.08)', padding: '8px 12px',
};
export const axisTick = { fill: '#8a93a6', fontSize: 11.5 };

export const Card = ({ title, icon: Icon, sub, children, style }) => (
  <div className="card" style={style}>
    {title && (
      <div className="card-title">
        {Icon && <Icon size={16} style={{ color: 'var(--primary)' }} />}
        {title}
        {sub && <span className="sub">{sub}</span>}
      </div>
    )}
    {children}
  </div>
);

export const StatCard = ({ icon: Icon, label, value, sub, color = 'var(--primary)', soft }) => (
  <div className="card stat" style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <span className="label">{label}</span>
      <span className="icon-chip" style={{ background: soft || 'var(--primary-soft)' }}>
        <Icon size={18} style={{ color }} />
      </span>
    </div>
    <div className="value" style={{ color }}>{value}</div>
    {sub && <div className="sub">{sub}</div>}
  </div>
);

export const Chip = ({ children, color = 'var(--primary)', soft = 'var(--primary-soft)' }) => (
  <span className="chip" style={{ color, background: soft, borderColor: `${color}22` }}>{children}</span>
);

export const Spinner = ({ size = 16 }) => <Loader2 size={size} className="spin" />;

export const Empty = ({ icon: Icon, children }) => (
  <div className="empty">
    <div className="empty-circle"><Icon size={26} style={{ color: 'var(--primary)' }} /></div>
    <div>{children}</div>
  </div>
);
