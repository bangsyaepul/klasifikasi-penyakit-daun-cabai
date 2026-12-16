# predict.py - deteksi daun cabai (utama), tomat, dan kentang dengan penolakan foto yang tidak dikenali.
# Pemakaian:  python predict.py foto1.jpg foto2.jpg
import json, os, sys
import numpy as np
from PIL import Image, ImageOps

try:
    from ai_edge_litert.interpreter import Interpreter
except ImportError:
    try:
        from tflite_runtime.interpreter import Interpreter
    except ImportError:
        from tensorflow.lite.python.interpreter import Interpreter

REJECT_LABEL = "Ditolak (bukan daun cabai/tomat/kentang atau tidak dikenali)"


class Detector:
    def __init__(self, root="."):
        cfg = os.path.join(root, "config")
        self.meta = json.load(open(os.path.join(cfg, "meta.json"), encoding="utf-8"))
        ood = json.load(open(os.path.join(cfg, "ood.json")))
        self.classes = self.meta["classes"]
        self.size = int(self.meta["input_size"][0])
        self.mean = np.asarray(ood["pca_mean"], np.float32)
        self.comp = np.asarray(ood["pca_components"], np.float32)
        self.mu = np.asarray(ood["class_means"], np.float32)
        self.prec = np.asarray(ood["precision"], np.float32)
        self.interp = Interpreter(model_path=os.path.join(root, "models", self.meta["tflite_file"]), num_threads=2)
        self.interp.allocate_tensors()
        self.inp = self.interp.get_input_details()[0]["index"]
        self.outs = self.interp.get_output_details()

    def preprocess(self, image):
        # putar sesuai EXIF, RGB, resize langsung (bilinear), float32 bernilai 0-255
        if not isinstance(image, Image.Image):
            image = Image.open(image)
        image = ImageOps.exif_transpose(image).convert("RGB").resize((self.size, self.size), Image.BILINEAR)
        return np.asarray(image, dtype=np.float32)[None]

    def predict(self, image):
        self.interp.set_tensor(self.inp, self.preprocess(image))
        self.interp.invoke()
        emb = probs = None
        for o in self.outs:
            t = self.interp.get_tensor(o["index"])[0]
            if t.shape[-1] == 1280:
                emb = t
            else:
                probs = t
        k = int(np.argmax(probs))
        conf = float(probs[k])
        z = (emb - self.mean) @ self.comp.T
        d = z[None, :] - self.mu
        dist = float(np.einsum("ci,ij,cj->c", d, self.prec, d).min())
        if dist > self.meta["ood_threshold"]:
            reason = "jarak_fitur_terlalu_jauh"
        elif conf < self.meta["softmax_threshold"]:
            reason = "keyakinan_rendah"
        else:
            reason = "diterima"
        ok = reason == "diterima"
        order = np.argsort(probs)[::-1][:3]
        detail = {"label": self.classes[k], "confidence": conf, "distance": dist, "accepted": ok, "reason": reason,
                  "top3": [(self.classes[int(i)], float(probs[int(i)])) for i in order]}
        return {"label": self.classes[k] if ok else REJECT_LABEL, "tanaman": self.classes[k].split(" - ")[0] if ok else None,
                "accepted": ok, "confidence": conf if ok else 0.0, "details": [detail]}


if __name__ == "__main__":
    det = Detector(os.path.dirname(os.path.abspath(__file__)))
    for p in sys.argv[1:]:
        print(json.dumps({"file": p, **det.predict(p)}, indent=2, ensure_ascii=False))
