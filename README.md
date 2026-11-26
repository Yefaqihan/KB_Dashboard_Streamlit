# Dashboard Potensi Energi Hijau Indonesia (Streamlit)

Dashboard interaktif 5 halaman untuk Tugas Akhir Kecerdasan Bisnis (studi kasus 8 kota besar Indonesia).
Seluruh file sumber di folder `data/` dibaca secara **read-only** langsung dari output `02_CLEAN`, `03_INTEGRASI`, dan `04_MINING`.

## Cara Menjalankan di Komputer Lokal

1. Buka terminal di folder `KB_Dashboard_Streamlit`.
2. Instal library yang diperlukan (cukup sekali):
   ```powershell
   pip install -r requirements.txt
   ```
3. Jalankan dashboard:
   ```powershell
   streamlit run app.py
   ```
4. Browser akan terbuka otomatis di `http://localhost:8501`.
5. Tekan `Ctrl + C` di terminal untuk menghentikan server.
