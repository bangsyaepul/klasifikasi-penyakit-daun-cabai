
# predict.py
# Deteksi daun cabai, tomat, dan kentang
# Pemakaian: python predict.py foto1.jpg foto2.jpg

import json
import os
import sys

import numpy as np
from PIL import Image, ImageOps


# =====================================================
# LOAD TFLITE INTERPRETER
# =====================================================

try:
    from ai_edge_litert.interpreter import Interpreter

except ImportError:
    try:
        from tflite_runtime.interpreter import Interpreter

    except ImportError:
        from tensorflow.lite.python.interpreter import Interpreter


# =====================================================
# LABEL PENOLAKAN
# =====================================================

REJECT_LABEL = (
    "Ditolak (bukan daun cabai/tomat/kentang "
    "atau tidak dikenali)"
)


# =====================================================
# DETECTOR
# =====================================================

class Detector:

    def __init__(self, root="."):

        # =============================================
        # LOKASI FOLDER
        # =============================================

        cfg = os.path.join(root, "config")
        model_dir = os.path.join(root, "models")

        meta_path = os.path.join(cfg, "meta.json")
        ood_path = os.path.join(cfg, "ood.json")

        # =============================================
        # PEMERIKSAAN FILE KONFIGURASI
        # =============================================

        for path in [meta_path, ood_path]:

            if not os.path.isfile(path):
                raise FileNotFoundError(
                    f"File konfigurasi tidak ditemukan: {path}"
                )

        # =============================================
        # MEMUAT META.JSON
        # =============================================

        with open(meta_path, "r", encoding="utf-8") as f:
            self.meta = json.load(f)

        # =============================================
        # MEMUAT OOD.JSON
        # =============================================

        with open(ood_path, "r", encoding="utf-8") as f:
            ood = json.load(f)

        # =============================================
        # KONFIGURASI MODEL
        # =============================================

        self.classes = self.meta["classes"]
        self.size = int(self.meta["input_size"][0])

        self.mean = np.asarray(
            ood["pca_mean"],
            dtype=np.float32
        )

        self.comp = np.asarray(
            ood["pca_components"],
            dtype=np.float32
        )

        self.mu = np.asarray(
            ood["class_means"],
            dtype=np.float32
        )

        self.prec = np.asarray(
            ood["precision"],
            dtype=np.float32
        )

        # =============================================
        # LOKASI FILE MODEL
        # =============================================

        model_path = os.path.join(
            model_dir,
            self.meta["tflite_file"]
        )

        if not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"File model tidak ditemukan: {model_path}"
            )

        if os.path.getsize(model_path) == 0:
            raise ValueError(
                "File model.tflite kosong."
            )

        # =============================================
        # MEMUAT MODEL TFLITE
        # =============================================

        print("Python version:", sys.version)
        print("Model path:", model_path)

        print(
            "Model size:",
            round(
                os.path.getsize(model_path) / (1024 * 1024),
                2
            ),
            "MB"
        )

        try:

            self.interp = Interpreter(
                model_path=model_path,
                num_threads=2
            )

            self.interp.allocate_tensors()

        except Exception as e:

            raise RuntimeError(
                "Gagal memuat model TFLite.\n"
                f"Lokasi model: {model_path}\n"
                f"Jenis error: {type(e).__name__}\n"
                f"Detail: {str(e)}"
            ) from e

        # =============================================
        # DETAIL INPUT DAN OUTPUT
        # =============================================

        self.inp = (
            self.interp
            .get_input_details()[0]["index"]
        )

        self.outs = self.interp.get_output_details()

        print("Model berhasil dimuat.")
        print("Jumlah kelas:", len(self.classes))


    # =================================================
    # PREPROCESSING GAMBAR
    # =================================================

    def preprocess(self, image):

        if not isinstance(image, Image.Image):
            image = Image.open(image)

        image = ImageOps.exif_transpose(
            image
        ).convert("RGB")

        image = image.resize(
            (self.size, self.size),
            Image.BILINEAR
        )

        return np.asarray(
            image,
            dtype=np.float32
        )[None]


    # =================================================
    # PREDIKSI
    # =================================================

    def predict(self, image):

        # Preprocessing
        input_data = self.preprocess(image)

        # Inferensi model
        self.interp.set_tensor(
            self.inp,
            input_data
        )

        self.interp.invoke()

        # =============================================
        # MENGAMBIL OUTPUT MODEL
        # =============================================

        emb = None
        probs = None

        for o in self.outs:

            t = self.interp.get_tensor(
                o["index"]
            )[0]

            if t.shape[-1] == 1280:
                emb = t
            else:
                probs = t

        if emb is None or probs is None:
            raise ValueError(
                "Output embedding atau probabilitas "
                "tidak ditemukan pada model."
            )

        # =============================================
        # HASIL PREDIKSI
        # =============================================

        k = int(np.argmax(probs))
        conf = float(probs[k])

        # =============================================
        # PERHITUNGAN OOD
        # =============================================

        z = (emb - self.mean) @ self.comp.T

        d = z[None, :] - self.mu

        dist = float(
            np.einsum(
                "ci,ij,cj->c",
                d,
                self.prec,
                d
            ).min()
        )

        # =============================================
        # PENENTUAN PENERIMAAN
        # =============================================

        if dist > self.meta["ood_threshold"]:

            reason = "jarak_fitur_terlalu_jauh"

        elif conf < self.meta["softmax_threshold"]:

            reason = "keyakinan_rendah"

        else:

            reason = "diterima"

        ok = reason == "diterima"

        # =============================================
        # 3 TEBAKAN TERATAS
        # =============================================

        order = np.argsort(probs)[::-1][:3]

        top3 = [
            (
                self.classes[int(i)],
                float(probs[int(i)])
            )
            for i in order
        ]

        # =============================================
        # DETAIL PREDIKSI
        # =============================================

        detail = {
            "label": self.classes[k],
            "confidence": conf,
            "distance": dist,
            "accepted": ok,
            "reason": reason,
            "top3": top3
        }

        # =============================================
        # HASIL AKHIR
        # =============================================

        return {
            "label": (
                self.classes[k]
                if ok
                else REJECT_LABEL
            ),

            "tanaman": (
                self.classes[k].split(" - ")[0]
                if ok
                else None
            ),

            "accepted": ok,

            "confidence": (
                conf if ok else 0.0
            ),

            "details": [detail]
        }


# =====================================================
# MENJALANKAN PREDIKSI DARI TERMINAL
# =====================================================

if __name__ == "__main__":

    root = os.path.dirname(
        os.path.abspath(__file__)
    )

    det = Detector(root)

    for p in sys.argv[1:]:

        try:

            result = det.predict(p)

            print(
                json.dumps(
                    {
                        "file": p,
                        **result
                    },
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception as e:

            print(
                f"Gagal memproses {p}: {e}"
            )
