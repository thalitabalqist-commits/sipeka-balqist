from pathlib import Path
from html import escape
import io
import hashlib
import pandas as pd
import altair as alt
import streamlit as st
from core import prepare, fit_candidates, result, read_excel, FEATURES, REGIONS
from demo import make_demo

st.set_page_config(page_title="SIPEKA | Dashboard Kecelakaan", page_icon="📊", layout="wide")
st.markdown("<style>"+Path(__file__).with_name("style.css").read_text(encoding="utf-8")+"</style>",unsafe_allow_html=True)

PAGES=["Ringkasan","Data & validasi","Fitur & normalisasi","Evaluasi model","Hasil clustering","Ekspor laporan","Panduan"]
COLORS=["#0F766E","#3873B4","#E4A441","#8A69BA","#D36B55","#5982A1"]
MONTHS=["Jul","Agu","Sep","Okt","Nov","Des"]
DEFS={"X1":"Jumlah kejadian","X2":"Proporsi malam","X3":"Proporsi akhir pekan","X4":"Proporsi bulan puncak"}
def number(i): return f"{int(i):,}".replace(",",".")
def nav(page): st.session_state["page"]=page
def use_demo():
    st.session_state["source"]="demo"
    st.session_state["page"]="Ringkasan"
def use_upload():
    st.session_state["source"]="upload"
    st.session_state["page"]="Data & validasi"
def hero(title,subtitle):
    st.markdown(f'<div class="hero"><div class="hero-mark"></div><div class="eyebrow">SIPEKA · SUMATERA BARAT</div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p><span class="period">Juli – Desember 2025</span></div>',unsafe_allow_html=True)
def footer():
    st.markdown('<div class="footer">SIPEKA · Balqist Thalita Zamira · Teknik Informatika, UPI YPTK Padang · Penelitian akademik, bukan sistem resmi PT Jasa Raharja.</div>',unsafe_allow_html=True)
def table(df, **kwargs):
    st.dataframe(df,hide_index=True,use_container_width=True,**kwargs)
def chart(c):
    st.altair_chart(c.configure_view(stroke=None).configure_axis(labelColor="#526679",titleColor="#526679",gridColor="#E3E9EF").configure_legend(labelColor="#526679",titleColor="#526679"),use_container_width=True)
def color_cluster():
    return alt.Color("Cluster:N",scale=alt.Scale(domain=["C"+str(i) for i in range(1,7)],range=COLORS),title="Cluster")
def monthly_chart(f):
    mon=pd.DataFrame({"Bulan":MONTHS,"Kejadian":[int(f[f"Bulan_{i}"].sum()) for i in range(7,13)]})
    base=alt.Chart(mon).encode(x=alt.X("Bulan:N",sort=MONTHS,title=None,axis=alt.Axis(labelAngle=0)),y=alt.Y("Kejadian:Q",title="Jumlah kejadian"),tooltip=["Bulan","Kejadian"])
    chart((base.mark_area(color="#BDE7DF",opacity=.5,interpolate="monotone")+base.mark_line(color="#0F766E",point=True,interpolate="monotone",strokeWidth=3)).properties(height=240))
def regional_chart(f):
    chart(alt.Chart(f).mark_bar(cornerRadiusEnd=5).encode(x=alt.X("X1:Q",title="Jumlah kejadian"),y=alt.Y("Wilayah:N",sort="-x",title=None,axis=alt.Axis(labelLimit=240,labelOverlap=False)),color=color_cluster(),tooltip=["Wilayah","Cluster","X1",alt.Tooltip("X2:Q",format=".1%"),alt.Tooltip("X3:Q",format=".1%"),alt.Tooltip("X4:Q",format=".1%")]).properties(height=max(260,len(f)*23)))
def audit_table(a):
    table(pd.DataFrame(list(a.items()),columns=["Pemeriksaan","Jumlah"]))
