
import os
import io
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

/* =========================================
   BOX 3 TEBAKAN TERATAS
========================================= */

.top3-list {
    width: 100%;
    box-sizing: border-box;
}

.top3-row {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    justify-content: space-between !important;

    width: 100% !important;
    box-sizing: border-box;

    gap: 8px;
    padding: 13px 12px;
    margin-bottom: 9px;

    border: 1px solid rgba(128,128,128,0.30);
    border-radius: 10px;
    background: rgba(128,128,128,0.06);
}

.top3-name {
    flex: 1 1 0% !important;
    min-width: 0 !important;

    font-size: 14px;
    font-weight: 600;
    line-height: 1.4;

    text-align: left;
    overflow-wrap: anywhere;
}

.top3-percent {
    flex: 0 0 65px !important;
    width: 65px !important;
    min-width: 65px !important;

    font-size: 14px;
    font-weight: 750;

    text-align: right;
    white-space: nowrap;
}

/* =========================================
   RESPONSIVE HP
========================================= */

@media screen and (max-width: 600px) {

    .top3-row {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        justify-content: space-between !important;

        width: 100% !important;
        padding: 12px 10px;
        gap: 6px;
    }

    .top3-name {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        font-size: 13px !important;
    }

    .top3-percent {
        flex: 0 0 60px !important;
        width: 60px !important;
        min-width: 60px !important;
        font-size: 13px !important;
    }

}

/* =========================================
   GAMBAR RESPONSIVE
========================================= */

[data-testid="stImage"] img {
    width: 100%;
    height: auto;
    border-radius: 12px;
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
# LOAD MODEL
# =====================================================

@st.cache_resource
def load_model():

    root = os.path.dirname(os.path.abspath(__file__))

    return Detector(root)


# =====================================================
# BOX HASIL PREDIKSI
# =====================================================

def show_result(label, confidence):

    display_label = format_label(label)

    if " - " not in display_label:
        raise ValueError(
            f"Format label tidak dikenali: {display_label}"
        )

    tanaman, kondisi = display_label.split(" - ", 1)

    emoji = PLANT_EMOJI.get(
        tanaman.upper(),
        "🌿"
    )

    confidence = float(confidence)

    if not 0 <= confidence <= 1:
        raise ValueError("Nilai confidence tidak valid.")

    pesan = (
        f"**{emoji} {tanaman.upper()} — {kondisi}**\n\n"
        f"Keyakinan Model: {confidence * 100:.1f}%"
    )

    if kondisi == "SEHAT":
        st.success(pesan)
    else:
        st.error(pesan)

    return kondisi


# =====================================================
# 3 TEBAKAN TERATAS
# =====================================================

def show_top3(top3):

    st.markdown("### 3 Tebakan Teratas")

    if not isinstance(top3, (list, tuple)) or len(top3) == 0:
        st.info("Data tebakan tidak tersedia.")
        return

    rows = []

    for item in top3[:3]:

        try:

            # Format dari predict.py:
            # ("Cabai - Yellow Virus", 1.0)

            nama, probabilitas = item

            nama = format_label(nama)
            probabilitas = float(probabilitas)

            if not 0 <= probabilitas <= 1:
                continue

            persentase = probabilitas * 100

            rows.append(
                f"""
                <div class="top3-row">
                    <div class="top3-name">
                        {html.escape(nama)}
                    </div>
                    <div class="top3-percent">
                        {persentase:.1f}%
                    </div>
                </div>
                """
            )

        except (ValueError, TypeError, IndexError):
            continue

    if not rows:
        st.info("Data tebakan tidak valid.")
        return

    # Render seluruh daftar dalam satu elemen HTML
    st.markdown(
        '<div class="top3-list">'
        + "".join(rows)
        + '</div>',
        unsafe_allow_html=True
    )


# =====================================================
# PROSES GAMBAR DAN PREDIKSI
# =====================================================

def process_prediction(uploaded_file):

    try:

        # Membaca gambar
        image_bytes = uploaded_file.getvalue()

        if not image_bytes:
            st.error("File gambar kosong.")
            return

        img = Image.open(
            io.BytesIO(image_bytes)
        )

        img = ImageOps.exif_transpose(img).convert("RGB")

        # Menampilkan gambar
        disp = img.copy()
        disp.thumbnail((800, 800))

        st.image(
            disp,
            use_container_width=True
        )

        # Memuat model
        det = load_model()

        # Prediksi
        with st.spinner("Menganalisis gambar..."):
            result = det.predict(img)

        if not isinstance(result, dict):
            raise ValueError("Hasil model tidak valid.")

        # =================================================
        # MEMBACA STRUKTUR predict.py
        # =================================================

        accepted = result.get("accepted", False)

        details = result.get("details", [])

        if not isinstance(details, (list, tuple)) or len(details) == 0:
            raise ValueError("Detail prediksi tidak tersedia.")

        detail = details[0]

        if not isinstance(detail, dict):
            raise ValueError("Format detail prediksi tidak valid.")

        # PENTING:
        # top3 berada di dalam details[0], bukan result langsung.

        top3 = detail.get("top3", [])

        # =================================================
        # PREDIKSI DITERIMA
        # =================================================

        if accepted:

            label = result.get("label")
            confidence = result.get("confidence")

            if not label:
                raise ValueError("Label prediksi tidak ditemukan.")

            # Box hasil prediksi
            kondisi = show_result(
                label,
                confidence
            )

            st.divider()

            # Tiga tebakan teratas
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

            st.divider()

            show_top3(top3)

    except Exception as e:

        st.error(
            f"Terjadi kesalahan saat memproses gambar: {e}"
        )


# =====================================================
# TAB INPUT FOTO
# =====================================================

tab_upload, tab_camera = st.tabs(
    ["🖼️ Unggah Foto", "📷 Kamera"]
)


# =====================================================
# TAB UNGGAH FOTO
# =====================================================

with tab_upload:

    st.markdown("### Unggah Foto Daun")

    uploaded_file = st.file_uploader(
        "Pilih foto daun cabai, tomat, atau kentang",
        type=["jpg", "jpeg", "png"],
        key="uploaded_photo"
    )

    if st.button(
        "🔍 Analisis Foto",
        key="analyze_upload",
        use_container_width=True,
        disabled=uploaded_file is None
    ):

        process_prediction(uploaded_file)


# =====================================================
# TAB KAMERA
# =====================================================

with tab_camera:

    st.markdown("### Ambil Foto Daun")

    camera_file = st.camera_input(
        "Arahkan kamera ke daun, lalu ambil foto",
        key="camera_photo"
    )

    if st.button(
        "🔍 Analisis Foto Kamera",
        key="analyze_camera",
        use_container_width=True,
        disabled=camera_file is None
    ):

        process_prediction(camera_file)
