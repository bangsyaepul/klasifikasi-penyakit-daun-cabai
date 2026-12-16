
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
# CSS KOTAK HASIL DAN RESPONSIVE
# =====================================================

st.markdown(
    """
    <style>

    /* =============================================
       KOTAK HASIL PREDIKSI
    ============================================= */

    .result-box {
        padding: 18px;
        border-radius: 12px;
        border: 2px solid;
        margin-bottom: 15px;
        width: 100%;
        box-sizing: border-box;
    }

    .result-box h3 {
        margin: 0 0 12px 0;
        font-size: 22px;
        line-height: 1.4;
    }

    .result-box .confidence {
        margin: 0;
        font-size: 16px;
        font-weight: 600;
    }


    /* =============================================
       WARNA HASIL SEHAT
    ============================================= */

    .healthy-box {
        background-color: #A5D6A7;
        border-color: #1B5E20;
        color: #123D16;
    }

    .healthy-box h3,
    .healthy-box .confidence {
        color: #123D16 !important;
    }


    /* =============================================
       WARNA HASIL PENYAKIT
    ============================================= */

    .disease-box {
        background-color: #EF9A9A;
        border-color: #B71C1C;
        color: #7F0000;
    }

    .disease-box h3,
    .disease-box .confidence {
        color: #7F0000 !important;
    }


    /* =============================================
       JUDUL 3 TEBAKAN TERATAS
    ============================================= */

    .prediction-title {
        font-size: 16px;
        font-weight: 600;
        margin-top: 20px;
        margin-bottom: 20px;
    }


    /* =============================================
       BARIS PERSENTASE RESPONSIVE
    ============================================= */

    .prediction-row {
        display: flex;
        flex-direction: row;
        align-items: center;
        justify-content: space-between;

        width: 100%;
        gap: 12px;
        box-sizing: border-box;

        margin-bottom: 20px;
    }

    /* Nama kelas di sebelah kiri */
    .prediction-name {
        flex: 1;
        min-width: 0;

        font-size: 16px;
        line-height: 1.5;

        overflow-wrap: anywhere;
        word-break: normal;
    }

    /* Persentase di sebelah kanan */
    .prediction-percent {
        flex: 0 0 75px;
        width: 75px;
        min-width: 75px;

        text-align: right;
        white-space: nowrap;

        font-size: 16px;
        font-weight: 600;
        line-height: 1.5;
    }


    /* =============================================
       PENYESUAIAN LAYAR HP
    ============================================= */

    @media screen and (max-width: 480px) {

        .result-box {
            padding: 15px;
        }

        .result-box h3 {
            font-size: 19px;
        }

        .result-box .confidence {
            font-size: 15px;
        }

        .prediction-title {
            font-size: 15px;
        }

        .prediction-row {
            gap: 8px;
            margin-bottom: 18px;
        }

        .prediction-name {
            font-size: 15px;
        }

        .prediction-percent {
            flex-basis: 70px;
            width: 70px;
            min-width: 70px;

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

        st.image(disp)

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

            tanaman, kondisi = display_label.split(" - ", 1)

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

                    <div class="confidence">
                        Keyakinan Model:
                        {r['confidence'] * 100:.1f}%
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )


            # =============================================
            # 3 TEBAKAN TERATAS
            # =============================================

            st.markdown(
                '<div class="prediction-title">'
                '3 Tebakan Teratas'
                '</div>',
                unsafe_allow_html=True
            )

            for nama, p in top3:

                # Mengubah nama sesuai label dataset
                nama_tampilan = LABEL_DISPLAY.get(
                    nama,
                    nama.upper()
                )

                # Nama dan persentase dalam satu baris
                st.markdown(
                    f"""
                    <div class="prediction-row">

                        <div class="prediction-name">
                            {nama_tampilan}
                        </div>

                        <div class="prediction-percent">
                            {p * 100:.1f}%
                        </div>

                    </div>
                    """,
                    unsafe_allow_html=True
                )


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
            # 3 TEBAKAN TERATAS
            # =============================================

            with st.container(border=True):

                st.markdown("**3 Tebakan Teratas**")

                for nama, p in top3:

                    nama_tampilan = LABEL_DISPLAY.get(
                        nama,
                        nama.upper()
                    )

                    st.markdown(
                        f"""
                        <div class="prediction-row">

                            <div class="prediction-name">
                                {nama_tampilan}
                            </div>

                            <div class="prediction-percent">
                                {p * 100:.1f}%
                            </div>

                        </div>
                        """,
                        unsafe_allow_html=True
                    )


    except Exception as e:

        st.error(
            f"Terjadi kesalahan saat memproses gambar: {e}"
        )