def download_csv(label,df,name,prefix):
    st.download_button(label,df.to_csv(index=False).encode("utf-8-sig"),file_name=prefix+name,mime="text/csv",key=prefix+name,use_container_width=True)
def format_config():
    return {"X1":st.column_config.NumberColumn("X1 · Kejadian",format="%d"),
        "X2":st.column_config.NumberColumn("X2 · Malam",format="%.4f"),
        "X3":st.column_config.NumberColumn("X3 · Akhir pekan",format="%.4f"),
        "X4":st.column_config.NumberColumn("X4 · Bulan puncak",format="%.4f")}

if "source" not in st.session_state: st.session_state.source="none"
if "page" not in st.session_state: st.session_state.page="Ringkasan"
with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">S</div><div><div class="brand-name">SIPEKA</div><div class="brand-sub">ANALISIS WILAYAH KECELAKAAN</div></div></div>',unsafe_allow_html=True)
    page=st.radio("Navigasi",PAGES,key="page",label_visibility="collapsed")
    st.divider()
    st.markdown("**Sumber data**")
    file=st.file_uploader("Unggah Excel atau CSV",type=["xlsx","csv"],key="data",on_change=use_upload)
    st.button("Coba data simulasi",on_click=use_demo,use_container_width=True,help="Contoh sintetis untuk demonstrasi; bukan data asli.")
    st.caption("Data diproses pada server Streamlit Cloud. Gunakan hanya data simulasi atau data nonpribadi yang diizinkan untuk pemrosesan cloud. Jangan unggah alamat rinci atau identitas korban.")
    st.markdown("**Metode**")
    st.caption("K-Means · Min-Max · Elbow · DBI")
    st.caption("19 kabupaten/kota · Juli–Desember 2025")

source=st.session_state.source
prepared=None; fits=None; digest=""; demo=source=="demo"
if source=="upload" and file is not None:
    try:
        payload=file.getvalue(); digest=hashlib.sha256(payload).hexdigest()[:14]
        raw=read_excel(io.BytesIO(payload)) if file.name.lower().endswith(".xlsx") else pd.read_csv(io.BytesIO(payload))
        prepared=prepare(raw,"id" if "ID Kejadian" in raw.columns else "proxy")
        del raw,payload
    except Exception as e:
        st.error(str(e) if isinstance(e,ValueError) else "Berkas tidak dapat diproses. Periksa format dan isi file.")
elif demo:
    raw=make_demo(); prepared=prepare(raw,"proxy"); del raw; digest="demo"
if demo: st.warning("MODE SIMULASI — data contoh buatan, bukan data aktual PT Jasa Raharja. Jangan gunakan hasil simulasi sebagai hasil penelitian.")
elif prepared is not None:
    st.markdown('<div class="status">Berkas penelitian berhasil dibaca · data rinci tidak ditampilkan</div>',unsafe_allow_html=True)
if prepared:
    a=prepared["audit"]
    blocked=bool(a["Baris ditolak"] or prepared["absent"])
    if blocked:
        with st.container(border=True):
            st.warning(f'{a["Baris ditolak"]} baris ditolak · {len(prepared["absent"])} wilayah tanpa catatan valid.')
            if prepared["absent"]: st.caption("Wilayah tanpa data valid (tidak dianggap nol): "+", ".join(prepared["absent"]))
            agreed=st.checkbox("Saya memahami dan menyetujui penggunaan subset data valid",key="agree_"+digest)
        blocked=not agreed
    if not blocked:
        try: fits=fit_candidates(prepared)
        except ValueError as e: st.error(str(e))
    if fits:
        with st.sidebar:
            options=sorted(fits["models"])
            k=st.selectbox("Jumlah cluster (k)",options,index=options.index(fits["suggested"]),key="k_"+digest)
            st.caption(f"DBI minimum: k = {fits['suggested']}. Tinjau Elbow dan anggota.")
        f,s,n,c=result(prepared,fits,k)
        dbi=float(fits["metrics"].loc[fits["metrics"].k.eq(k),"DBI"].iloc[0])

