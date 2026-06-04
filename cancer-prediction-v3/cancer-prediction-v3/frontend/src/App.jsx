import React, { useState } from 'react';
import './index.css';
import { Activity, BarChart3, Cpu, Users, LayoutDashboard, HeartPulse } from 'lucide-react';
import { useApi, api, SAMPLE_METRICS } from './utils/api';
import Overview from './pages/Overview';
import LivePrediction from './pages/LivePrediction';
import TCGAAnalytics from './pages/TCGAAnalytics';
import PatientStats from './pages/PatientStats';
import QuantumModelPerf from './pages/QuantumModelPerf';

const NAV = [
  { id: 'overview',  label: 'Overview',          icon: LayoutDashboard, C: Overview },
  { id: 'predict',   label: 'Live Prediction',   icon: Activity,        C: LivePrediction },
  { id: 'analytics', label: 'TCGA Analytics',    icon: BarChart3,       C: TCGAAnalytics },
  { id: 'patients',  label: 'Patient Statistics', icon: Users,          C: PatientStats },
  { id: 'quantum',   label: 'Quantum Performance', icon: Cpu,           C: QuantumModelPerf },
];

export default function App() {
  const [active, setActive] = useState('overview');
  const { data: m, live } = useApi(api.metrics, SAMPLE_METRICS);
  const nav = NAV.find((n) => n.id === active);
  const Page = nav.C;

  const chips = [
    { label: 'Accuracy', value: `${(m.accuracy * 100).toFixed(1)}%`, color: 'var(--benign)' },
    { label: 'ROC-AUC', value: m.roc_auc.toFixed(3), color: 'var(--primary)' },
    { label: 'Qubits', value: m.n_qubits, color: 'var(--purple)' },
  ];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><HeartPulse size={21} /></div>
          <div>
            <div className="brand-title">OncoVQC</div>
            <div className="brand-sub">Quantum Cancer Prediction</div>
          </div>
        </div>

        <nav style={{ flex: 1 }}>
          {NAV.map((n) => {
            const Icon = n.icon;
            return (
              <button key={n.id} onClick={() => setActive(n.id)}
                className={`nav-item ${active === n.id ? 'active' : ''}`}>
                <Icon size={17} /> {n.label}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-foot">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
            <span className="status-dot" style={{ background: live ? 'var(--benign)' : 'var(--amber)' }} />
            <span style={{ fontSize: 12.5, fontWeight: 600,
              color: live ? 'var(--benign)' : 'var(--amber)' }}>
              {live ? 'Backend Online' : 'Demo Mode'}
            </span>
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--muted)' }}>
            6-Qubit VQC · Statevector Sim<br />
            {m.trained === false ? 'Model not trained yet' : 'TCGA Gene Expression'}
          </div>
        </div>
      </aside>

      <div className="main">
        <header className="topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 9 }}>
            <nav.icon size={18} style={{ color: 'var(--primary)' }} />
            <h2>{nav.label}</h2>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            {chips.map((c) => (
              <div key={c.label} style={{
                padding: '5px 11px', borderRadius: 8, background: 'var(--surface-2)',
                border: '1px solid var(--border)', fontSize: 12,
              }}>
                <span style={{ color: 'var(--muted)', marginRight: 5 }}>{c.label}</span>
                <span style={{ color: c.color, fontWeight: 700 }}>{c.value}</span>
              </div>
            ))}
          </div>
        </header>
        <main className="content"><Page /></main>
      </div>
    </div>
  );
}
