"""Dashboard sederhana & mudah dipahami: Potensi Energi Surya dan Angin di 8 Kota Indonesia."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Potensi Energi Hijau Indonesia",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = Path(__file__).parent / "data"
DIR_CLEAN = DATA_DIR / "02_CLEAN"
DIR_INTEGRASI = DATA_DIR / "03_INTEGRASI"
DIR_MINING = DATA_DIR / "04_MINING"

BULAN_LABEL = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
    7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des",
}

FUEL_LABEL = {
    "Coal": "Batu Bara",
    "Gas": "Gas Alam",
    "Hydro": "Air (PLTA)",
    "Oil": "Minyak / Diesel",
    "Geothermal": "Panas Bumi",
}

FEATURE_LABEL = {
    "direct_radiation": "Cahaya Matahari Langsung",
    "diffuse_radiation": "Cahaya Terpencar (Saat Berawan)",
    "surface_pressure": "Tekanan Udara",
    "temperature_2m": "Suhu Udara",
    "wind_gusts_10m": "Hembusan Angin Kencang",
    "relative_humidity_2m": "Kelembapan Udara",
    "wind_speed_10m": "Kecepatan Angin",
    "precipitation": "Curah Hujan",
    "cloud_cover": "Tutupan Awan",
}


@st.cache_data(show_spinner="Menyiapkan data dashboard...")
def load_summary_data() -> dict[str, pd.DataFrame]:
    """Memuat seluruh ringkasan data bersih dan hasil analisis secara read-only."""
    return {
        "agg_year": pd.read_csv(DIR_INTEGRASI / "agg_city_year.csv"),
        "agg_month": pd.read_csv(DIR_INTEGRASI / "agg_city_month.csv"),
        "rank_awal": pd.read_csv(DIR_INTEGRASI / "ranking_potensi_awal.csv"),
        "rank_kota": pd.read_csv(DIR_MINING / "ranking_kota.csv"),
        "cluster_res": pd.read_csv(DIR_MINING / "cluster_results.csv"),
        "cluster_prof": pd.read_csv(DIR_MINING / "cluster_profile.csv"),
        "reg_metrics": pd.read_csv(DIR_MINING / "regression_metrics.csv"),
        "feat_imp": pd.read_csv(DIR_MINING / "feature_importance.csv"),
        "vif": pd.read_csv(DIR_MINING / "vif_report.csv"),
        "gppdb": pd.read_csv(DIR_CLEAN / "02_CLEAN_GPPDB_clean.csv"),
    }


@st.cache_data(show_spinner="Menyiapkan profil jam harian...")
def load_hourly_and_coords() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Membaca data profil jam harian & koordinat kota.
    
    Menggunakan file ringkasan kecil (agg_city_hour.csv + koordinat_kota.csv)
    agar bisa di-deploy ke Streamlit Cloud tanpa master_table.csv (167 MB).
    Jika master_table.csv tersedia secara lokal, file tersebut juga bisa dipakai.
    """
    hourly_path = DIR_INTEGRASI / "agg_city_hour.csv"
    coords_path = DIR_INTEGRASI / "koordinat_kota.csv"
    master_path = DIR_INTEGRASI / "master_table.csv"

    if hourly_path.exists() and coords_path.exists():
        hourly = pd.read_csv(hourly_path)
        coords = pd.read_csv(coords_path)
    elif master_path.exists():
        cols = [
            "city", "latitude", "longitude", "timezone",
            "year", "hour", "shortwave_radiation", "wind_speed_10m", "pv_power_w",
        ]
        df = pd.read_csv(master_path, usecols=cols)
        coords = df[["city", "latitude", "longitude", "timezone"]].drop_duplicates().sort_values("city")
        hourly = (
            df.groupby(["city", "year", "hour"], as_index=False)[
                ["shortwave_radiation", "wind_speed_10m", "pv_power_w"]
            ]
            .mean(numeric_only=True)
        )
    else:
        st.error("File data jam harian tidak ditemukan. Pastikan agg_city_hour.csv atau master_table.csv ada di folder data/03_INTEGRASI/.")
        st.stop()
    return hourly, coords


