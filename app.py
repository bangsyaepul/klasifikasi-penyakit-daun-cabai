
# app.py - demo web. Jalankan: streamlit run app.py

import os
import streamlit as st
from PIL import Image, ImageOps
from predict import Detector

st.set_page_config(page_title="Deteksi Penyakit Daun", page_icon="🌿")
st.title("🌿 Deteksi Daun Cabai, Tomat, dan Kentang")
st.caption("Foto satu daun dengan latar polos dan cahaya cukup untuk hasil terbaik.")

INFO = {
    "TYLCV": "TYLCV (Tomato Yellow Leaf Curl Virus): daun menguning dan menggulung ke atas, tanaman kerdil.",
    "Leaf Curl": "Leaf Curl: daun keriting dan menggulung.",
    "Yellow Virus": "Virus kuning: daun menguning, pertumbuhan terhambat.",
}


@st.cache_resource
def load():
    return Detector(os.path.dirname(os.path.abspath(__file__)))


det = load()

tab_cam, tab_up = st.tabs(["📷 Kamera", "🖼️ Unggah foto"])

with tab_cam:
    shot = st.camera_input("Arahkan kamera ke daun, lalu ambil foto")

with tab_up:
    upl = st.file_uploader("Pilih foto daun", type=["jpg", "jpeg", "png"])

f = shot or upl

if f:
    img = Image.open(f)
    disp = ImageOps.exif_transpose(img).copy()
    disp.thumbnail((800, 800))

    st.image(disp)

    with st.spinner("Menganalisis..."):
        r = det.predict(img)

    if r["accepted"]:
        tanaman, kondisi = r["label"].split(" - ", 1)

        msg = (
            f"### {tanaman.upper()} — {kondisi.upper()}\n"
            f"Keyakinan {r['confidence']*100:.1f}%"
        )

        (st.success if kondisi == "Sehat" else st.error)(msg)

        # 3 tebakan teratas berada di bawah persentase keyakinan
        with st.expander("Detail (3 tebakan teratas)"):
            for nama, p in r["details"][0]["top3"]:
                st.write(f"{nama}: {p*100:.1f}%")
                st.progress(min(max(p, 0.0), 1.0))

        if kondisi in INFO:
            st.info(INFO[kondisi])

    else:
        st.warning(
            "### Tidak dikenali\n"
            "Foto ini bukan daun cabai, tomat, atau kentang, "
            "atau terlalu tidak jelas. Coba foto lebih dekat dengan latar polos."
        )

        with st.expander("Detail (3 tebakan teratas)"):
            for nama, p in r["details"][0]["top3"]:
                st.write(f"{nama}: {p*100:.1f}%")
                st.progress(min(max(p, 0.0), 1.0))
