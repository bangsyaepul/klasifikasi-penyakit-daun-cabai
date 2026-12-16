
import os
import html
import streamlit as st
from PIL import Image, ImageOps
from predict import Detector


# =====================================================
# KONFIGURASI HALAMAN
# =====================================================

st.set_page_config(
    page_title="Deteksi Penyakit Daun Cabai",
    page_icon="🌶️",
    layout="centered",
    initial_sidebar_state="collapsed"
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
.result-box {
    width: 100%;
    box-sizing: border-box;
    padding: clamp(14px, 3vw, 22px);
    border-radius: 14px;
    border: 2px solid;
    margin: 12px 0 16px 0;
    overflow-wrap: anywhere;
}

.result-box h3 {
    margin: 0 0 12px 0;
    font-size: clamp(18px, 4vw, 24px);
    line-height: 1.4;
    font-weight: 750;
    overflow-wrap: anywhere;
}

.result-box p {
    margin: 0;
    font-size: clamp(14px, 3vw, 17px);
    line-height: 1.5;
    font-weight: 600;
}

/* Kondisi sehat */
.healthy-box {
    background-color: #A5D6A7;
    border-color: #1B5E20;
    color: #123D16;
}

/* Kondisi penyakit */
.disease-box {
    background-color: #EF9A9A;
    border-color: #B71C1C;
    color: #7F0000;
}

/* Memastikan warna teks */
.healthy-box h3,
.healthy-box p {
    color: #123D16 !important;
}

.disease-box h3,
.disease-box p {
    color: #7F0000 !important;
}

/* Container tebakan */
.prediction-list {
    width: 100%;
    box-sizing: border-box;
}

.prediction-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    width: 100%;
    box-sizing: border-box;
    padding: 12px 14px;
    margin-bottom: 9px;
    border: 1px solid rgba(128,128,128,0.35);
    border-radius: 10px;
    background: rgba(128,128,128,0.06);
}

.prediction-name {
    flex: 1;
    min-width: 0;
    font-size: clamp(13px, 3vw, 15px);
    font-weight: 600;
    overflow-wrap: anywhere;
    line-height: 1.4;
}

.prediction-percent {
    flex-shrink: 0;
    font-size: clamp(13px, 3vw, 15px);
    font-weight: 750;
    white-space: nowrap;
}

/* Progress bar */
.prediction-bar {
    width: 100%;
    height: 7px;
    margin-top: 7px;
    background: rgba(128,128,128,0.2);
    border-radius: 20px;
    overflow: hidden;
}

.prediction-fill {
    height: 100%;
    border-radius: 20px;
    background: #2196F3;
}

/* Gambar responsif */
[data-testid="stImage"] img {
    max-width: 100%;
    height: auto;
    object-fit: contain;
    border-radius: 12px;
}

/* Penyesuaian HP */
@media (max-width: 480px) {

    .result-box {
        padding: 14px;
        border-radius: 11px;
    }

    .prediction-item {
        padding: 10px;
        gap: 8px;
    }

}

</style>
""", unsafe_allow_html=True)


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
# FUNGSI MENAMPILKAN 3 TEBAKAN TERATAS
# =====================================================

def show_top3(top3):

    st.markdown("**3 Tebakan Teratas**")

    if not isinstance(top3, (list, tuple)) or len(top3) == 0:
        st.info("Data tebakan belum tersedia.")
        return

    st.markdown('<div class="prediction-list">', unsafe_allow_html=True)

    for item in top3[:3]:

        try:
            nama, probabilitas = item

            nama = format_label(nama)
            probabilitas = float(probabilitas)

            if not 0 <= probabilitas <= 1:
                raise ValueError("Probabilitas di luar rentang.")

            persentase = probabilitas * 100

            nama_aman = html.escape(nama)

            st.markdown(
                f"""
                <div class="prediction-item">
                    <div class="prediction-name">
                        {nama_aman}
                    </div>
                    <div class="prediction-percent">
                        {persentase:.1f}%
                    </div>
                </div>

                <div class="prediction-bar">
                    <div class="prediction-fill"
                         style="width: {persentase:.2f}%;">
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        except (ValueError, TypeError, IndexError):
            st.warning("Salah satu data prediksi tidak valid.")

    st.markdown('</div>', unsafe_allow_html=True)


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

        # Menampilkan gambar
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

        if "details" not in r or not r["details"]:
            raise ValueError("Detail prediksi tidak tersedia.")

        top3 = r["details"][0].get("top3", [])

        # =================================================
        # PREDIKSI DITERIMA
        # =================================================

        if r.get("accepted", False):

            original_label = r["label"]

            display_label = format_label(original_label)

            if " - " not in display_label:
                raise ValueError("Format label tidak sesuai.")

            tanaman, kondisi = display_label.split(" - ", 1)

            emoji_tanaman = PLANT_EMOJI.get(
                tanaman.upper(),
                "🌿"
            )

            # Menentukan warna box
            if kondisi == "SEHAT":
                warna_box = "healthy-box"
            else:
                warna_box = "disease-box"

            # Validasi confidence
            confidence = float(r["confidence"])

            if not 0 <= confidence <= 1:
                raise ValueError("Nilai confidence tidak valid.")

            # Box hasil prediksi
            st.markdown(
                f"""
                <div class="result-box {warna_box}">
                    <h3>
                        {emoji_tanaman}
                        {html.escape(tanaman.upper())}
                        — {html.escape(kondisi)}
                    </h3>

                    <p>
                        Keyakinan Model:
                        {confidence * 100:.1f}%
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.divider()

            # Tiga tebakan teratas
            show_top3(top3)

            # Informasi penyakit
            if kondisi in INFO:

                st.divider()

                st.markdown("**Informasi Penyakit**")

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
