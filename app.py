
# app.py - Deteksi Penyakit Daun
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
    page_icon="🌿",
    layout="centered"
)

st.title("🌿 Deteksi Daun Cabai, Tomat, dan Kentang")

st.caption(
    "Foto satu daun dengan latar polos dan cahaya cukup "
    "untuk hasil terbaik."
)


# =====================================================
# PENYESUAIAN LABEL DATASET
# =====================================================

LABEL_DISPLAY = {
    "Cabai - Leaf Curl": "Cabai - LEAFCURL",
    "Cabai - Sehat": "Cabai - SEHAT",
    "Cabai - Yellow Virus": "Cabai - YELLOWWISS",
    "Kentang - Sehat": "Kentang - SEHAT",
    "Tomat - Sehat": "Tomat - SEHAT",
    "Tomat - TYLCV": "Tomat - TYLCV"
}


# =====================================================
# INFORMASI PENYAKIT
# =====================================================

INFO = {
    "LEAFCURL": (
        "Penyakit Leaf Curl menyebabkan daun keriting "
        "dan menggulung."
    ),

    "YELLOWWISS": (
        "Virus kuning menyebabkan daun menguning "
        "dan pertumbuhan tanaman terhambat."
    ),

    "TYLCV": (
        "TYLCV (Tomato Yellow Leaf Curl Virus): "
        "daun menguning dan menggulung ke atas, "
        "serta tanaman dapat menjadi kerdil."
    )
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

    # Memperbaiki orientasi gambar
    disp = ImageOps.exif_transpose(img).copy()
    disp.thumbnail((800, 800))

    st.image(disp)

    # Analisis gambar
    with st.spinner("Menganalisis gambar..."):
        r = det.predict(img)

    # Mengambil 3 tebakan teratas
    top3 = r["details"][0]["top3"]


    # =================================================
    # HASIL PREDIKSI DITERIMA
    # =================================================

    if r["accepted"]:

        # Label asli dari model
        original_label = r["label"]

        # Label tampilan sesuai dataset
        display_label = LABEL_DISPLAY.get(
            original_label,
            original_label.upper()
        )

        tanaman, kondisi = display_label.split(" - ", 1)


        # =============================================
        # MENENTUKAN WARNA KOTAK
        # =============================================

        if kondisi == "SEHAT":

            warna_bg = "#DCFCE7"
            warna_border = "#16A34A"
            warna_text = "#166534"

        else:

            warna_bg = "#FEE2E2"
            warna_border = "#DC2626"
            warna_text = "#991B1B"


        # =============================================
        # KOTAK HASIL PREDIKSI
        # =============================================

        with st.container(border=True):

            st.markdown(
                f"""
                <div style="
                    background-color: {warna_bg};
                    border: 2px solid {warna_border};
                    border-radius: 12px;
                    padding: 16px;
                    margin-bottom: 12px;
                ">
                    <div style="
                        color: {warna_text};
                        font-size: 21px;
                        font-weight: 700;
                        line-height: 1.5;
                    ">
                        🌿 {tanaman.upper()} — {kondisi}
                    </div>

                    <div style="
                        color: {warna_text};
                        font-size: 18px;
                        font-weight: 700;
                        margin-top: 8px;
                    ">
                        Keyakinan Model:
                        {r['confidence'] * 100:.1f}%
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.divider()


            # =========================================
            # 3 TEBAKAN TERATAS
            # =========================================

            st.markdown("**3 Tebakan Teratas**")

            for nama, p in top3:

                nama_tampilan = LABEL_DISPLAY.get(
                    nama,
                    nama.upper()
                )

                col1, col2 = st.columns([3, 1])

                with col1:
                    st.write(nama_tampilan)

                with col2:
                    st.markdown(
                        f"""
                        <div style="
                            text-align: right;
                            font-weight: 600;
                        ">
                            {p * 100:.1f}%
                        </div>
                        """,
                        unsafe_allow_html=True
                    )


            # =========================================
            # INFORMASI PENYAKIT
            # =========================================

            if kondisi in INFO:

                st.divider()

                st.markdown("**Informasi Penyakit**")

                st.write(INFO[kondisi])


    # =================================================
    # HASIL PREDIKSI DITOLAK
    # =================================================

    else:

        st.warning(
            "### Tidak Dikenali\n"
            "Foto ini bukan daun cabai, tomat, atau kentang, "
            "atau gambar terlalu tidak jelas. "
            "Coba foto lebih dekat dengan latar polos."
        )

        # =============================================
        # KOTAK 3 TEBAKAN TERATAS
        # =============================================

        with st.container(border=True):

            st.markdown("**3 Tebakan Teratas**")

            for nama, p in top3:

                nama_tampilan = LABEL_DISPLAY.get(
                    nama,
                    nama.upper()
                )

                col1, col2 = st.columns([3, 1])

                with col1:
                    st.write(nama_tampilan)

                with col2:
                    st.markdown(
                        f"""
                        <div style="
                            text-align: right;
                            font-weight: 600;
                        ">
                            {p * 100:.1f}%
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
