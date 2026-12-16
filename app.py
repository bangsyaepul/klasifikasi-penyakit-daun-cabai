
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

st.markdown("""
<style>

/* Box hasil prediksi */
.prediction-box {
    width: 100%;
    box-sizing: border-box;
    padding: 18px;
    border-radius: 12px;
    margin: 12px 0;
    overflow-wrap: anywhere;
}

.prediction-box.healthy {
    background-color: #A5D6A7;
    border: 2px solid #1B5E20;
    color: #123D16;
}

.prediction-box.disease {
    background-color: #EF9A9A;
    border: 2px solid #B71C1C;
    color: #7F0000;
}

.prediction-box h3 {
    font-size: clamp(17px, 4vw, 23px);
    line-height: 1.4;
    margin: 0 0 10px 0;
    overflow-wrap: anywhere;
}

.prediction-box p {
    font-size: clamp(14px, 3vw, 17px);
    margin: 0;
    font-weight: 600;
}

.prediction-box.healthy h3,
.prediction-box.healthy p {
    color: #123D16 !important;
}

.prediction-box.disease h3,
.prediction-box.disease p {
    color: #7F0000 !important;
}

/* Daftar tebakan */
.top-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 12px;
    margin-bottom: 8px;
    border: 1px solid rgba(128,128,128,0.35);
    border-radius: 9px;
    box-sizing: border-box;
}

.top-name {
    flex: 1;
    min-width: 0;
    font-size: 14px;
    font-weight: 600;
    overflow-wrap: anywhere;
}

.top-percent {
    flex-shrink: 0;
    font-size: 14px;
    font-weight: 750;
    white-space: nowrap;
}

@media(max-width:480px) {
    .prediction-box {
        padding: 14px;
    }

    .top-item {
        padding: 10px;
    }
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# LABEL DATASET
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
# EMOJI TANAMAN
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
# FUNGSI FORMAT LABEL
# =====================================================

def format_label(label):
    label = str(label)

    return LABEL_DISPLAY.get(
        label,
        label.upper()
    )


# =====================================================
# FUNGSI 3 TEBAKAN TERATAS
# =====================================================

def show_top3(top3):

    st.markdown("### 3 Tebakan Teratas")

    if not isinstance(top3, (list, tuple)) or not top3:
        st.info("Data tebakan belum tersedia.")
        return

    for item in top3[:3]:

        try:
            nama, probabilitas = item

            nama = format_label(nama)
            probabilitas = float(probabilitas)

            if not 0 <= probabilitas <= 1:
                continue

            col1, col2 = st.columns([4, 1])

            with col1:
                st.markdown(
                    f"**{nama}**"
                )

            with col2:
                st.markdown(
                    f"**{probabilitas * 100:.1f}%**"
                )

        except (ValueError, TypeError, IndexError):
            st.warning("Data tebakan tidak valid.")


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

        img = ImageOps.exif_transpose(img).copy()

        disp = img.copy()
        disp.thumbnail((800, 800))

        st.image(
            disp,
            use_container_width=True
        )

        # Analisis gambar
        with st.spinner("Menganalisis gambar..."):
            r = det.predict(img)

        if not isinstance(r, dict):
            raise ValueError("Format hasil prediksi tidak valid.")

        details = r.get("details")

        if not isinstance(details, (list, tuple)) or not details:
            raise ValueError("Detail hasil prediksi tidak tersedia.")

        top3 = details[0].get("top3", [])

        # =================================================
        # PREDIKSI DITERIMA
        # =================================================

        if r.get("accepted", False):

            original_label = r.get("label")

            if not original_label:
                raise ValueError("Label prediksi tidak tersedia.")

            display_label = format_label(original_label)

            if " - " not in display_label:
                raise ValueError(
                    f"Format label tidak sesuai: {display_label}"
                )

            tanaman, kondisi = display_label.split(" - ", 1)

            emoji = PLANT_EMOJI.get(
                tanaman.upper(),
                "🌿"
            )

            confidence = float(r.get("confidence", 0))

            if not 0 <= confidence <= 1:
                raise ValueError("Nilai confidence tidak valid.")

            warna = (
                "healthy"
                if kondisi == "SEHAT"
                else "disease"
            )

            # Box hasil prediksi
            st.markdown(
                f"""
                <div class="prediction-box {warna}">
                    <h3>
                        {emoji} {tanaman.upper()} — {kondisi}
                    </h3>
                    <p>
                        Keyakinan Model: {confidence * 100:.1f}%
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.divider()

            # 3 tebakan teratas
            show_top3(top3)

            # Informasi penyakit
            if kondisi in INFO:

                st.divider()

                st.markdown("### Informasi Penyakit")

                st.write(INFO[kondisi])

        # =================================================
        # PREDIKSI DITOLAK
        # =================================================

        else:

            st.warning(
                "### Tidak Dikenali\n\n"
                "Foto ini bukan daun cabai, tomat, atau kentang, "
                "atau gambar terlalu tidak jelas. "
                "Coba foto lebih dekat dengan latar polos."
            )

            with st.container(border=True):
                show_top3(top3)

    except Exception as e:

        st.error(
            f"Terjadi kesalahan saat memproses gambar: {e}"
        )
