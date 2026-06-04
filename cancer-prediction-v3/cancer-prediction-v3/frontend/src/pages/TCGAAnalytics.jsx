import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts';
import { Users, Layers, Cigarette, Heart } from 'lucide-react';
import { Card, PALETTE, tooltipStyle, axisTick } from '../components/ui';
import { useApi, api, SAMPLE_ANALYTICS } from '../utils/api';

export default function TCGAAnalytics() {
  const { data: a } = useApi(api.analytics, SAMPLE_ANALYTICS);

  const ageData = Object.entries(a.age_group_distribution).map(([name, total]) => ({
    name, malignant: a.malignant_by_age_group[name] || 0,
    benign: total - (a.malignant_by_age_group[name] || 0),
  }));
  const stageData = Object.entries(a.tumor_stage_distribution).map(([name, total]) => ({
    name: name.replace('Stage ', 'S'),
    malignant: a.malignant_by_stage?.[name] || 0,
    benign: total - (a.malignant_by_stage?.[name] || 0),
  }));
  const genderData = ['Female', 'Male'].map((g) => ({
    name: g, malignant: a.malignant_by_gender[g] || 0,
    benign: (a.gender_distribution[g] || 0) - (a.malignant_by_gender[g] || 0),
  }));
  const smoke = Object.entries(a.smoking_history_distribution || {}).map(([name, value]) => ({ name, value }));
  const survival = Object.entries(a.survival_distribution || {}).map(([name, value]) => ({ name, value }));

  const Stacked = ({ data }) => (
    <ResponsiveContainer width="100%" height={250}>
      <BarChart data={data} barSize={30}>
        <XAxis dataKey="name" tick={axisTick} axisLine={false} tickLine={false} />
        <YAxis tick={axisTick} axisLine={false} tickLine={false} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: '#f1f4fa' }} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Bar dataKey="benign" stackId="s" fill="var(--benign)" radius={[0, 0, 0, 0]} name="Benign" />
        <Bar dataKey="malignant" stackId="s" fill="var(--malignant)" radius={[5, 5, 0, 0]} name="Malignant" />
      </BarChart>
    </ResponsiveContainer>
  );

  const Donut = ({ data, colors }) => (
    <>
      <ResponsiveContainer width="100%" height={210}>
        <PieChart>
          <Pie data={data} cx="50%" cy="50%" innerRadius={54} outerRadius={86} dataKey="value" paddingAngle={2}>
            {data.map((_, i) => <Cell key={i} fill={colors[i % colors.length]} />)}
          </Pie>
          <Tooltip contentStyle={tooltipStyle} />
        </PieChart>
      </ResponsiveContainer>
      <div style={{ display: 'flex', justifyContent: 'center', gap: 16, flexWrap: 'wrap' }}>
        {data.map((d, i) => (
          <span key={i} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--text-soft)' }}>
            <span style={{ width: 9, height: 9, borderRadius: '50%', background: colors[i % colors.length] }} />
            {d.name} · {d.value.toLocaleString()}
          </span>
        ))}
      </div>
    </>
  );

  return (
    <div>
      <div className="page-head">
        <h1>TCGA Analytics</h1>
        <p>Cohort breakdowns of the {(a.label_distribution.Benign + a.label_distribution.Malignant).toLocaleString()}-patient dataset, split by malignancy.</p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', marginBottom: 16 }}>
        <Card title="Malignancy by Age Group" icon={Users}><Stacked data={ageData} /></Card>
        <Card title="Malignancy by Tumor Stage" icon={Layers}><Stacked data={stageData} /></Card>
      </div>
      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr 1fr' }}>
        <Card title="Malignancy by Gender" icon={Heart}><Stacked data={genderData} /></Card>
        <Card title="Smoking History" icon={Cigarette}><Donut data={smoke} colors={PALETTE} /></Card>
        <Card title="Survival Status" icon={Heart}><Donut data={survival} colors={['var(--benign)', 'var(--malignant)']} /></Card>
      </div>
    </div>
  );
}
