"""
Aplikasi Deteksi Penyakit Daun Cabai (Streamlit)

Menjalankan:
    pip install -r requirements.txt
    streamlit run app.py

Struktur folder yang dibutuhkan (dihasilkan oleh notebook, bagian 13 dan 16):
    app.py
    model_export/
        model_terbaik.keras
        CNN_Custom.keras          (opsional)
        MobileNetV2.keras         (opsional)
        labels.json
"""
import json
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")   # kurangi log TensorFlow

import numpy as np
import streamlit as st
from PIL import Image, ImageOps

# Relatif terhadap lokasi app.py, sehingga jalan di Colab, lokal, maupun Streamlit Cloud
MODEL_DIR = Path(os.environ.get("MODEL_DIR", Path(__file__).resolve().parent / "model_export"))

st.set_page_config(page_title="Deteksi Penyakit Daun Cabai", page_icon="🌶️", layout="centered")


# ---------------------------------------------------------------- pemuatan
@st.cache_resource(show_spinner="Memuat metadata...")
def load_meta():
    path = MODEL_DIR / "labels.json"
    if not path.exists():
        st.error(f"File `{path}` tidak ditemukan. Jalankan bagian 13 pada notebook terlebih dahulu "
                 "dan letakkan folder `model_export/` di samping `app.py`.")
        st.stop()
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_resource(show_spinner="Memuat model...")
def load_model(path: str):
    import tensorflow as tf
    return tf.keras.models.load_model(path, compile=False)


def available_models(meta):
    """Kembalikan {nama_tampilan: path}. Model terbaik selalu pertama."""
    best = meta.get("best_model")
    out = {}
    best_path = MODEL_DIR / "model_terbaik.keras"
    if best_path.exists():
        out[f"{best} (terbaik)"] = str(best_path)
    for p in sorted(MODEL_DIR.glob("*.keras")):
        if p.name == "model_terbaik.keras":
            continue
        name = p.stem.replace("_", " ")
        if name != best:
            out[name] = str(p)
    return out


# --------------------------------------------------------------- prediksi
def preprocess(img: Image.Image, img_size):
    """Sama persis dengan pipeline pelatihan: RGB, tf.image.resize (bilinear), nilai 0-255.
    Normalisasi sudah ada di dalam model (layer Rescaling)."""
    import tensorflow as tf
    img = ImageOps.exif_transpose(img).convert("RGB")   # foto HP sering terputar oleh EXIF
    arr = tf.image.resize(np.asarray(img, dtype="float32"), tuple(img_size)).numpy()
    return arr[None]


def predict(model, img, img_size, class_names, top_k=3):
    probs = model.predict(preprocess(img, img_size), verbose=0)[0]
    top = probs.argsort()[::-1][:top_k]
    return [(class_names[i], float(probs[i])) for i in top]


# -------------------------------------------------------------------- UI
meta = load_meta()
class_names = meta["class_names"]
img_size = tuple(meta.get("img_size", (224, 224)))

st.title("🌶️ Deteksi Penyakit Daun Cabai")
st.caption("Unggah atau foto satu daun cabai, lalu model akan mengklasifikasikannya ke kelas penyakit.")

models = available_models(meta)
if not models:
    st.error(f"Tidak ada file `.keras` di folder `{MODEL_DIR}`.")
    st.stop()

with st.sidebar:
    st.header("Pengaturan")
    model_label = st.selectbox("Model", list(models.keys()))
    threshold = st.slider("Ambang keyakinan", 0.30, 0.95, float(meta.get("threshold", 0.60)), 0.05,
                          help="Di bawah nilai ini hasil ditandai 'tidak yakin'.")
    st.markdown("**Kelas yang dikenali**")
    for c in class_names:
        st.write(f"- {c}")
    if meta.get("metrics"):
        st.markdown("**Kinerja pada data uji**")
        st.dataframe(meta["metrics"])

tab_upload, tab_camera = st.tabs(["📁 Unggah foto", "📷 Kamera"])
with tab_upload:
    up = st.file_uploader("Pilih foto daun (JPG/PNG)", type=["jpg", "jpeg", "png", "webp", "bmp"])
with tab_camera:
    cam = st.camera_input("Ambil foto daun")

source = up or cam
if source is None:
    st.info("Belum ada gambar. Unggah foto atau gunakan kamera.")
    st.stop()

image = Image.open(source)
st.image(ImageOps.exif_transpose(image), caption="Citra masukan")

model = load_model(models[model_label])
with st.spinner("Menganalisis..."):
    results = predict(model, image, img_size, class_names)

label, conf = results[0]
if conf >= threshold:
    st.success(f"**Hasil: {label}**  \nKeyakinan: {conf * 100:.1f}%")
else:
    st.warning(f"**Tidak yakin.** Kelas terdekat: **{label}** ({conf * 100:.1f}%).  \n"
               "Coba foto ulang (fokus, cahaya merata, satu daun) atau konsultasikan dengan penyuluh pertanian.")

st.subheader("3 prediksi teratas")
for name, p in results:
    st.write(f"{name} — {p * 100:.1f}%")
    st.progress(min(max(p, 0.0), 1.0))

st.caption("Hasil bersifat pendukung keputusan dan tidak menggantikan diagnosis ahli. "
           "Model hanya mengenali kelas yang ada pada dataset pelatihan.")
