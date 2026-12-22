"""SIPEKA: pipeline analisis tanpa menampilkan detail alamat atau identitas."""
import re, io
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import davies_bouldin_score
from threadpoolctl import threadpool_limits

REGIONS=['Kabupaten Agam','Kabupaten Dharmasraya','Kabupaten Kepulauan Mentawai','Kabupaten Lima Puluh Kota','Kabupaten Padang Pariaman','Kabupaten Pasaman','Kabupaten Pasaman Barat','Kabupaten Pesisir Selatan','Kabupaten Sijunjung','Kabupaten Solok','Kabupaten Solok Selatan','Kabupaten Tanah Datar','Kota Bukittinggi','Kota Padang','Kota Padang Panjang','Kota Pariaman','Kota Payakumbuh','Kota Sawahlunto','Kota Solok']
FEATURES=['X1','X2','X3','X4']
def clean_text(v):
    return re.sub(r'\s+',' ',str(v)).strip().upper() if pd.notna(v) else ''
def region(v):
    # Prefer explicit suffix of Kecamatan or simple standardized region name.
    t=clean_text(v).split(',')[-1].strip()
    t=re.sub(r'^KAB\.?\s+', 'KABUPATEN ',t)
    k=re.sub(r'[^A-Z]','',t)
    return {re.sub(r'[^A-Z]','',r.upper()):r for r in REGIONS}.get(k)
def timestamp(v):
    if pd.isna(v): return pd.NaT
    if isinstance(v,(pd.Timestamp,)): return v
    t=clean_text(v)
    # Do not silently infer an absent clock or an ambiguous date.
    for fmt in ('%d/%m/%Y %H.%M.%S','%d/%m/%Y %H:%M:%S','%d/%m/%Y %H:%M','%Y-%m-%d %H:%M:%S','%Y-%m-%d %H:%M'):
        try: return pd.to_datetime(t,format=fmt,errors='raise')
        except (ValueError,TypeError): pass
    return pd.NaT
def read_excel(source):
    try: return pd.read_excel(source,sheet_name=0,engine='openpyxl')
    except Exception: raise ValueError('Berkas Excel tidak dapat dibaca atau rusak.') from None
def prepare(df, mode='proxy'):
    if mode not in ('proxy','rows','id'): raise ValueError('Mode satuan tidak dikenal.')
    if df.empty: raise ValueError('Berkas tidak berisi catatan.')
    # supported: original schema or simplified with explicit wilayah and location.
    rc='Kecamatan' if 'Kecamatan' in df.columns else 'Wilayah'
    required=[rc,'Lokasi','Waktu Kejadian']+(['ID Kejadian'] if mode=='id' else [])
    if any(c not in df for c in required): raise ValueError('Kolom wajib belum lengkap: '+', '.join(c for c in required if c not in df))
    work=pd.DataFrame({'Wilayah':df[rc].map(region),'lokasi':df['Lokasi'].map(clean_text),'timestamp':df['Waktu Kejadian'].map(timestamp)})
    # reset original indices for reconciliation
    work=work.reset_index(drop=True)
    if mode=='id':work['id']=df['ID Kejadian'].map(clean_text).reset_index(drop=True)
    issues={'Baris sumber':len(work),'Wilayah tak dikenali':int(work.Wilayah.isna().sum()),'Lokasi kosong':int(work.lokasi.eq('').sum()),'Waktu tak valid':int(work.timestamp.isna().sum())}
    period=work.timestamp.ge(pd.Timestamp('2025-07-01')) & work.timestamp.lt(pd.Timestamp('2026-01-01'))
    issues['Di luar periode']=int((work.timestamp.notna() & ~period).sum())
    mask=work.Wilayah.notna() & work.lokasi.ne('') & period
    valid=work.loc[mask].copy()
    issues['Baris ditolak']=int((~mask).sum())
    issues['Baris valid']=len(valid)
    if valid.empty: raise ValueError('Tidak ada catatan yang memenuhi periode, wilayah, dan waktu penelitian.')
    keys=['Wilayah','lokasi','timestamp']
    issues['Baris berulang menurut kunci lokasi+waktu']=int(valid.duplicated(keys).sum())
    if mode=='id':
        if valid.id.eq('').any(): raise ValueError('ID Kejadian kosong; konfirmasi ke penyedia data.')
        conflict=valid.groupby('id')[['Wilayah','timestamp']].nunique().max(axis=1).gt(1)
        if conflict.any(): raise ValueError('ID Kejadian yang sama memiliki wilayah atau waktu berbeda.')
        observed=valid.drop_duplicates('id')
    elif mode=='proxy': observed=valid.drop_duplicates(keys)
    else: observed=valid
    observed=observed.copy()
    issues['Unit analisis catatan']=len(observed)
    observed['malam']=observed.timestamp.dt.hour.ge(18)|observed.timestamp.dt.hour.lt(6)
    observed['akhir_pekan']=observed.timestamp.dt.dayofweek.ge(5)
    observed['bulan']=observed.timestamp.dt.month
    monthly=observed.groupby(['Wilayah','bulan']).size().unstack(fill_value=0).reindex(columns=range(7,13),fill_value=0)
    g=observed.groupby('Wilayah').agg(X1=('timestamp','size'),Malam=('malam','sum'),Akhir_pekan=('akhir_pekan','sum'))
    g['Puncak']=monthly.max(axis=1)
    g['X2']=g.Malam/g.X1;g['X3']=g.Akhir_pekan/g.X1;g['X4']=g.Puncak/g.X1
    g['Bulan_puncak']=monthly.apply(lambda s:', '.join(str(m) for m in s.index[s==s.max()]),axis=1)
    g=g.join(monthly.rename(columns=lambda m:f'Bulan_{m}')).reset_index().sort_values('Wilayah').reset_index(drop=True)
    missing=sorted(set(REGIONS)-set(g.Wilayah))
    issues['Wilayah teramati']=len(g);issues['Wilayah tanpa catatan valid']=len(missing)
    return {'features':g,'audit':issues,'absent':missing,'mode':mode}
