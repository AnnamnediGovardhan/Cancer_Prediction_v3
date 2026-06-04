"""
TCGA Gene Expression Dataset Generator
Generates realistic synthetic TCGA-style data for cancer prediction
"""
import numpy as np
import pandas as pd
import random

np.random.seed(42)
random.seed(42)

N = 5200
cancer_types = ['TCGA-BRCA', 'TCGA-LUAD', 'TCGA-COAD', 'TCGA-SKCM']
cancer_names = {
    'TCGA-BRCA': 'Breast Cancer',
    'TCGA-LUAD': 'Lung Adenocarcinoma',
    'TCGA-COAD': 'Colon Adenocarcinoma',
    'TCGA-SKCM': 'Skin Melanoma'
}
tumor_stages = ['Stage I', 'Stage II', 'Stage III', 'Stage IV']

GENE_NAMES = [
    'TP53','BRCA1','BRCA2','EGFR','KRAS','PIK3CA','APC','PTEN','RB1','MYC',
    'VEGFA','CDH1','CDKN2A','ATM','SMAD4','VHL','MLH1','MSH2','BRAF','NRAS',
    'ERBB2','MET','ALK','RET','FGFR1','FGFR2','IDH1','IDH2','FLT3','KIT',
    'PDGFRA','ABL1','BCR','JAK2','STAT3','NF1','NF2','TSC1','TSC2','STK11',
    'KEAP1','NFE2L2','CTNNB1','AXIN1','FBXW7','NOTCH1','JAK1','DNMT3A','TET2','ASXL1'
]

FIRST_NAMES = ['James','Mary','John','Patricia','Robert','Jennifer','Michael','Linda',
               'William','Barbara','David','Susan','Richard','Jessica','Joseph','Sarah',
               'Thomas','Karen','Charles','Lisa','Christopher','Nancy','Daniel','Betty']
LAST_NAMES = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis',
              'Wilson','Anderson','Taylor','Thomas','Jackson','White','Harris','Martin']

def generate_patient_id(i, ctype):
    code = {'TCGA-BRCA':'BR','TCGA-LUAD':'LU','TCGA-COAD':'CO','TCGA-SKCM':'SK'}[ctype]
    return f"TCGA-{code}-{str(i).zfill(6)}"

def generate_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

records = []
half = N // 2

# Benign samples
for i in range(half):
    ctype = np.random.choice(cancer_types)
    age = int(np.clip(np.random.normal(52, 12), 25, 85))
    gender = np.random.choice(['Male', 'Female'], p=[0.38, 0.62])
    bmi = round(np.clip(np.random.normal(26.5, 4.5), 15.0, 45.0), 1)
    genes = {g: round(max(0, np.random.normal(5.5, 1.2)), 4) for g in GENE_NAMES}
    for og in ['MYC','EGFR','KRAS','BRAF','ERBB2','VEGFA']:
        genes[og] = round(max(0, np.random.normal(4.8, 1.0)), 4)
    record = {
        'PatientID': generate_patient_id(i, ctype),
        'PatientName': generate_name(),
        'Age': age, 'Gender': gender, 'CancerType': ctype,
        'CancerName': cancer_names[ctype],
        'TumorStage': np.random.choice(tumor_stages, p=[0.45, 0.35, 0.15, 0.05]),
        'SurvivalStatus': np.random.choice(['Alive', 'Deceased'], p=[0.85, 0.15]),
        'SmokingHistory': np.random.choice(['Never', 'Former', 'Current'], p=[0.55, 0.30, 0.15]),
        'FamilyHistory': np.random.choice(['Yes', 'No'], p=[0.25, 0.75]),
        'BMI': bmi, 'BloodPressure': int(np.random.normal(118, 14)),
        'GlucoseLevel': round(np.random.normal(95, 12), 1), 'Label': 0
    }
    record.update(genes)
    records.append(record)

# Malignant samples
for i in range(half, N):
    ctype = np.random.choice(cancer_types)
    age = int(np.clip(np.random.normal(57, 11), 28, 88))
    gender = np.random.choice(['Male', 'Female'], p=[0.42, 0.58])
    bmi = round(np.clip(np.random.normal(28.2, 5.0), 16.0, 48.0), 1)
    genes = {g: round(max(0, np.random.normal(6.2, 1.5)), 4) for g in GENE_NAMES}
    for og in ['MYC','EGFR','KRAS','BRAF','ERBB2','VEGFA']:
        genes[og] = round(max(0, np.random.normal(8.5, 1.3)), 4)
    for sg in ['TP53','BRCA1','BRCA2','PTEN','RB1','CDKN2A']:
        genes[sg] = round(max(0, np.random.normal(3.2, 1.1)), 4)
    record = {
        'PatientID': generate_patient_id(i, ctype),
        'PatientName': generate_name(),
        'Age': age, 'Gender': gender, 'CancerType': ctype,
        'CancerName': cancer_names[ctype],
        'TumorStage': np.random.choice(tumor_stages, p=[0.15, 0.30, 0.35, 0.20]),
        'SurvivalStatus': np.random.choice(['Alive', 'Deceased'], p=[0.62, 0.38]),
        'SmokingHistory': np.random.choice(['Never', 'Former', 'Current'], p=[0.30, 0.40, 0.30]),
        'FamilyHistory': np.random.choice(['Yes', 'No'], p=[0.45, 0.55]),
        'BMI': bmi, 'BloodPressure': int(np.random.normal(128, 16)),
        'GlucoseLevel': round(np.random.normal(108, 15), 1), 'Label': 1
    }
    record.update(genes)
    records.append(record)

df = pd.DataFrame(records)
df = df.sample(frac=1, random_state=42).reset_index(drop=True)
df.to_csv('/home/claude/cancer-prediction/data/tcga_gene_expression_dataset.csv', index=False)
print(f"Dataset: {len(df)} records, {len(df.columns)} columns")
print(f"Labels:\n{df['Label'].value_counts()}")