if page=="Panduan":
    hero("Panduan penggunaan","Mulai dari unggah data hingga pengunduhan hasil agregat.")
    with st.container(border=True):
        st.subheader("Format data")
        st.write("Excel sumber memerlukan kolom Kecamatan (atau Wilayah), Lokasi, dan Waktu Kejadian. CSV bersih juga memerlukan ID Kejadian apabila sudah dibuat saat cleaning.")
        table(pd.DataFrame({"Wilayah":["Kabupaten Agam"],"Lokasi":["Contoh lokasi"],"Waktu Kejadian":["01/07/2025 18:00:00"]}))
        st.caption("Contoh format saja, bukan data penelitian.")
        st.markdown("**Proses:** unggah → validasi dan deduplikasi → agregasi empat fitur → Min-Max → kandidat k → hasil → ekspor.")
        st.markdown("**Konfigurasi:** k-means++, n_init=20, max_iter=300, tol=0,0001, random_state=42; k=2–6 sesuai kelayakan.")
        st.info("Cluster C1, C2, dan seterusnya diurutkan secara deskriptif berdasarkan rerata X1, bukan label resmi tingkat risiko. DBI minimum perlu dibaca bersama Elbow dan ukuran anggota.")
elif page=="Ringkasan":
    hero("Dashboard kerawanan kecelakaan","Sistem Informasi Pengelompokan Wilayah Rawan Kecelakaan · analisis kabupaten/kota menggunakan K-Means.")
    cols=st.columns(4)
    vals=[number(a["Baris sumber"]),number(a["Unit analisis catatan"]),f'{a["Wilayah teramati"]}/19',str(k) if fits else "—"] if prepared else ["—","—","—","—"]
    for col,label,val in zip(cols,["Baris sumber","Kejadian setelah cleaning","Wilayah teramati","Cluster terpilih"],vals): col.metric(label,val)
    if fits:
        left,right=st.columns([1.65,1])
        with left,st.container(border=True):
            st.subheader("Tren kejadian per bulan")
            monthly_chart(f)
        with right,st.container(border=True):
            st.subheader("Komposisi cluster")
            donut=alt.Chart(s).mark_arc(innerRadius=66,outerRadius=105).encode(theta=alt.Theta("Anggota:Q"),color=color_cluster(),tooltip=["Cluster","Anggota",alt.Tooltip("X1:Q",format=".2f",title="Rerata kejadian")]).properties(height=240)
            chart(donut)
        with st.container(border=True):
            st.subheader("Frekuensi kejadian per wilayah")
            regional_chart(f)
        st.caption("Frekuensi adalah catatan dalam periode penelitian, bukan risiko yang disesuaikan dengan paparan lalu lintas.")
    else:
        with st.container(border=True):
            st.subheader("Mulai analisis")
            st.write("Unggah dataset melalui panel kiri untuk menampilkan ringkasan, grafik dan pengelompokan. Jika belum memiliki data, coba simulasi.")
            left,right=st.columns(2)
            left.button("Buka data & validasi",type="primary",on_click=nav,args=("Data & validasi",),use_container_width=True)
            right.button("Lihat contoh dashboard",on_click=use_demo,use_container_width=True)
        st.subheader("Tahapan analisis")
        for col,(num,title,desc) in zip(st.columns(3),[("01","Validasi data","Periksa periode dan catatan ganda."),("02","Evaluasi K-Means","Bandingkan Elbow dan Davies–Bouldin."),("03","Hasil wilayah","Tinjau cluster serta unduh laporan.")]):
            col.markdown(f'<div class="step-card"><span class="num">{num}</span><b>{title}</b><p>{desc}</p></div>',unsafe_allow_html=True)
