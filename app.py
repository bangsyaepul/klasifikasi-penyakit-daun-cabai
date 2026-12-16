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

/* BOX HASIL PREDIKSI */

[data-testid="stAlert"] {
    width: 100%;
    box-sizing: border-box;
    overflow-wrap: anywhere;
}

[data-testid="stAlert"] p {
    line-height: 1.5;
    font-size: clamp(14px, 3vw, 17px);
}


/* GAMBAR */

[data-testid="stImage"] img {
    width: 100%;
    height: auto;
    border-radius: 12px;
}


/* RESPONSIVE HP */

@media screen and (max-width: 600px) {

    [data-testid="stAlert"] {
        padding: 12px;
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
# FORMAT LABEL
# =====================================================

def format_label(label):

    label = str(label)

    return LABEL_DISPLAY.get(
        label,
        label.upper()
    )


# =====================================================
# FORMAT PERSENTASE (presisi menyesuaikan besarnya nilai)
# =====================================================

def fmt_pct(p):

    pct = float(p) * 100

    if pct <= 0:
        return "0%"

    if pct < 0.01:
        return "<0.01%"

    if pct < 1:
        return f"{pct:.2f}%"

    if pct < 99.95:
        return f"{pct:.1f}%"

    if pct < 99.995:
        return f"{pct:.2f}%"

    if pct < 100:
        return ">99.99%"

    return "100%"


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
        f"Keyakinan Model: {fmt_pct(confidence)}"
    )

    if kondisi == "SEHAT":
        st.success(pesan)
    else:
        st.error(pesan)

    return kondisi


# =====================================================
# 3 TEBAKAN TERATAS
# =====================================================

def render_row(nama, teks_persen):

    # Satu baris HTML. PENTING: tanpa baris kosong dan tanpa indentasi
    # di dalam string, kalau tidak Markdown menganggapnya blok kode.
    row_html = (
        '<div style="display:flex;flex-direction:row;flex-wrap:nowrap;'
        'align-items:center;justify-content:space-between;width:100%;'
        'box-sizing:border-box;padding:12px 10px;margin-bottom:8px;gap:8px;'
        'border:1px solid rgba(128,128,128,0.35);border-radius:10px;'
        'background:rgba(128,128,128,0.06);">'
        '<span style="flex:1 1 0%;min-width:0;text-align:left;font-size:14px;'
        'font-weight:600;line-height:1.4;overflow-wrap:anywhere;">'
        f'{nama}</span>'
        '<span style="flex:0 0 76px;width:76px;text-align:right;'
        'white-space:nowrap;font-size:14px;font-weight:700;">'
        f'{html.escape(teks_persen)}</span>'
        '</div>'
    )

    st.markdown(
        row_html,
        unsafe_allow_html=True
    )


def show_top3(top3):

    st.markdown("### Tebakan Teratas")

    if not isinstance(top3, (list, tuple)) or len(top3) == 0:
        st.info("Data tebakan tidak tersedia.")
        return

    baris = []

    for item in top3[:3]:

        try:

            if not isinstance(item, (list, tuple)) or len(item) != 2:
                continue

            nama, probabilitas = item

            nama = html.escape(format_label(nama))
            probabilitas = float(probabilitas)

            if not 0 <= probabilitas <= 1:
                continue

            baris.append((nama, probabilitas))

        except (ValueError, TypeError, IndexError):

            continue

    if not baris:
        st.info("Data tebakan tidak valid.")
        return

    for nama, probabilitas in baris:
        render_row(nama, fmt_pct(probabilitas))

    # Sisa probabilitas dari kelas di luar 3 teratas, agar total = 100%
    sisa = 1.0 - sum(p for _, p in baris)

    if sisa >= 0.0001:
        render_row("Kelas lainnya", fmt_pct(sisa))


# =====================================================
# PROSES PREDIKSI
# =====================================================

def process_prediction(uploaded_file):

    try:

        # Membaca file gambar
        image_bytes = uploaded_file.getvalue()

        if not image_bytes:
            st.error("File gambar kosong.")
            return

        img = Image.open(
            io.BytesIO(image_bytes)
        )

        # Memperbaiki orientasi gambar
        img = ImageOps.exif_transpose(img).convert("RGB")

        # Menampilkan gambar
        disp = img.copy()
        disp.thumbnail((800, 800))

        st.image(
            disp,
            use_container_width=True
        )

        # Memuat model
        detector = load_model()

        # Analisis gambar
        with st.spinner("Menganalisis gambar..."):
            result = detector.predict(img)

        if not isinstance(result, dict):
            raise ValueError("Hasil prediksi tidak valid.")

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

        # top3 berada di details[0]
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

           

            # 3 tebakan teratas
            show_top3(top3)

            # Informasi penyakit
            if kondisi in INFO:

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

    # Hasil langsung ditampilkan begitu foto dipilih (tanpa tombol)
    if uploaded_file is not None:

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

    # Hasil langsung ditampilkan begitu foto diambil (tanpa tombol)
    if camera_file is not None:

        process_prediction(camera_file)
