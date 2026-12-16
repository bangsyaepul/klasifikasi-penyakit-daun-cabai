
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

/* BOX HASIL PREDIKSI */

.result-box {
    width: 100%;
    box-sizing: border-box;
    padding: 18px;
    border-radius: 12px;
    border: 2px solid;
    margin: 12px 0 16px 0;
    overflow-wrap: anywhere;
}

.result-box h3 {
    margin: 0 0 12px 0;
    font-size: clamp(17px, 4vw, 23px);
    line-height: 1.4;
    font-weight: 750;
}

.result-box p {
    margin: 0;
    font-size: clamp(14px, 3vw, 17px);
    line-height: 1.5;
    font-weight: 600;
}

.healthy-box {
    background-color: #A5D6A7;
    border-color: #1B5E20;
    color: #123D16;
}

.healthy-box h3,
.healthy-box p {
    color: #123D16 !important;
}

.disease-box {
    background-color: #EF9A9A;
    border-color: #B71C1C;
    color: #7F0000;
}

.disease-box h3,
.disease-box p {
    color: #7F0000 !important;
}


/* 3 TEBAKAN TERATAS */

.top3-container {
    width: 100%;
    box-sizing: border-box;
    margin-top: 12px;
}

.top3-item {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 10px;
    width: 100%;
    box-sizing: border-box;
    padding: 13px 14px;
    margin-bottom: 9px;
    border: 1px solid rgba(128,128,128,0.30);
    border-radius: 10px;
    background-color: rgba(128,128,128,0.06);
}

.top3-name {
    display: block;
    flex: 1 1 auto;
    min-width: 0;
    font-size: 14px;
    font-weight: 600;
    line-height: 1.4;
    overflow-wrap: anywhere;
    text-align: left;
}

.top3-percent {
    display: block;
    flex: 0 0 auto;
    min-width: 65px;
    font-size: 14px;
    font-weight: 750;
    text-align: right;
    white-space: nowrap;
}


/* RESPONSIVE HP */

@media screen and (max-width: 600px) {

    .result-box {
        padding: 14px;
    }

    .top3-item {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        justify-content: space-between !important;
        padding: 12px 10px;
        gap: 8px;
    }

    .top3-name {
        flex: 1 1 auto;
        min-width: 0;
        font-size: 13px;
    }

    .top3-percent {
        flex: 0 0 auto;
        min-width: 60px;
        font-size: 13px;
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

    if not isinstance(top3, (list, tuple)) or len(top3) == 0:
        st.info("Data tebakan belum tersedia.")
        return

    items_html = []

    for item in top3[:3]:

        try:

            if not isinstance(item, (list, tuple)) or len(item) != 2:
                continue

            nama, probabilitas = item

            nama = html.escape(format_label(nama))
            probabilitas = float(probabilitas)

            if not 0 <= probabilitas <= 1:
                continue

            persentase = probabilitas * 100

            items_html.append(
                f"""
                <div class="top3-item">
                    <div class="top3-name">
                        {nama}
                    </div>

                    <div class="top3-percent">
                        {persentase:.1f}%
                    </div>
                </div>
                """
            )

        except (ValueError, TypeError, IndexError):
            continue

    if not items_html:
        st.info("Data tebakan tidak valid.")
        return

    st.markdown(
        '<div class="top3-container">'
        + "".join(items_html)
        + '</div>',
        unsafe_allow_html=True
    )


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
# FUNGSI PROSES PREDIKSI
# =====================================================

def process_prediction(f):

    try:

        # Membaca gambar
        img = Image.open(f)

        # Memperbaiki orientasi gambar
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
            raise ValueError(
                "Format hasil prediksi tidak valid."
            )

        # Mengambil detail prediksi
        details = r.get("details")

        if not isinstance(details, (list, tuple)) or not details:
            raise ValueError(
                "Detail hasil prediksi tidak tersedia."
            )

        top3 = details[0].get("top3", [])

        # =================================================
        # PREDIKSI DITERIMA
        # =================================================

        if r.get("accepted", False):

            original_label = r.get("label")

            if not original_label:
                raise ValueError(
                    "Label prediksi tidak tersedia."
                )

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
                raise ValueError(
                    "Nilai confidence tidak valid."
                )

            # Menentukan warna box
            if kondisi == "SEHAT":

                warna_box = "healthy-box"

            else:

                warna_box = "disease-box"

            # Box hasil prediksi
            st.markdown(
                f"""
                <div class="result-box {warna_box}">
                    <h3>
                        {emoji} {html.escape(tanaman.upper())}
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