elif page=="Data & validasi":
    hero("Data & validasi","Periksa sumber, periode, kelengkapan atribut dan catatan ganda.")
    if not prepared:
        st.info("Unggah Excel atau CSV melalui panel Sumber data, atau gunakan simulasi untuk latihan.")
    else:
        cols=st.columns(4)
        for col,(label,key) in zip(cols,[("Baris sumber","Baris sumber"),("Baris ditolak","Baris ditolak"),("Duplikasi lokasi+waktu","Baris berulang menurut kunci lokasi+waktu"),("Kejadian setelah cleaning","Unit analisis catatan")]):
            col.metric(label,number(a[key]))
        with st.container(border=True):
            st.subheader("Hasil validasi")
            audit_table(a)
            st.caption("Deduplikasi menggunakan ID teknis jika tersedia; jika tidak, kombinasi wilayah, lokasi yang diseragamkan, serta waktu identik. Kunci kombinasi bukan ID resmi instansi.")
            st.caption("Lokasi rinci tidak ditampilkan maupun diekspor.")
        if fits: st.button("Lanjut ke fitur & normalisasi",type="primary",on_click=nav,args=("Fitur & normalisasi",))
elif page=="Fitur & normalisasi":
    hero("Fitur & normalisasi","Empat fitur agregat sebagai masukan algoritma K-Means.")
    if prepared:
        for col,(key,desc) in zip(st.columns(4),DEFS.items()): col.markdown(f'<div class="step-card"><span class="num">{key}</span><b>{desc}</b></div>',unsafe_allow_html=True)
        with st.container(border=True):
            st.subheader("Matriks fitur (skala asli)")
            table(prepared["features"][["Wilayah"]+FEATURES],column_config=format_config())
            st.caption("X2: jam 18.00–05.59 · X3: Sabtu/Minggu · X4: jumlah kejadian bulan tertinggi dibagi seluruh kejadian wilayah.")
        if fits:
            with st.container(border=True):
                st.subheader("Matriks Min-Max")
                table(n.drop(columns="Cluster").round(6))
                omitted=set(FEATURES)-set(fits["used"])
                if omitted: st.info("Fitur konstan tidak dipakai model: "+", ".join(sorted(omitted)))
            st.button("Lanjut ke evaluasi",type="primary",on_click=nav,args=("Evaluasi model",))
    else: st.info("Unggah data terlebih dahulu.")
elif page=="Evaluasi model":
    hero("Evaluasi model","Tentukan jumlah cluster dengan grafik Elbow dan Davies–Bouldin Index.")
    if fits:
        cols=st.columns(3); cols[0].metric("k dengan DBI minimum",fits["suggested"]);cols[1].metric("k terpilih",k);cols[2].metric("DBI terpilih",f"{dbi:.4f}")
        l,r=st.columns(2)
        for col,metric,title,color in [(l,"WCSS","Elbow Method","#0F766E"),(r,"DBI","Davies–Bouldin Index","#3873B4")]:
            with col,st.container(border=True):
                st.subheader(title)
                m=fits["metrics"].dropna(subset=[metric])
                base=alt.Chart(m).encode(x=alt.X("k:O",title="Jumlah cluster (k)",axis=alt.Axis(labelAngle=0)),y=alt.Y(metric+":Q",title=metric,scale=alt.Scale(zero=True)),tooltip=["k",alt.Tooltip(metric+":Q",format=".6f")])
                chart((base.mark_line(color=color,strokeWidth=3)+base.mark_point(size=90,filled=True,color=color)).properties(height=260))
        with st.container(border=True):
            st.subheader("Perbandingan kandidat")
            table(fits["metrics"].round(6))
            st.caption("k=1 hanya untuk WCSS. DBI makin kecil menunjukkan pemisahan relatif lebih baik. Pilih k melalui panel kiri.")
        if int(s["Anggota"].min())==1: st.warning("Ada cluster beranggota tunggal. Pertimbangkan karakteristik dan ukuran anggota sebelum menetapkan k.")
        st.button("Lihat hasil clustering",type="primary",on_click=nav,args=("Hasil clustering",))
    else: st.info("Hasil evaluasi tersedia setelah data lolos validasi.")
