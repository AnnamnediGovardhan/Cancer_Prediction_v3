import React from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { ArrowUp, ArrowDown, Activity, Scale, HeartPulse, Droplet } from 'lucide-react';
import { Card, tooltipStyle, axisTick } from '../components/ui';
import { useApi, api, SAMPLE_PATIENT_STATS } from '../utils/api';

const ICONS = { Age: Activity, BMI: Scale, BloodPressure: HeartPulse, GlucoseLevel: Droplet };
const NAMES = { Age: 'Age', BMI: 'BMI', BloodPressure: 'Blood Pressure', GlucoseLevel: 'Glucose Level' };

export default function PatientStats() {
  const { data } = useApi(api.patientStats, SAMPLE_PATIENT_STATS);
  const stats = data.clinical_statistics;
  const compareData = Object.entries(stats).map(([k, s]) => ({
    name: NAMES[k], Benign: s.benign_mean, Malignant: s.malignant_mean,
  }));

  return (
    <div>
      <div className="page-head">
        <h1>Patient Statistics</h1>
        <p>Clinical biomarker comparison between benign and malignant cases across {data.total_patients.toLocaleString()} patients.</p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', marginBottom: 16 }}>
        {Object.entries(stats).map(([k, s]) => {
          const diff = ((s.malignant_mean - s.benign_mean) / s.benign_mean * 100);
          const up = diff >= 0;
          const Icon = ICONS[k];
          return (
            <Card key={k} title={NAMES[k]} icon={Icon}>
              <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 12 }}>
                <div style={{ padding: 12, borderRadius: 9, background: 'var(--benign-soft)', textAlign: 'center' }}>
                  <div style={{ fontSize: 11.5, color: 'var(--benign)' }}>Benign avg</div>
                  <div style={{ fontSize: 19, fontWeight: 700, color: 'var(--benign)' }}>{s.benign_mean}</div>
                </div>
                <div style={{ padding: 12, borderRadius: 9, background: 'var(--malignant-soft)', textAlign: 'center' }}>
                  <div style={{ fontSize: 11.5, color: 'var(--malignant)' }}>Malignant avg</div>
                  <div style={{ fontSize: 19, fontWeight: 700, color: 'var(--malignant)' }}>{s.malignant_mean}</div>
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
                fontSize: 12.5, fontWeight: 600, color: up ? 'var(--amber)' : 'var(--benign)' }}>
                {up ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
                {Math.abs(diff).toFixed(1)}% in malignant cases
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--muted)', textAlign: 'center', marginTop: 8 }}>
                range {s.min}–{s.max} · σ {s.std}
              </div>
            </Card>
          );
        })}
      </div>

      <Card title="Benign vs Malignant — Mean Comparison" icon={Activity}>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={compareData} barSize={34}>
            <XAxis dataKey="name" tick={axisTick} axisLine={false} tickLine={false} />
            <YAxis tick={axisTick} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: '#f1f4fa' }} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="Benign" fill="var(--benign)" radius={[5, 5, 0, 0]} />
            <Bar dataKey="Malignant" fill="var(--malignant)" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>
    </div>
  );
}
