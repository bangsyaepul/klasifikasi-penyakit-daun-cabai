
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
    page_title="Deteksi Penyakit Daun Cabai",
    page_icon="🌶️",
    layout="centered"
)

st.title("🌶️ Deteksi Penyakit Daun Cabai")

st.caption(
    "Foto satu daun dengan latar polos dan cahaya cukup "
    "untuk hasil terbaik."
)


# =====================================================
# CSS RESPONSIVE
# =====================================================

st.markdown(
    """
    <style>

    /* =========================================
       KOTAK HASIL PREDIKSI
    ========================================= */

    .result-box {
        width: 100%;
        box-sizing: border-box;
        padding: 18px;
        border-radius: 12px;
        border: 2px solid;
        margin-bottom: 15px;
    }

    .result-box h3 {
        margin: 0 0 12px 0;
        font-size: 22px;
        line-height: 1.4;
    }

    .result-box p {
        margin: 0;
        font-size: 16px;
        font-weight: 600;
    }

    /* Hijau untuk sehat */
    .healthy-box {
        background-color: #A5D6A7;
        border-color: #1B5E20;
        color: #123D16;
    }

    .healthy-box h3,
    .healthy-box p {
        color: #123D16 !important;
    }

    /* Merah untuk penyakit */
    .disease-box {
        background-color: #EF9A9A;
        border-color: #B71C1C;
        color: #7F0000;
    }

    .disease-box h3,
    .disease-box p {
        color: #7F0000 !important;
    }


    /* =========================================
       3 TEBAKAN TERATAS
    ========================================= */

    .top3-title {
        font-size: 16px;
        font-weight: 600;
        margin-top: 20px;
        margin-bottom: 22px;
    }

    .top3-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        width: 100%;
        gap: 12px;
        margin-bottom: 22px;
        box-sizing: border-box;
    }

    .top3-name {
        flex: 1 1 auto;
        min-width: 0;
        font-size: 16px;
        line-height: 1.5;
        overflow-wrap: anywhere;
    }

    .top3-percent {
        flex: 0 0 75px;
        width: 75px;
        text-align: right;
        white-space: nowrap;
        font-size: 16px;
        font-weight: 600;
        line-height: 1.5;
    }


    /* =========================================
       RESPONSIVE TABLET
    ========================================= */

    @media screen and (max-width: 768px) {

        .result-box {
            padding: 16px;
        }

        .top3-row {
            gap: 10px;
            margin-bottom: 20px;
        }

    }


    /* =========================================
       RESPONSIVE HANDPHONE
    ========================================= */

    @media screen and (max-width: 480px) {

        .result-box {
            padding: 15px;
            border-radius: 11px;
        }

        .result-box h3 {
            font-size: 19px;
        }

        .result-box p {
            font-size: 15px;
        }

        .top3-title {
            font-size: 15px;
            margin-bottom: 20px;
        }

        .top3-row {
            gap: 8px;
            margin-bottom: 19px;
        }

        .top3-name {
            font-size: 15px;
        }

        .top3-percent {
            flex-basis: 70px;
            width: 70px;
            font-size: 15px;
        }

    }

    </style>
    """,
    unsafe_allow_html=True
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
# EMOJI BERDASARKAN JENIS TANAMAN
# =====================================================

PLANT_EMOJI = {
    "CABAI": "🌶️",
    "TOMAT": "🍅",
    "KENTANG": "🥔"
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
# FUNGSI MENAMPILKAN 3 TEBAKAN TERATAS
# =====================================================

def tampilkan_top3(top3):

    st.markdown(
        '<div class="top3-title">3 Tebakan Teratas</div>',
        unsafe_allow_html=True
    )

    for nama, p in top3:

        nama_tampilan = LABEL_DISPLAY.get(
            nama,
            nama.upper()
        )

        st.markdown(
            f"""
            <div class="top3-row">

                <div class="top3-name">
                    {nama_tampilan}
                </div>

                <div class="top3-percent">
                    {p * 100:.1f}%
                </div>

            </div>
            """,
            unsafe_allow_html=True
        )


# =====================================================
# PILIH METODE INPUT FOTO
# =====================================================

mode = st.radio(
    "Pilih metode input foto:",
    ["🖼️ Unggah Foto", "📷 Kamera"],
    horizontal=True
)

f = None

if mode == "📷 Kamera":

    f = st.camera_input(
        "Arahkan kamera ke daun, lalu ambil foto",
        key="camera_photo"
    )

else:

    f = st.file_uploader(
        "Pilih foto daun",
        type=["jpg", "jpeg", "png"],
        key="uploaded_photo"
    )


# =====================================================
# PROSES PREDIKSI
# =====================================================

if f is not None:

    try:

        img = Image.open(f)

        # Memperbaiki orientasi gambar
        img = ImageOps.exif_transpose(img).copy()

        # Menampilkan foto
        disp = img.copy()
        disp.thumbnail((800, 800))

        st.image(
            disp,
            use_container_width=True
        )

        # Proses analisis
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

            tanaman, kondisi = display_label.split(
                " - ", 1
            )

            # Emoji tanaman
            emoji_tanaman = PLANT_EMOJI.get(
                tanaman.upper(),
                "🌿"
            )


            # =============================================
            # MENENTUKAN WARNA HASIL
            # =============================================

            if kondisi == "SEHAT":
                warna_box = "healthy-box"
            else:
                warna_box = "disease-box"


            # =============================================
            # KOTAK HASIL PREDIKSI
            # =============================================

            st.markdown(
                f"""
                <div class="result-box {warna_box}">

                    <h3>
                        {emoji_tanaman} {tanaman.upper()} — {kondisi}
                    </h3>

                    <p>
                        Keyakinan Model:
                        {r['confidence'] * 100:.1f}%
                    </p>

                </div>
                """,
                unsafe_allow_html=True
            )


            # =============================================
            # 3 TEBAKAN TERATAS
            # =============================================

            tampilkan_top3(top3)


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

            # Menampilkan 3 tebakan teratas
            tampilkan_top3(top3)


    except Exception as e:

        st.error(
            f"Terjadi kesalahan saat memproses gambar: {e}"
        )
