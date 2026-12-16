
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
# CSS KOTAK HASIL PREDIKSI
# =====================================================

st.markdown(
    """
    <style>
    .result-box {
        padding: 18px;
        border-radius: 12px;
        border: 2px solid;
        margin-bottom: 15px;
    }

    .result-box h3 {
        margin: 0 0 12px 0;
        font-size: 22px;
    }

    .result-box .confidence {
        margin: 0;
        font-size: 16px;
        font-weight: 600;
    }

    .healthy-box {
        background-color: #A5D6A7;
        border-color: #1B5E20;
        color: #123D16;
    }

    .healthy-box h3,
    .healthy-box .confidence {
        color: #123D16 !important;
    }

    .disease-box {
        background-color: #EF9A9A;
        border-color: #B71C1C;
        color: #7F0000;
    }

    .disease-box h3,
    .disease-box .confidence {
        color: #7F0000 !important;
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
        "Arahkan kamera ke daun, lalu ambil foto",
        key="camera_photo"
    )

    proses_kamera = st.button(
        "🔍 Analisis Foto",
        key="proses_kamera",
        disabled=shot is None,
        use_container_width=True
    )


with tab_up:

    upl = st.file_uploader(
        "Pilih foto daun",
        type=["jpg", "jpeg", "png"],
        key="uploaded_photo"
    )

    proses_upload = st.button(
        "🔍 Analisis Foto",
        key="proses_upload",
        disabled=upl is None,
        use_container_width=True
    )


# =====================================================
# MENENTUKAN FOTO YANG AKAN DIANALISIS
# =====================================================

f = None

if proses_kamera:
    f = shot

elif proses_upload:
    f = upl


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

            # Emoji sesuai jenis tanaman
            emoji_tanaman = PLANT_EMOJI.get(
                tanaman.upper(),
                "🌿"
            )


            # =============================================
            # MENENTUKAN WARNA HASIL PREDIKSI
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
                        Keyakinan Model: {r['confidence'] * 100:.1f}%
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )


            # =============================================
            # 3 TEBAKAN TERATAS
            # =============================================

            # Tidak menggunakan st.divider() di sini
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


            # =============================================
            # INFORMASI PENYAKIT
            # =============================================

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
            # 3 TEBAKAN TERATAS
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

    except Exception as e:

        st.error(
            f"Terjadi kesalahan saat memproses gambar: {e}"
        )
