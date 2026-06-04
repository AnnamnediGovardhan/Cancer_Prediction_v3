import React, { useState } from 'react';
import { Activity, AlertTriangle, CheckCircle2, Stethoscope } from 'lucide-react';
import { RadialBarChart, RadialBar, ResponsiveContainer, PolarAngleAxis } from 'recharts';
import { Card, Spinner, Empty, Chip } from '../components/ui';
import { api } from '../utils/api';

const Field = ({ label, value, onChange, options, ...rest }) => (
  <div className="field">
    <label>{label}</label>
    {options ? (
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    ) : (
      <input type="number" value={value} onChange={(e) => onChange(e.target.value)} {...rest} />
    )}
  </div>
);

const riskTheme = (risk) => ({
  High: ['var(--malignant)', 'var(--malignant-soft)'],
  Medium: ['var(--amber)', 'var(--amber-soft)'],
  Low: ['var(--benign)', 'var(--benign-soft)'],
}[risk] || ['var(--primary)', 'var(--primary-soft)']);

export default function LivePrediction() {
  const [form, setForm] = useState({
    age: 52, bmi: 26.5, blood_pressure: 120, glucose_level: 98,
    gender: 'Female', smoking_history: 'Never', family_history: 'No', tumor_stage: 'Stage I',
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [note, setNote] = useState(null);

  const set = (k) => (v) => setForm((f) => ({ ...f, [k]: v }));

  const run = async () => {
    setLoading(true); setResult(null); setNote(null);
    const payload = {
      ...form, age: +form.age, bmi: +form.bmi,
      blood_pressure: +form.blood_pressure, glucose_level: +form.glucose_level,
    };
    try {
      setResult(await api.predict(payload));
    } catch {
      // Backend offline / model untrained → clearly-labelled demo result
      const p = Math.random() * 0.6 + 0.2;
      setNote('Backend unavailable — showing a simulated result. Train the model and start the API for live predictions.');
      setResult({
        prediction_label: p > 0.5 ? 1 : 0, prediction: p > 0.5 ? 'Malignant' : 'Benign',
        cancer_probability: p, confidence: 0.85 + Math.random() * 0.1,
        predicted_cancer_type: form.gender === 'Female' ? 'Breast Cancer' : 'Lung Adenocarcinoma',
        risk_level: p > 0.75 ? 'High' : p > 0.45 ? 'Medium' : 'Low',
      });
    }
    setLoading(false);
  };

  const [rc, rsoft] = result ? riskTheme(result.risk_level) : ['var(--primary)', 'var(--primary-soft)'];
  const gauge = result ? [{ value: result.cancer_probability * 100, fill: rc }] : [];

  return (
    <div>
      <div className="page-head">
        <h1>Live Prediction</h1>
        <p>Enter patient data and run it through the 6-qubit variational quantum circuit.</p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', alignItems: 'start' }}>
        <Card title="Patient Clinical Data" icon={Stethoscope}>
          <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', marginBottom: 18 }}>
            <Field label="Age (years)" value={form.age} onChange={set('age')} min={18} max={100} step="1" />
            <Field label="BMI" value={form.bmi} onChange={set('bmi')} min={10} max={60} step="0.1" />
            <Field label="Blood Pressure (mmHg)" value={form.blood_pressure} onChange={set('blood_pressure')} min={50} max={200} step="1" />
            <Field label="Glucose (mg/dL)" value={form.glucose_level} onChange={set('glucose_level')} min={50} max={300} step="0.1" />
            <Field label="Gender" value={form.gender} onChange={set('gender')} options={['Female', 'Male']} />
            <Field label="Smoking History" value={form.smoking_history} onChange={set('smoking_history')} options={['Never', 'Former', 'Current']} />
            <Field label="Family History" value={form.family_history} onChange={set('family_history')} options={['No', 'Yes']} />
            <Field label="Tumor Stage" value={form.tumor_stage} onChange={set('tumor_stage')} options={['Stage I', 'Stage II', 'Stage III', 'Stage IV']} />
          </div>
          <button className="btn" onClick={run} disabled={loading}>
            {loading ? <><Spinner /> Processing circuit…</> : <><Activity size={16} /> Run Prediction</>}
          </button>
          <p style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 12, lineHeight: 1.6 }}>
            Pipeline: clinical data → preprocessing → PCA (6D) → angle encoding (RX/RY) →
            EfficientSU2 ansatz (4 layers) → Pauli-Z measurement → sigmoid.
          </p>
        </Card>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {!result && (
            <Card><Empty icon={Activity}>Enter patient data and click <b>Run Prediction</b>.</Empty></Card>
          )}
          {result && (
            <>
              <Card style={{ textAlign: 'center', borderColor: `${rc}33` }}>
                <ResponsiveContainer width="100%" height={170}>
                  <RadialBarChart cx="50%" cy="78%" innerRadius="62%" outerRadius="100%"
                    startAngle={180} endAngle={0} data={gauge}>
                    <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
                    <RadialBar background={{ fill: '#eef1f6' }} dataKey="value" cornerRadius={9} />
                  </RadialBarChart>
                </ResponsiveContainer>
                <div style={{ marginTop: -54 }}>
                  <div style={{ fontSize: 38, fontWeight: 800, color: rc, letterSpacing: '-1px' }}>
                    {(result.cancer_probability * 100).toFixed(1)}%
                  </div>
                  <div style={{ fontSize: 12.5, color: 'var(--muted)' }}>Malignancy probability</div>
                </div>
              </Card>

              <Card style={{ borderColor: `${rc}33` }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14 }}>
                  {result.prediction_label === 1
                    ? <AlertTriangle size={26} style={{ color: rc }} />
                    : <CheckCircle2 size={26} style={{ color: rc }} />}
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 18, fontWeight: 700, color: rc }}>{result.prediction}</div>
                  </div>
                  <Chip color={rc} soft={rsoft}>{result.risk_level} risk</Chip>
                </div>
                <table className="tbl">
                  <tbody>
                    {[['Predicted cancer type', result.predicted_cancer_type],
                      ['Confidence', `${(result.confidence * 100).toFixed(1)}%`],
                      ['VQC output', result.prediction_label === 1 ? '⟨Z⟩ < 0 → Malignant' : '⟨Z⟩ > 0 → Benign']]
                      .map(([k, v]) => (
                        <tr key={k}><td style={{ color: 'var(--muted)' }}>{k}</td>
                          <td style={{ textAlign: 'right', fontWeight: 600 }}>{v}</td></tr>
                      ))}
                  </tbody>
                </table>
              </Card>
              {note && (
                <div style={{ fontSize: 12, color: 'var(--amber)', background: 'var(--amber-soft)',
                  padding: '10px 12px', borderRadius: 9, lineHeight: 1.5 }}>{note}</div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