elif page=="Hasil clustering":
    hero("Hasil clustering","Jelajahi karakteristik kelompok dan perbandingan wilayah.")
    if fits:
        cols=st.columns(3);cols[0].metric("Jumlah cluster",k);cols[1].metric("Wilayah",len(f));cols[2].metric("DBI",f"{dbi:.4f}")
        with st.container(border=True):
            st.subheader("Penyaringan wilayah")
            l,r=st.columns([1,2])
            sel=l.multiselect("Cluster",sorted(f.Cluster.unique()),default=sorted(f.Cluster.unique()),key="filter_"+digest+str(k))
            search=r.text_input("Cari nama kabupaten/kota",placeholder="Contoh: Padang")
            display=f[f.Cluster.isin(sel)&f.Wilayah.str.contains(search,case=False,regex=False)]
            st.caption(f"Menampilkan {len(display)} dari {len(f)} wilayah · filter tidak mengubah model.")
            if len(display):
                regional_chart(display)
                table(display[["Wilayah"]+FEATURES+["Cluster"]],column_config=format_config())
            else: st.info("Tidak ada wilayah sesuai filter.")
        left,right=st.columns([1,1])
        with left,st.container(border=True):
            st.subheader("Karakteristik centroid")
            table(s.round(6))
            st.caption("Rerata setiap fitur dalam skala asli.")
        with right,st.container(border=True):
            st.subheader("Centroid ternormalisasi")
            heat=c.melt(id_vars="Cluster",var_name="Fitur",value_name="Nilai")
            chart(alt.Chart(heat).mark_rect(cornerRadius=4).encode(x=alt.X("Fitur:N",title=None),y=alt.Y("Cluster:N",title=None),color=alt.Color("Nilai:Q",scale=alt.Scale(domain=[0,1],range=["#EDF6F5","#0F766E"])),tooltip=["Cluster","Fitur",alt.Tooltip("Nilai:Q",format=".4f")]).properties(height=210))
            table(c.round(6))
        st.info("C1–Ck diurutkan menurut rerata frekuensi kejadian. Bukan otomatis tingkat risiko tinggi, sedang, atau rendah. Interpretasi mempertimbangkan centroid dan karakteristik wilayah.")
    else: st.info("Hasil clustering tersedia setelah data lolos validasi.")
elif page=="Ekspor laporan":
    hero("Ekspor laporan","Unduh hasil agregat untuk dokumentasi dan penyusunan BAB IV.")
    if fits:
        prefix="SIMULASI_" if demo else "SIPEKA_"
        tables={"Hasil wilayah":f,"Centroid asli":s,"Centroid normal":c,"Evaluasi":fits["metrics"],"Normalisasi":n,"Audit":pd.DataFrame(list(a.items()),columns=["Pemeriksaan","Jumlah"])}
        buf=io.BytesIO()
        with pd.ExcelWriter(buf,engine="openpyxl") as writer:
            for name,df in tables.items(): df.to_excel(writer,sheet_name=name,index=False)
            pd.DataFrame({"Keterangan":["SIMULASI - bukan data penelitian" if demo else "Hasil pengolahan data yang diunggah",f"k={k}","Juli–Desember 2025","Tidak memuat alamat rinci atau identitas korban"]}).to_excel(writer,sheet_name="Informasi",index=False)
        with st.container(border=True):
            st.subheader("Laporan Excel")
            st.write("Enam lembar hasil agregat, audit dan satu lembar informasi.")
            st.download_button("Unduh laporan Excel",buf.getvalue(),file_name=prefix+"Laporan.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary",use_container_width=True)
        st.subheader("File CSV individual")
        for i,(name,df) in enumerate(tables.items()):
            if i%2==0: cols=st.columns(2)
            with cols[i%2]: download_csv("Unduh "+name,df,name.lower().replace(" ","_")+".csv",prefix)
    else: st.info("Unggah dan validasi data sebelum mengunduh hasil.")
footer()
