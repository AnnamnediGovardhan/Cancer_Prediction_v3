import React from 'react';
import { Database, Activity, TrendingUp, Cpu, Users, Target } from 'lucide-react';
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip,
  ResponsiveContainer, LineChart, Line, Legend,
} from 'recharts';
import { Card, StatCard, PALETTE, tooltipStyle, axisTick } from '../components/ui';
import {
  useApi, api, SAMPLE_ANALYTICS, SAMPLE_METRICS, SAMPLE_DATASET,
} from '../utils/api';

export default function Overview() {
  const { data: a } = useApi(api.analytics, SAMPLE_ANALYTICS);
  const { data: m } = useApi(api.metrics, SAMPLE_METRICS);
  const { data: d } = useApi(api.datasetSummary, SAMPLE_DATASET);

  const pie = Object.entries(a.cancer_name_distribution).map(([name, value]) => ({ name, value }));
  const age = Object.entries(a.age_group_distribution).map(([name, value]) => ({ name, value }));
  const h = m.training_history;
  const hist = h.epoch.map((e, i) => ({ epoch: e, loss: h.loss[i], accuracy: h.accuracy[i] }));

  return (
    <div>
      <div className="page-head">
        <h1>System Overview</h1>
        <p>Variational Quantum Classifier for cancer malignancy prediction on TCGA gene-expression data.</p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', marginBottom: 16 }}>
        <StatCard icon={Database} label="Total Records" value={d.total_records.toLocaleString()} sub="TCGA samples" />
        <StatCard icon={Activity} label="VQC Accuracy" value={`${(m.accuracy * 100).toFixed(1)}%`} sub="6-qubit model" color="var(--benign)" soft="var(--benign-soft)" />
        <StatCard icon={TrendingUp} label="ROC-AUC" value={m.roc_auc.toFixed(3)} sub="Area under curve" color="var(--purple)" soft="var(--purple-soft)" />
        <StatCard icon={Cpu} label="Parameters" value={m.n_parameters} sub={`${m.n_qubits} qubits · ${m.n_layers} layers`} color="var(--amber)" soft="var(--amber-soft)" />
        <StatCard icon={Users} label="Most Affected" value={a.most_affected_gender} sub={`Age ${a.most_affected_age_group}`} />
        <StatCard icon={Target} label="F1 Score" value={m.f1.toFixed(3)} sub="Harmonic mean" color="var(--benign)" soft="var(--benign-soft)" />
      </div>

      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', marginBottom: 16 }}>
        <Card title="Cancer Type Distribution" icon={Database}>
          <ResponsiveContainer width="100%" height={230}>
            <PieChart>
              <Pie data={pie} cx="50%" cy="50%" innerRadius={56} outerRadius={92} dataKey="value" paddingAngle={2}>
                {pie.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}
              </Pie>
              <Tooltip contentStyle={tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, justifyContent: 'center' }}>
            {pie.map((p, i) => (
              <span key={i} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--text-soft)' }}>
                <span style={{ width: 9, height: 9, borderRadius: '50%', background: PALETTE[i % PALETTE.length] }} />
                {p.name.replace(' Adenocarcinoma', '').replace(' Melanoma', '')}
              </span>
            ))}
          </div>
        </Card>

        <Card title="Age Group Distribution" icon={Users}>
          <ResponsiveContainer width="100%" height={270}>
            <BarChart data={age} barSize={26}>
              <XAxis dataKey="name" tick={axisTick} axisLine={false} tickLine={false} />
              <YAxis tick={axisTick} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={tooltipStyle} cursor={{ fill: '#f1f4fa' }} />
              <Bar dataKey="value" fill="var(--primary)" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <div className="grid" style={{ gridTemplateColumns: '2fr 1fr' }}>
        <Card title="VQC Training History" icon={TrendingUp}>
          <ResponsiveContainer width="100%" height={230}>
            <LineChart data={hist}>
              <XAxis dataKey="epoch" tick={axisTick} axisLine={false} tickLine={false} />
              <YAxis tick={axisTick} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line type="monotone" dataKey="accuracy" stroke="var(--benign)" strokeWidth={2.5} dot={false} name="Accuracy" />
              <Line type="monotone" dataKey="loss" stroke="var(--malignant)" strokeWidth={2.5} dot={false} name="Loss" />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Class Balance" icon={Target}>
          <ResponsiveContainer width="100%" height={190}>
            <PieChart>
              <Pie data={[{ name: 'Benign', value: d.benign_count }, { name: 'Malignant', value: d.malignant_count }]}
                cx="50%" cy="50%" innerRadius={52} outerRadius={84} dataKey="value" paddingAngle={2}>
                <Cell fill="var(--benign)" /><Cell fill="var(--malignant)" />
              </Pie>
              <Tooltip contentStyle={tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 22 }}>
            {[['Benign', d.benign_count, 'var(--benign)'], ['Malignant', d.malignant_count, 'var(--malignant)']].map(([n, v, c]) => (
              <div key={n} style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 12, color: 'var(--muted)' }}>{n}</div>
                <div style={{ fontSize: 17, fontWeight: 700, color: c }}>{v.toLocaleString()}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
