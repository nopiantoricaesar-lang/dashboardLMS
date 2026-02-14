import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px

# --- Konfigurasi Halaman ---
st.set_page_config(
    page_title="Dashboard SDM Kesehatan",
    page_icon="🏥",
    layout="wide"
)

# --- Koneksi ke Database ---
@st.cache_resource
def get_data():
    # Kita buat database sementara di memori (RAM)
    con = duckdb.connect(database=':memory:')
    
    # Load data parquet yang sudah dikompres tadi
    # Ini sangat cepat!
    con.execute("CREATE TABLE ringkasan AS SELECT * FROM 'data_ringkas.parquet'")
    return con

con = get_data()

# --- Judul ---
st.title("🏥 Dashboard Nasional Pelatihan Kesehatan")
st.markdown("Monitor partisipasi tenaga kesehatan dalam pengembangan kompetensi.")
st.markdown("---")

# --- SIDEBAR (Filter) ---
st.sidebar.header("🔍 Filter Data")

# 1. Filter Provinsi
# Ambil daftar provinsi dari database
list_provinsi = con.execute("SELECT DISTINCT Provinsi FROM ringkasan ORDER BY Provinsi").df()
pilihan_provinsi = st.sidebar.multiselect(
    "Pilih Provinsi:",
    options=list_provinsi['Provinsi'].tolist(),
    default=[] # Kosong berarti semua
)

# 2. Filter Profesi
list_profesi = con.execute("SELECT DISTINCT Profesi FROM ringkasan ORDER BY Profesi").df()
pilihan_profesi = st.sidebar.multiselect(
    "Pilih Profesi:",
    options=list_profesi['Profesi'].tolist(),
    default=[]
)

# --- MEMBANGUN QUERY DINAMIS ---
base_query = "SELECT * FROM ringkasan WHERE 1=1"
params = []

if pilihan_provinsi:
    base_query += " AND Provinsi IN (" + ",".join([f"'{x}'" for x in pilihan_provinsi]) + ")"

if pilihan_profesi:
    base_query += " AND Profesi IN (" + ",".join([f"'{x}'" for x in pilihan_profesi]) + ")"

# Eksekusi Query ke DuckDB
df_filtered = con.execute(base_query).df()

# --- METRIC CARDS (Angka Besar) ---
col1, col2, col3, col4 = st.columns(4)

total_peserta = df_filtered['Total'].sum()
total_kegiatan = df_filtered['Judul Pembelajaran'].nunique()
top_provinsi = df_filtered.groupby('Provinsi')['Total'].sum().idxmax() if not df_filtered.empty else "-"
top_profesi = df_filtered.groupby('Profesi')['Total'].sum().idxmax() if not df_filtered.empty else "-"

col1.metric("Total Peserta Terfilter", f"{total_peserta:,.0f}")
col2.metric("Jumlah Judul Kegiatan", f"{total_kegiatan:,.0f}")
col3.metric("Provinsi Teraktif", top_provinsi)
col4.metric("Profesi Terbanyak", top_profesi)

st.markdown("---")

# --- GRAFIK VISUALISASI ---

col_kiri, col_kanan = st.columns([2, 1])

with col_kiri:
    st.subheader("📊 Tren Peserta Berdasarkan Profesi")
    if not df_filtered.empty:
        # Agregasi data untuk grafik
        df_chart = df_filtered.groupby('Profesi')['Total'].sum().reset_index().sort_values('Total', ascending=False).head(10)
        st.bar_chart(df_chart.set_index('Profesi'))
    else:
        st.info("Data tidak ditemukan untuk filter ini.")

with col_kanan:
    st.subheader("Gender")
    if not df_filtered.empty:
        df_gender = df_filtered.groupby('Jenis Kelamin')['Total'].sum()
        st.write(df_gender)
    
    st.subheader("Status Kelulusan")
    if not df_filtered.empty:
        df_lulus = df_filtered.groupby('Status_Lulus')['Total'].sum()
        st.dataframe(df_lulus, use_container_width=True)

# --- TABEL DATA TERPERINCI ---
with st.expander("Lihat Detail Institusi Penyelenggara (Top 20)"):
    if not df_filtered.empty:
        query_top_institusi = """
            SELECT "Institusi Penyelenggara", SUM(Total) as Jumlah_Peserta
            FROM df_filtered
            GROUP BY 1
            ORDER BY 2 DESC
            LIMIT 20
        """
        st.dataframe(duckdb.query(query_top_institusi).df(), use_container_width=True)