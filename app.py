import os

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image, ImageOps
from tensorflow import keras

# ---------------------------------------------------------------
# Konfigurasi (harus sama dengan notebook pelatihan)
# ---------------------------------------------------------------
MODEL_PATH = "MobileNetV2.keras"
IMG_SIZE = (224, 224)
CLASS_NAMES = ["Daunsehat", "Leafcurl", "yelowwiss"]  # urutan alfabet, sama seperti notebook

INFO = {
    "Daunsehat": {
        "nama": "Daun Sehat",
        "ikon": "🟢",
        "deskripsi": "Daun tampak normal, tidak terdeteksi gejala penyakit.",
        "saran": "Pertahankan perawatan rutin: penyiraman teratur, pemupukan seimbang, dan pemantauan berkala.",
    },
    "Leafcurl": {
        "nama": "Keriting Daun (Leaf Curl)",
        "ikon": "🟠",
        "deskripsi": "Daun menggulung/keriting dan mengecil, umumnya terkait infeksi virus yang disebarkan kutu kebul atau thrips.",
        "saran": "Cabut dan musnahkan tanaman terinfeksi, kendalikan vektor (kutu kebul/thrips), dan gunakan bibit sehat. Konsultasikan dosis pestisida dengan penyuluh pertanian setempat.",
    },
    "yelowwiss": {
        "nama": "Penyakit Kuning (Yellow Virus)",
        "ikon": "🟡",
        "deskripsi": "Daun menguning dan pertumbuhan tanaman terhambat, umumnya terkait virus kuning yang ditularkan kutu kebul.",
        "saran": "Pisahkan tanaman terinfeksi, kendalikan kutu kebul (mulsa perak, perangkap kuning), dan gunakan varietas toleran. Konsultasikan penanganan dengan penyuluh pertanian setempat.",
    },
}

st.set_page_config(page_title="Deteksi Penyakit Daun Cabai", page_icon="🌶️", layout="centered")


# ---------------------------------------------------------------
# Model
# ---------------------------------------------------------------
@st.cache_resource(show_spinner="Memuat model...")
def load_model():
    return keras.models.load_model(MODEL_PATH)


def predict(model, img: Image.Image):
    """Mengembalikan vektor probabilitas 3 kelas.
    Normalisasi piksel sudah ada di dalam model (lapisan Rescaling),
    jadi cukup resize dan beri nilai 0-255."""
    arr = np.array(img.resize(IMG_SIZE), dtype="float32")
    return model.predict(arr[None], verbose=0)[0]


# ---------------------------------------------------------------
# Antarmuka
# ---------------------------------------------------------------
st.title("🌶️ Deteksi Penyakit Daun Cabai")
st.caption("Klasifikasi citra daun cabai dengan MobileNetV2 (transfer learning).")

if not os.path.exists(MODEL_PATH):
    st.error(f"File model '{MODEL_PATH}' tidak ditemukan. Pastikan file berada satu folder dengan app.py.")
    st.stop()

model = load_model()

with st.sidebar:
    st.header("Pengaturan")
    threshold = st.slider("Ambang keyakinan", 0.30, 0.95, 0.60, 0.05,
                          help="Jika probabilitas tertinggi di bawah nilai ini, hasil ditandai 'tidak yakin'.")
    st.markdown("**Kelas yang dikenali**")
    for c in CLASS_NAMES:
        st.write(f"{INFO[c]['ikon']} {INFO[c]['nama']}")
    st.markdown("---")
    st.caption("Hasil prediksi bersifat pendukung, bukan diagnosis pasti. "
               "Untuk keputusan penanganan, konsultasikan dengan ahli pertanian.")

tab_upload, tab_camera = st.tabs(["📁 Unggah foto", "📷 Kamera"])
with tab_upload:
    up = st.file_uploader("Pilih foto daun cabai", type=["jpg", "jpeg", "png", "webp"])
with tab_camera:
    cam = st.camera_input("Ambil foto daun")

source = up if up is not None else cam

if source is not None:
    try:
        img = ImageOps.exif_transpose(Image.open(source)).convert("RGB")  # perbaiki orientasi foto HP
    except Exception:
        st.error("File tidak dapat dibaca sebagai gambar. Coba file lain.")
        st.stop()

    col1, col2 = st.columns([1, 1.1])
    with col1:
        st.image(img, caption="Foto masukan", use_container_width=True)

    with st.spinner("Menganalisis..."):
        probs = predict(model, img)

    order = probs.argsort()[::-1]
    top = int(order[0])
    label, conf = CLASS_NAMES[top], float(probs[top])

    with col2:
        if conf >= threshold:
            st.success(f"{INFO[label]['ikon']} **{INFO[label]['nama']}**")
        else:
            st.warning(f"⚠️ **Tidak yakin** (terdekat: {INFO[label]['nama']})")
        st.metric("Tingkat keyakinan", f"{conf * 100:.1f}%")

        st.markdown("**Tiga prediksi teratas**")
        for rank, i in enumerate(order[:3], start=1):
            st.write(f"{rank}. {INFO[CLASS_NAMES[i]]['nama']}: {probs[i] * 100:.1f}%")
            st.progress(float(probs[i]))

    if conf >= threshold:
        st.subheader("Keterangan")
        st.write(INFO[label]["deskripsi"])
        st.info(INFO[label]["saran"])
    else:
        st.info("Keyakinan model rendah. Pastikan foto menampilkan satu daun cabai dengan jelas, "
                "cahaya cukup, dan tidak buram. Model hanya mengenal 3 kelas di atas, sehingga foto "
                "objek lain tetap akan dipaksa masuk ke salah satunya.")

    with st.expander("Lihat distribusi probabilitas"):
        chart = pd.DataFrame({"Probabilitas": probs}, index=[INFO[c]["nama"] for c in CLASS_NAMES])
        st.bar_chart(chart)
else:
    st.info("Unggah foto atau ambil gambar daun cabai untuk memulai.")
