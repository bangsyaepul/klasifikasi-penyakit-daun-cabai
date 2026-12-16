
# app.py - demo web
# Jalankan: streamlit run app.py

import os
import streamlit as st
from PIL import Image, ImageOps
from predict import Detector


# =====================================================
# KONFIGURASI HALAMAN
# =====================================================

st.set_page_config(
    page_title="Deteksi Penyakit Daun",
    page_icon="🌿"
)

st.title("🌿 Deteksi Daun Cabai, Tomat, dan Kentang")
st.caption(
    "Foto satu daun dengan latar polos dan cahaya cukup "
    "untuk hasil terbaik."
)


# =====================================================
# INFORMASI PENYAKIT
# =====================================================

INFO = {
    "TYLCV": (
        "TYLCV (Tomato Yellow Leaf Curl Virus): "
        "daun menguning dan menggulung ke atas, tanaman kerdil."
    ),
    "Leaf Curl": "Leaf Curl: daun keriting dan menggulung.",
    "Yellow Virus": (
        "Virus kuning: daun menguning, pertumbuhan terhambat."
    ),
}


# =====================================================
# LOAD MODEL
# =====================================================

@st.cache_resource
def load():
    return Detector(
        os.path.dirname(os.path.abspath(__file__))
    )


det = load()


# =====================================================
# INPUT FOTO
# =====================================================

tab_cam, tab_up = st.tabs([
    "📷 Kamera",
    "🖼️ Unggah foto"
])

with tab_cam:
    shot = st.camera_input(
        "Arahkan kamera ke daun, lalu ambil foto"
    )

with tab_up:
    upl = st.file_uploader(
        "Pilih foto daun",
        type=["jpg", "jpeg", "png"]
    )


# =====================================================
# PROSES PREDIKSI
# =====================================================

f = shot or upl

if f:

    img = Image.open(f)

    # Memperbaiki orientasi foto
    disp = ImageOps.exif_transpose(img).copy()
    disp.thumbnail((800, 800))

    st.image(disp)

    # Analisis gambar
    with st.spinner("Menganalisis..."):
        r = det.predict(img)


    # =================================================
    # HASIL PREDIKSI DITERIMA
    # =================================================

    if r["accepted"]:

        tanaman, kondisi = r["label"].split(" - ", 1)

        # Satu kotak hasil prediksi
        with st.container(border=True):

            # Hasil prediksi dan keyakinan
            msg = (
                f"### {tanaman.upper()} — {kondisi.upper()}\n"
                f"Keyakinan {r['confidence'] * 100:.1f}%"
            )

            if kondisi == "Sehat":
                st.success(msg)
            else:
                st.error(msg)


            # =========================================
            # 3 TEBAKAN TERATAS
            # =========================================

            st.markdown("**3 Tebakan Teratas**")

            for nama, p in r["details"][0]["top3"]:

                col1, col2 = st.columns([4, 1])

                with col1:
                    st.write(nama)

                with col2:
                    st.write(f"**{p * 100:.1f}%**")

                st.progress(
                    min(max(p, 0.0), 1.0)
                )


            # =========================================
            # INFORMASI PENYAKIT
            # =========================================

            if kondisi in INFO:
                st.info(INFO[kondisi])


    # =================================================
    # HASIL PREDIKSI TIDAK DITERIMA
    # =================================================

    else:

        st.warning(
            "### Tidak dikenali\n"
            "Foto ini bukan daun cabai, tomat, atau kentang, "
            "atau terlalu tidak jelas. Coba foto lebih dekat "
            "dengan latar polos."
        )

        # Kotak tebakan teratas
        with st.container(border=True):

            st.markdown("**3 Tebakan Teratas**")

            for nama, p in r["details"][0]["top3"]:

                col1, col2 = st.columns([4, 1])

                with col1:
                    st.write(nama)

                with col2:
                    st.write(f"**{p * 100:.1f}%**")

                st.progress(
                    min(max(p, 0.0), 1.0)
                )