def fit_candidates(prepared):
    f=prepared['features']; features=[c for c in FEATURES if f[c].nunique()>1]
    if not features: raise ValueError('Tidak terdapat fitur yang bervariasi.')
    scaler=MinMaxScaler();z=scaler.fit_transform(f[features]); n=len(f); max_k=min(6,n-1,len(np.unique(z,axis=0)))
    if max_k<2: raise ValueError('Objek atau vektor berbeda tidak cukup untuk evaluasi K-Means.')
    records=[];models={}
    with threadpool_limits(limits=1):
      for k in range(1,max_k+1):
        model=KMeans(n_clusters=k,init='k-means++',n_init=20,max_iter=300,tol=1e-4,random_state=42,algorithm='lloyd').fit(z)
        occupied=len(np.unique(model.labels_));ok=k>=2 and occupied==k and occupied<n
        records.append({'k':k,'WCSS':model.inertia_,'DBI':davies_bouldin_score(z,model.labels_) if ok else np.nan,'Cluster terisi':occupied,'Anggota minimum':int(np.bincount(model.labels_).min())})
        if ok:models[k]=model
    if not models:raise ValueError('Tidak terdapat partisi yang dapat dievaluasi.')
    metrics=pd.DataFrame(records); return {'metrics':metrics,'models':models,'scaler':scaler,'normalized':pd.DataFrame(z,columns=features,index=f.index),'used':features,'suggested':int(metrics.loc[metrics.DBI.idxmin(),'k'])}
def result(prepared, fits, k):
    if k not in fits['models']:raise ValueError('Kandidat k tidak layak.')
    model=fits['models'][k]; f=prepared['features'].copy(); used=fits['used']
    # stable descriptive group identity, sorted by mean X1 (no assumed risk category)
    f['raw']=model.labels_; ordering=f.groupby('raw').X1.mean().sort_values(ascending=False,kind='stable').index
    labels={j:f'C{i+1}' for i,j in enumerate(ordering)}
    f['Cluster']=f.raw.map(labels);f=f.drop(columns='raw')
    summary=f.groupby('Cluster').agg(Anggota=('Wilayah','size'),**{x:(x,'mean') for x in FEATURES}).reset_index()
    norm=fits['normalized'].copy();norm.insert(0,'Wilayah',f.Wilayah);norm['Cluster']=f.Cluster
    centers=norm.groupby('Cluster')[used].mean().reset_index()
    return f,summary,norm,centers
