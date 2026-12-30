"""Fibre pole detection with the EfficientDet D0 ONNX model."""
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import streamlit as st
from PIL import Image, ImageDraw

MODEL_PATH = Path(__file__).parent / "models" / "object_detection_model.onnx"
INPUT_SIDE = 512


@st.cache_resource
def load_model() -> ort.InferenceSession:
    return ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def detect(image: Image.Image, min_score: float) -> list[tuple[list[float], float]]:
    """Return (box, score) pairs, with boxes as [xmin, ymin, xmax, ymax] in pixels."""
    pixels = np.asarray(image.convert("RGB"))
    height, width = pixels.shape[:2]
    longest = max(height, width)

    # Shrink to fit the model input, then pad on the right and bottom.
    scale = INPUT_SIDE / longest
    size = (max(1, int(width * scale)), max(1, int(height * scale)))
    resized = cv2.resize(pixels, size, interpolation=cv2.INTER_AREA)
    padded = np.zeros((INPUT_SIDE, INPUT_SIDE, 3), dtype=np.uint8)
    padded[: size[1], : size[0]] = resized

    session = load_model()
    boxes, scores = session.run(
        ["detection_boxes", "detection_scores"],
        {session.get_inputs()[0].name: padded[None]},
    )
    # Boxes are relative to the padded square, whose side is the longest image side.
    return [
        ([float(v) * longest for v in (xmin, ymin, xmax, ymax)], float(score))
        for (ymin, xmin, ymax, xmax), score in zip(boxes[0], scores[0])
        if score > min_score
    ]


def draw_detections(image: Image.Image, detections) -> Image.Image:
    output = image.convert("RGB")
    draw = ImageDraw.Draw(output)
    text_size = max(12, output.width // 35)
    for (xmin, ymin, xmax, ymax), score in detections:
        draw.rectangle([xmin, ymin, xmax, ymax], outline="green", width=max(2, output.width // 250))
        draw.text(
            (xmin, max(0, ymin - text_size * 1.3)),
            f"fibre_pole {score:.0%}",
            fill="green",
            font_size=text_size,
        )
    return output
