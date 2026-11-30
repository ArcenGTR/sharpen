import base64
import io
import threading
import webbrowser

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from flask import Flask, jsonify, render_template, request
from PIL import Image
from scipy.ndimage import convolve

app = Flask(__name__)

KERNELS = {
    "4": np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32),
    "8": np.array([[1, 1, 1], [1, -8, 1], [1, 1, 1]], dtype=np.float32),
}


def laplace_spatial(img, kernel, c):
    """Apply the Laplacian once to the HSV value channel."""
    rgb = Image.fromarray(np.rint(img).astype(np.uint8))
    hsv = np.asarray(rgb.convert("HSV"), dtype=np.float32)

    value = hsv[:, :, 2]
    lap = convolve(value, kernel, mode="reflect")
    hsv[:, :, 2] = np.clip(value - c * lap, 0, 255)

    result = Image.fromarray(
        np.rint(hsv).astype(np.uint8),
        mode="HSV",
    ).convert("RGB")
    return np.asarray(result, dtype=np.float32)


def laplace_frequency(img, c):
    """G = F * (1 + c * 4 pi^2 D^2), D - odleglosc od srodka widma (wspolrzedne znormalizowane)."""
    rows, cols = img.shape[:2]
    v = (np.arange(rows) - rows // 2) / rows
    u = (np.arange(cols) - cols // 2) / cols
    D2 = v[:, None] ** 2 + u[None, :] ** 2
    H = 1 + c * 4 * np.pi ** 2 * D2

    out = np.empty_like(img)
    for ch in range(img.shape[2]):
        F = np.fft.fftshift(np.fft.fft2(img[:, :, ch]))
        out[:, :, ch] = np.real(np.fft.ifft2(np.fft.ifftshift(F * H)))
    return out


def to_gray(img):
    return 0.2989 * img[:, :, 0] + 0.5870 * img[:, :, 1] + 0.1140 * img[:, :, 2]


def sharpness(img):
    """Normalized variance of the luminance Laplacian."""
    gray = to_gray(img) / 255
    return float(convolve(gray, KERNELS["4"], mode="reflect").var())


def contrast(img):
    return float(to_gray(img).std() / 255)


def to_png_b64(arr_uint8):
    buf = io.BytesIO()
    Image.fromarray(arr_uint8).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def histogram_png(images):
    fig, ax = plt.subplots(figsize=(8, 3.2))
    styles = [("Oryginal", "#888888"), ("Przestrzen", "#1f5fbf"), ("Czestotliwosc", "#c0392b")]
    for (label, color), im in zip(styles, images):
        hist, _ = np.histogram(to_gray(im), bins=256, range=(0, 256))
        ax.plot(hist / hist.sum(), color=color, label=label, linewidth=1.2)
    ax.set_xlabel("Jasnosc")
    ax.set_ylabel("Czestosc (znormalizowana)")
    ax.set_xlim(0, 255)
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    file = request.files.get("image")
    if file is None or file.filename == "":
        return jsonify(error="Wybierz plik obrazu."), 400
    try:
        original = Image.open(file.stream).convert("RGB")
    except Exception:
        return jsonify(error="Nie mozna odczytac pliku jako obrazu."), 400

    c_spatial = float(request.form.get("c_spatial", 1.0))
    c_frequency = float(request.form.get("c_frequency", 0.1))
    kernel = KERNELS.get(request.form.get("kernel", "4"), KERNELS["4"])

    img = np.asarray(original, dtype=np.float32)
    spatial = np.clip(laplace_spatial(img, kernel, c_spatial), 0, 255)
    freq = np.clip(laplace_frequency(img, c_frequency), 0, 255)

    diff = np.abs(spatial - freq)

    results = [img, spatial, freq]
    stats = {
        "sharpness": [sharpness(r) for r in results],
        "contrast": [contrast(r) for r in results],
        "mae": float(diff.mean() / 255),
    }

    return jsonify(
        original=to_png_b64(img.astype(np.uint8)),
        spatial=to_png_b64(np.rint(spatial).astype(np.uint8)),
        frequency=to_png_b64(np.rint(freq).astype(np.uint8)),
        histogram=histogram_png(results),
        stats=stats,
    )


if __name__ == "__main__":
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(host="127.0.0.1", port=5000)
