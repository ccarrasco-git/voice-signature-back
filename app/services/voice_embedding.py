import json
import random

import numpy as np

from app.config import MODO_MOCK

_PALABRAS_CLAVE = [
    "árbol",
    "montaña",
    "río",
    "nube",
    "fuego",
    "piedra",
    "luna",
    "sol",
    "viento",
    "mar",
    "bosque",
    "campo",
    "lluvia",
    "trueno",
    "nieve",
    "casa",
    "puente",
    "torre",
    "flor",
    "camino",
    "espejo",
    "reloj",
    "libro",
    "llave",
    "pluma",
    "carta",
    "mesa",
    "silla",
    "luz",
    "puerta",
]


def generar_palabras_clave(cantidad=3):
    return random.sample(_PALABRAS_CLAVE, cantidad)


def generar_frase(nombre_completo, palabras):
    return (
        f"Yo {nombre_completo}, doy consentimiento para registrar mi voz. "
        f"Palabra clave: {', '.join(palabras)}"
    )


def generar_embedding(audio_bytes):
    if MODO_MOCK:
        return _mock_embedding()

    try:
        from speechbrain.inference.speaker import SpeakerRecognition
    except ImportError:
        return _mock_embedding()

    import tempfile
    import os

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        model = SpeakerRecognition.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir="pretrained_models/spkrec-ecapa-voxceleb",
        )
        embedding = model.encode_batch(tmp_path).squeeze()
        return embedding.detach().cpu().numpy().tolist()
    finally:
        os.unlink(tmp_path)


def comparar_embeddings(embedding_original, embedding_nuevo):
    original = np.array(embedding_original)
    nuevo = np.array(embedding_nuevo)
    similitud = float(
        np.dot(original, nuevo) / (np.linalg.norm(original) * np.linalg.norm(nuevo))
    )
    umbral = 0.25
    return similitud, similitud >= umbral


def _mock_embedding():
    rng = np.random.RandomState(42)
    embedding = rng.randn(192).astype(np.float32)
    embedding = embedding / np.linalg.norm(embedding)
    return embedding.tolist()