def make_geo_map(df: pd.DataFrame, lat: str, lon: str, size: str, color: str, hover_name: str,
                 hover_data: dict, color_map: dict | None = None, title: str = "") -> go.Figure:
    """Membuat peta interaktif OpenStreetMap dengan gaya bersih."""
    common = dict(
        data_frame=df,
        lat=lat,
        lon=lon,
        size=size,
        color=color,
        hover_name=hover_name,
        hover_data=hover_data,
        zoom=3.9,
        center={"lat": -2.5, "lon": 118.0},
        title=title,
        size_max=26,
    )
    if color_map:
        common["color_discrete_map"] = color_map
    if hasattr(px, "scatter_map"):
        fig = px.scatter_map(**common, map_style="open-street-map")
    else:
        fig = px.scatter_mapbox(**common, mapbox_style="open-street-map")
    fig.update_layout(margin={"l": 0, "r": 0, "t": 40, "b": 0}, height=410)
    return fig


def render_page_1(data: dict[str, pd.DataFrame], coords: pd.DataFrame,
                  sel_cities: list[str], year_range: tuple[int, int]) -> None:
    """Halaman 1: Ringkasan Umum & Peta Potensi 8 Kota."""
    st.title("Kota Mana yang Paling Cocok untuk Energi Surya & Angin?")
    st.write("Perbandingan potensi sinar matahari, kecepatan angin, dan perkiraan listrik panel surya di 8 kota besar Indonesia (2016–2025).")

    df_y = data["agg_year"]
    df_y_filt = df_y[df_y["city"].isin(sel_cities) & df_y["year"].between(*year_range)]
    df_pv_filt = df_y_filt[df_y_filt["year"].between(2020, 2023)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rata-rata Sinar Matahari", f"{df_y_filt['shortwave_radiation'].mean():.0f} W/m²")
    c2.metric("Rata-rata Kecepatan Angin", f"{df_y_filt['wind_speed_10m'].mean():.1f} km/jam")
    pv_val = df_pv_filt["pv_power_w"].mean() if not df_pv_filt.empty else float("nan")
    c3.metric("Perkiraan Daya Panel Surya", f"{pv_val:.0f} Watt" if pd.notna(pv_val) else "N/A")
    c4.metric("Rata-rata Suhu Udara", f"{df_y_filt['temperature_2m'].mean():.1f} °C")

    st.success("**Kesimpulan Utama:** **Denpasar** dan **Surabaya** menempati peringkat #1 dan #2 terbaik untuk energi surya sekaligus energi angin. Makassar dan Jakarta menyusul di posisi #3 dan #4.")

    rank_df = (
        data["rank_awal"]
        .merge(coords, on="city", how="left")
        .merge(data["rank_kota"][["city", "dominant_cluster"]], on="city", how="left")
    )
    rank_df["Kategori Cuaca"] = rank_df["dominant_cluster"].map(
        {0: "Potensi Tinggi (Sering Cerah)", 1: "Potensi Sedang (Sering Berawan)"}
    )
    rank_filt = rank_df[rank_df["city"].isin(sel_cities)].sort_values("rank_surya_ghi")

    col_map, col_bar = st.columns([1.15, 1])
    with col_map:
        fig_map = make_geo_map(
            rank_filt,
            lat="latitude",
            lon="longitude",
            size="shortwave_radiation",
            color="Kategori Cuaca",
            hover_name="city",
            hover_data={
                "rank_surya_ghi": True,
                "rank_angin_10m": True,
                "shortwave_radiation": ":.0f",
                "wind_speed_10m": ":.1f",
                "latitude": False,
                "longitude": False,
            },
            color_map={
                "Potensi Tinggi (Sering Cerah)": "#f59e0b",
                "Potensi Sedang (Sering Berawan)": "#3b82f6",
            },
            title="Peta Sebaran Potensi 8 Kota",
        )
        fig_map.update_layout(height=510)
        st.plotly_chart(fig_map, width="stretch")

    with col_bar:
        fig_surya = px.bar(
            rank_filt.sort_values("shortwave_radiation"),
            x="shortwave_radiation",
            y="city",
            orientation="h",
            title="Peringkat Sinar Matahari (Makin Tinggi Makin Baik)",
            labels={"shortwave_radiation": "Sinar Matahari (W/m²)", "city": ""},
            text_auto=".0f",
            color_discrete_sequence=["#f59e0b"],
        )
        fig_surya.update_yaxes(dtick=1, tickmode="linear")
        fig_surya.update_traces(textposition="outside", cliponaxis=False)
        fig_surya.update_layout(height=250, margin={"l": 0, "r": 40, "t": 35, "b": 0})
        st.plotly_chart(fig_surya, width="stretch")

        fig_angin = px.bar(
            rank_filt.sort_values("wind_speed_10m"),
            x="wind_speed_10m",
            y="city",
            orientation="h",
            title="Peringkat Kecepatan Angin (km/jam)",
            labels={"wind_speed_10m": "Kecepatan Angin (km/jam)", "city": ""},
            text_auto=".1f",
            color_discrete_sequence=["#0ea5e9"],
        )
        fig_angin.update_yaxes(dtick=1, tickmode="linear")
        fig_angin.update_traces(textposition="outside", cliponaxis=False)
        fig_angin.update_layout(height=250, margin={"l": 0, "r": 40, "t": 35, "b": 0})
        st.plotly_chart(fig_angin, width="stretch")

    st.subheader("Ringkasan Angka per Kota")
    tampil = rank_filt[[
        "city", "rank_surya_ghi", "rank_angin_10m",
        "shortwave_radiation", "wind_speed_10m", "pv_power_w", "temperature_2m", "precipitation",
    ]].copy()
    tampil["shortwave_radiation"] = tampil["shortwave_radiation"].round(1)
    tampil["wind_speed_10m"] = tampil["wind_speed_10m"].round(1)
    tampil["pv_power_w"] = tampil["pv_power_w"].round(1)
    tampil["temperature_2m"] = tampil["temperature_2m"].round(1)
    tampil["precipitation"] = tampil["precipitation"].round(0)
    tampil = tampil.rename(columns={
        "city": "Kota",
        "rank_surya_ghi": "Peringkat Surya",
        "rank_angin_10m": "Peringkat Angin",
        "shortwave_radiation": "Sinar Matahari (W/m²)",
        "wind_speed_10m": "Kecepatan Angin (km/jam)",
        "pv_power_w": "Daya Panel Surya (Watt)",
        "temperature_2m": "Suhu (°C)",
        "precipitation": "Total Curah Hujan (mm)",
    })
    st.dataframe(tampil, width="stretch", hide_index=True)


def render_page_2(data: dict[str, pd.DataFrame], hourly: pd.DataFrame,
                  sel_cities: list[str], year_range: tuple[int, int]) -> None:
    """Halaman 2: Waktu Terbaik (Musim Bulanan, Jam Harian, & Tren Tahunan)."""
    st.title("Kapan Sinar Matahari & Angin Paling Optimal?")
    st.write("Melihat bulan apa saja yang paling cerah, jam berapa panel surya menghasilkan listrik paling besar, dan trennya dari tahun ke tahun.")

    df_m = data["agg_month"]
    df_m_filt = df_m[df_m["city"].isin(sel_cities) & df_m["year"].between(*year_range)]
    m_avg = df_m_filt.groupby("month", as_index=False)[
        ["shortwave_radiation", "cloud_cover", "wind_speed_10m"]
    ].mean(numeric_only=True)
    m_avg["Bulan"] = m_avg["month"].map(BULAN_LABEL)

    col1, col2 = st.columns(2)
    with col1:
        fig_season = go.Figure()
        fig_season.add_trace(go.Bar(
            x=m_avg["Bulan"], y=m_avg["cloud_cover"],
            name="Tutupan Awan (%)", marker_color="rgba(148, 163, 184, 0.45)", yaxis="y2",
        ))
        fig_season.add_trace(go.Scatter(
            x=m_avg["Bulan"], y=m_avg["shortwave_radiation"],
            name="Sinar Matahari (W/m²)", mode="lines+markers", line=dict(color="#f59e0b", width=3),
        ))
        fig_season.update_layout(
            title="Pola Bulanan: Sinar Matahari vs Tutupan Awan",
            yaxis=dict(title="Sinar Matahari (W/m²)"),
            yaxis2=dict(title="Tutupan Awan (%)", overlaying="y", side="right", range=[0, 100]),
            legend=dict(orientation="h", y=1.12),
        )
        st.plotly_chart(fig_season, width="stretch")
        st.info("**Pola Musiman:** Sinar matahari paling tinggi terjadi pada musim kemarau (**Juli–September**) saat awan paling sedikit.")

    with col2:
        h_filt = hourly[hourly["city"].isin(sel_cities) & hourly["year"].between(*year_range)]
        h_pv = h_filt[h_filt["year"].between(2020, 2023)].groupby("hour", as_index=False)["pv_power_w"].mean()
        fig_hr = px.area(
            h_pv, x="hour", y="pv_power_w",
            title="Produksi Listrik Panel Surya per Jam (Waktu Setempat)",
            labels={"hour": "Jam (00:00 – 23:00)", "pv_power_w": "Daya Listrik (Watt)"},
            color_discrete_sequence=["#10b981"],
        )
        fig_hr.update_xaxes(dtick=2)
        st.plotly_chart(fig_hr, width="stretch")
        st.info("**Jam Produktif:** Panel surya mulai aktif pukul 06:00 dan menghasilkan listrik paling besar pukul **09:00–15:00**.")

    df_y = data["agg_year"]
    df_y_filt = df_y[df_y["city"].isin(sel_cities) & df_y["year"].between(*year_range)]
    fig_yr = px.line(
        df_y_filt, x="year", y="shortwave_radiation", color="city", markers=True,
        title="Tren Sinar Matahari dari Tahun ke Tahun (2016–2025)",
        labels={"year": "Tahun", "shortwave_radiation": "Sinar Matahari (W/m²)", "city": "Kota"},
    )
    fig_yr.update_xaxes(dtick=1)
    st.plotly_chart(fig_yr, width="stretch")


def render_page_3(data: dict[str, pd.DataFrame], sel_cities: list[str],
                  year_range: tuple[int, int]) -> None:
    """Halaman 3: Pengelompokan Cuaca Kota (Bahasa Umum Tanpa Istilah Rumit)."""
    st.title("Pengelompokan Kota Berdasarkan Kondisi Cuaca")
    st.write("Dari data cuaca bulanan selama 10 tahun, kondisi tiap kota terbagi menjadi **2 kelompok besar**: bulan yang cerah-berangin dan bulan yang cenderung berawan.")

    prof = data["cluster_prof"].set_index("cluster_kmeans")
    c0, c1 = prof.loc[0], prof.loc[1]

    col_a, col_b = st.columns(2)
    with col_a:
        st.success(
            f"### ☀️ Kelompok 1: Cerah & Berangin (Potensi Tinggi)\n"
            f"- Sinar matahari rata-rata: **{c0['shortwave_radiation']:.0f} W/m²**\n"
            f"- Kecepatan angin rata-rata: **{c0['wind_speed_10m']:.1f} km/jam**\n"
            f"- Tutupan awan: **{c0['cloud_cover']:.0f}%** (langit lebih bersih)\n"
            f"- Jumlah kejadian: **{int(c0['jumlah_unit'])} bulan** (30% dari total)"
        )
    with col_b:
        st.info(
            f"### ☁️ Kelompok 2: Cenderung Berawan (Potensi Sedang)\n"
            f"- Sinar matahari rata-rata: **{c1['shortwave_radiation']:.0f} W/m²**\n"
            f"- Kecepatan angin rata-rata: **{c1['wind_speed_10m']:.1f} km/jam**\n"
            f"- Tutupan awan: **{c1['cloud_cover']:.0f}%** (lebih mendung)\n"
            f"- Jumlah kejadian: **{int(c1['jumlah_unit'])} bulan** (70% dari total)"
        )

    df_c = data["cluster_res"].copy()
    df_c = df_c[df_c["city"].isin(sel_cities) & df_c["year"].between(*year_range)]
    df_c["Kelompok Cuaca"] = df_c["cluster_kmeans"].map(
        {0: "Cerah & Berangin (Potensi Tinggi)", 1: "Cenderung Berawan (Potensi Sedang)"}
    )

    col1, col2 = st.columns(2)
    with col1:
        prop_city = df_c.groupby(["city", "Kelompok Cuaca"], as_index=False).size()
        tot_city = prop_city.groupby("city")["size"].transform("sum")
        prop_city["Persen (%)"] = (prop_city["size"] / tot_city * 100).round(1)
        order_city = (
            prop_city[prop_city["Kelompok Cuaca"].str.startswith("Cerah")]
            .sort_values("Persen (%)")["city"]
            .tolist()
        )
        fig_prop = px.bar(
            prop_city, x="Persen (%)", y="city", color="Kelompok Cuaca", orientation="h",
            category_orders={"city": order_city},
            color_discrete_map={
                "Cerah & Berangin (Potensi Tinggi)": "#f59e0b",
                "Cenderung Berawan (Potensi Sedang)": "#94a3b8",
            },
            title="Seberapa Sering Tiap Kota Mengalami Bulan Cerah (%)",
            labels={"city": ""},
            barmode="stack",
            text="Persen (%)",
        )
        st.plotly_chart(fig_prop, width="stretch")

    with col2:
        prop_month = df_c.groupby(["month", "Kelompok Cuaca"], as_index=False).size()
        prop_month["Bulan"] = prop_month["month"].map(BULAN_LABEL)
        fig_m = px.bar(
            prop_month, x="Bulan", y="size", color="Kelompok Cuaca",
            color_discrete_map={
                "Cerah & Berangin (Potensi Tinggi)": "#f59e0b",
                "Cenderung Berawan (Potensi Sedang)": "#94a3b8",
            },
            title="Bulan Apa Saja Kondisi Cerah Paling Sering Terjadi?",
            labels={"size": "Jumlah Kejadian (Kota-Bulan)"},
        )
        st.plotly_chart(fig_m, width="stretch")

    with st.expander("Detail Teknis Analisis Clustering (Untuk Tanya Jawab)"):
        st.write("Metode: **K-Means Clustering** pada 960 unit kota-bulan (ERA5 2016–2025), menghasilkan `k = 2` optimal dengan **Silhouette Score = 0,3963** dan **PCA 2D = 75,9%** varians.")
        img1, img2 = st.columns(2)
        img1.image(str(DIR_MINING / "elbow_silhouette.png"), caption="Penentuan Jumlah Kelompok (Elbow & Silhouette)", width="stretch")
        img2.image(str(DIR_MINING / "pca_scatter.png"), caption="Sebaran 2 Kelompok pada Peta PCA", width="stretch")


def render_page_4(data: dict[str, pd.DataFrame]) -> None:
    """Halaman 4: Faktor Cuaca yang Memengaruhi Listrik Panel Surya."""
    st.title("Faktor Cuaca Apa yang Paling Memengaruhi Listrik Panel Surya?")
    st.write("Hasil uji prediksi daya listrik panel surya (kapasitas 1.000 Watt) menggunakan data cuaca tahun 2020–2023.")

    metrics = data["reg_metrics"].set_index("model")
    rf = metrics.loc["Random Forest"]

    k1, k2, k3 = st.columns(3)
    k1.metric("Faktor Paling Berpengaruh", "Cahaya Matahari Langsung (77%)")
    k2.metric("Tingkat Ketepatan Prediksi", f"{rf['r2'] * 100:.1f}%")
    k3.metric("Rata-rata Selisih Prediksi", f"± {rf['mae_watt']:.1f} Watt")

    col1, col2 = st.columns([1.2, 1])
    with col1:
        fi = data["feat_imp"].copy()
        fi["Faktor Cuaca"] = fi["feature"].map(FEATURE_LABEL).fillna(fi["feature"])
        fi["Pengaruh (%)"] = (fi["rf_importance"] * 100).round(1)
        fi = fi.sort_values("Pengaruh (%)")

        fig_fi = px.bar(
            fi, x="Pengaruh (%)", y="Faktor Cuaca", orientation="h",
            title="Peringkat Pengaruh Cuaca Terhadap Listrik Panel Surya (%)",
            labels={"Faktor Cuaca": ""},
            text_auto=".1f",
            color_discrete_sequence=["#f59e0b"],
        )
        st.plotly_chart(fig_fi, width="stretch")

    with col2:
        st.subheader("Intisari Temuan")
        st.success("1. **Sinar matahari adalah penentu utama (90%)**: Gabungan cahaya matahari langsung (**77,1%**) dan cahaya terpencar saat berawan (**12,9%**) menentukan 90% hasil listrik panel.")
        st.warning("2. **Terlalu panas justru menurunkan efisiensi**: Meski matahari harus terik, suhu udara yang terlalu tinggi membuat kinerja panel sedikit menurun.")
        st.info("3. **Prediksi sangat akurat**: Dari kondisi cuaca saja, besar listrik yang dihasilkan panel surya bisa diperkirakan dengan ketepatan **90,1%** (selisih rata-rata hanya **±35,8 Watt** pada panel 1.000 Watt).")

    with st.expander("Detail Teknis Model Statistik (Untuk Tanya Jawab)"):
        st.write((DIR_MINING / "ringkasan_regresi.txt").read_text(encoding="utf-8"))
        st.image(str(DIR_MINING / "pred_vs_actual.png"), caption="Perbandingan Nilai Aktual vs Prediksi pada Data Uji 2023", width="stretch")
        t1, t2 = st.columns(2)
        t1.dataframe(data["reg_metrics"], width="stretch", hide_index=True)
        t2.dataframe(data["vif"], width="stretch", hide_index=True)


def render_page_5(data: dict[str, pd.DataFrame]) -> None:
    """Halaman 5: Pembangkit Listrik yang Sudah Ada di Indonesia."""
    st.title("Kondisi Pembangkit Listrik Indonesia Saat Ini")
    st.write("Gambaran pembangkit listrik yang sudah beroperasi di Indonesia sebagai perbandingan peluang pengembangan energi surya dan angin.")

    gppdb = data["gppdb"].copy()
    gppdb["Sumber Energi"] = gppdb["primary_fuel"].map(FUEL_LABEL).fillna(gppdb["primary_fuel"])

    fuels = sorted(gppdb["Sumber Energi"].unique())
    sel_fuels = st.multiselect("Pilih Sumber Energi", fuels, default=fuels)
    g_filt = gppdb[gppdb["Sumber Energi"].isin(sel_fuels)]

    total_mw = g_filt["capacity_mw"].sum()
    ebt_mw = g_filt[g_filt["primary_fuel"].isin(["Hydro", "Geothermal"])]["capacity_mw"].sum()
    ebt_pct = (ebt_mw / total_mw * 100) if total_mw > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Jumlah Pembangkit Terdata", f"{len(g_filt)}")
    k2.metric("Total Kapasitas Listrik", f"{total_mw:,.0f} MW")
    k3.metric("Energi Terbarukan Saat Ini", f"{ebt_pct:.1f}% (Air & Panas Bumi)")
    k4.metric("Pembangkit Surya & Angin Besar", "0 (Peluang Baru)")

    col1, col2 = st.columns([1.2, 1])
    with col1:
        fig_map = make_geo_map(
            g_filt,
            lat="latitude",
            lon="longitude",
            size="capacity_mw",
            color="Sumber Energi",
            hover_name="name",
            hover_data={"capacity_mw": ":,.0f", "owner": True, "latitude": False, "longitude": False},
            title="Sebaran Pembangkit Listrik Eksisting di Indonesia",
        )
        st.plotly_chart(fig_map, width="stretch")

    with col2:
        mix = g_filt.groupby("Sumber Energi", as_index=False)["capacity_mw"].sum()
        fig_pie = px.pie(
            mix, names="Sumber Energi", values="capacity_mw", hole=0.45,
            title="Porsi Sumber Energi Listrik Saat Ini",
        )
        fig_pie.update_layout(height=410)
        st.plotly_chart(fig_pie, width="stretch")

    col3, col4 = st.columns(2)
    with col3:
        top10 = g_filt.nlargest(10, "capacity_mw").sort_values("capacity_mw")
        fig_top = px.bar(
            top10, x="capacity_mw", y="name", color="Sumber Energi", orientation="h",
            title="10 Pembangkit Berkapasitas Terbesar",
            labels={"capacity_mw": "Kapasitas (MW)", "name": ""},
        )
        st.plotly_chart(fig_top, width="stretch")

    with col4:
        st.subheader("Daftar Pembangkit Listrik")
        tabel_g = g_filt[["name", "Sumber Energi", "capacity_mw", "owner"]].rename(columns={
            "name": "Nama Pembangkit",
            "capacity_mw": "Kapasitas (MW)",
            "owner": "Pengelola",
        })
        st.dataframe(tabel_g, width="stretch", hide_index=True)


def main() -> None:
    """Mengatur menu navigasi dan filter utama dashboard."""
    data = load_summary_data()
    hourly, coords = load_hourly_and_coords()

    st.sidebar.header("Menu Dashboard")
    page = st.sidebar.radio(
        "Pilih Halaman",
        [
            "1. Ringkasan & Peta Kota",
            "2. Waktu Terbaik (Bulan & Jam)",
            "3. Kelompok Cuaca Kota",
            "4. Faktor Penentu Listrik Surya",
            "5. Pembangkit Listrik Saat Ini",
        ],
    )

    all_cities = sorted(coords["city"].tolist())
    if not page.startswith(("4.", "5.")):
        st.sidebar.divider()
        st.sidebar.subheader("Filter Tampilan")
        sel_cities = st.sidebar.multiselect("Pilih Kota", all_cities, default=all_cities)
        if not sel_cities:
            st.warning("Pilih minimal 1 kota di sebelah kiri.")
            st.stop()
        year_range = st.sidebar.slider("Rentang Tahun", 2016, 2025, (2016, 2025))
    else:
        sel_cities = all_cities
        year_range = (2016, 2025)

    if page.startswith("1."):
        render_page_1(data, coords, sel_cities, year_range)
    elif page.startswith("2."):
        render_page_2(data, hourly, sel_cities, year_range)
    elif page.startswith("3."):
        render_page_3(data, sel_cities, year_range)
    elif page.startswith("4."):
        render_page_4(data)
    else:
        render_page_5(data)


if __name__ == "__main__":
    main()
