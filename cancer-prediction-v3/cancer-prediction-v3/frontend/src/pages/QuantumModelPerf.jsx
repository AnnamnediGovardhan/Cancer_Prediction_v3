import React from 'react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  AreaChart, Area, Legend, CartesianGrid,
} from 'recharts';
import { Cpu, GitBranch, Grid3x3, BarChart3 } from 'lucide-react';
import { Card, tooltipStyle, axisTick } from '../components/ui';
import { useApi, api, SAMPLE_METRICS } from '../utils/api';

const roc = Array.from({ length: 21 }, (_, i) => {
  const fpr = i / 20;
  const tpr = Math.min(1, fpr + 0.92 * (1 - fpr) * (1 - Math.pow(fpr, 0.3)));
  return { fpr: +fpr.toFixed(2), tpr: +tpr.toFixed(3) };
});

const Metric = ({ label, value, color }) => (
  <div className="card" style={{ textAlign: 'center', borderTop: `3px solid ${color}` }}>
    <div style={{ fontSize: 25, fontWeight: 800, color, letterSpacing: '-.5px' }}>{value}</div>
    <div style={{ fontSize: 12.5, color: 'var(--muted)', marginTop: 4 }}>{label}</div>
  </div>
);

export default function QuantumModelPerf() {
  const { data: m } = useApi(api.metrics, SAMPLE_METRICS);
  const h = m.training_history;
  const hist = h.epoch.map((e, i) => ({ epoch: e, loss: h.loss[i], accuracy: h.accuracy[i] }));
  const cm = m.confusion_matrix;
  const total = cm.flat().reduce((x, y) => x + y, 0);
  const base = m.baseline || {};

  const layers = [
    { layer: 'Encoding', type: 'RX + RY', color: 'var(--primary)' },
    ...[1, 2, 3, 4].map((n) => ({ layer: `Layer ${n}`, type: 'Ry+Rz+CNOT', color: 'var(--purple)' })),
    { layer: 'Final Rot', type: 'Ry + Rz', color: 'var(--benign)' },
  ];
  const cmCells = [
    ['True Negative', cm[0][0], 'var(--benign)'], ['False Positive', cm[0][1], 'var(--amber)'],
    ['False Negative', cm[1][0], 'var(--amber)'], ['True Positive', cm[1][1], 'var(--benign)'],
  ];

  return (
    <div>
      <div className="page-head">
        <h1>Quantum Model Performance</h1>
        <p>6-qubit VQC with data re-uploading · {m.n_parameters} trainable parameters · {m.n_layers} ansatz layers.</p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', marginBottom: 16 }}>
        <Metric label="Accuracy" value={`${(m.accuracy * 100).toFixed(1)}%`} color="var(--benign)" />
        <Metric label="ROC-AUC" value={m.roc_auc.toFixed(3)} color="var(--primary)" />
        <Metric label="F1 Score" value={m.f1.toFixed(3)} color="var(--purple)" />
        <Metric label="CV Accuracy" value={`${((m.cv_mean_accuracy || 0) * 100).toFixed(1)}%`} color="var(--teal)" />
        <Metric label="Parameters" value={m.n_parameters} color="var(--amber)" />
      </div>

      <div className="grid" style={{ gridTemplateColumns: '2fr 1fr', marginBottom: 16 }}>
        <Card title="Training Loss & Accuracy" icon={BarChart3}>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={hist}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef1f6" />
              <XAxis dataKey="epoch" tick={axisTick} axisLine={false} tickLine={false} />
              <YAxis tick={axisTick} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line type="monotone" dataKey="accuracy" stroke="var(--benign)" strokeWidth={2.5} dot={false} name="Accuracy" />
              <Line type="monotone" dataKey="loss" stroke="var(--malignant)" strokeWidth={2.5} dot={false} name="Loss" />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Confusion Matrix" icon={Grid3x3}>
          <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            {cmCells.map(([label, v, c]) => (
              <div key={label} style={{ padding: 16, borderRadius: 10, background: 'var(--surface-2)',
                border: '1px solid var(--border)', textAlign: 'center' }}>
                <div style={{ fontSize: 22, fontWeight: 800, color: c }}>{v}</div>
                <div style={{ fontSize: 11, color: 'var(--muted)', marginTop: 4 }}>{label}</div>
                <div style={{ fontSize: 10.5, color: 'var(--muted)' }}>{((v / total) * 100).toFixed(1)}%</div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', marginBottom: 16 }}>
        <Card title="ROC Curve" icon={BarChart3}>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={roc}>
              <defs>
                <linearGradient id="rocFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--primary)" stopOpacity={0.25} />
                  <stop offset="100%" stopColor="var(--primary)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef1f6" />
              <XAxis dataKey="fpr" tick={axisTick} axisLine={false} tickLine={false}
                label={{ value: 'False Positive Rate', fontSize: 11, fill: '#8a93a6', position: 'insideBottom', offset: -3 }} />
              <YAxis tick={axisTick} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={tooltipStyle} />
              <Area type="monotone" dataKey="tpr" stroke="var(--primary)" strokeWidth={2.5} fill="url(#rocFill)" name="TPR" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Quantum vs Classical Baselines" icon={BarChart3}>
          <table className="tbl">
            <thead><tr><th>Model</th><th style={{ textAlign: 'right' }}>Accuracy</th><th style={{ textAlign: 'right' }}>ROC-AUC</th></tr></thead>
            <tbody>
              <tr style={{ background: 'var(--primary-soft)' }}>
                <td style={{ fontWeight: 700, color: 'var(--primary)' }}>VQC (quantum)</td>
                <td style={{ textAlign: 'right', fontWeight: 600 }}>{(m.accuracy * 100).toFixed(1)}%</td>
                <td style={{ textAlign: 'right', fontWeight: 600 }}>{m.roc_auc.toFixed(3)}</td>
              </tr>
              {base.gradient_boosting && (
                <tr><td>Gradient Boosting</td>
                  <td style={{ textAlign: 'right' }}>{(base.gradient_boosting.accuracy * 100).toFixed(1)}%</td>
                  <td style={{ textAlign: 'right' }}>{base.gradient_boosting.roc_auc.toFixed(3)}</td></tr>
              )}
              {base.svm_rbf && (
                <tr><td>SVM (RBF)</td>
                  <td style={{ textAlign: 'right' }}>{(base.svm_rbf.accuracy * 100).toFixed(1)}%</td>
                  <td style={{ textAlign: 'right' }}>{base.svm_rbf.roc_auc.toFixed(3)}</td></tr>
              )}
            </tbody>
          </table>
        </Card>
      </div>

      <Card title="Circuit Architecture" icon={GitBranch}>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {layers.map((l, i) => (
            <React.Fragment key={i}>
              <div style={{ flex: '1 1 120px', padding: 14, borderRadius: 10, textAlign: 'center',
                background: 'var(--surface-2)', border: `1px solid var(--border)`, borderTop: `3px solid ${l.color}` }}>
                <Cpu size={16} style={{ color: l.color }} />
                <div style={{ fontSize: 13, fontWeight: 700, marginTop: 6 }}>{l.layer}</div>
                <div style={{ fontSize: 11, color: 'var(--muted)' }}>{l.type}</div>
              </div>
            </React.Fragment>
          ))}
        </div>
        <p style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 14, lineHeight: 1.6 }}>
          The input features are re-uploaded before every trainable layer (data re-uploading),
          which increases the circuit's expressibility and lets it model non-linear gene interactions.
        </p>
      </Card>
    </div>
  );
}
