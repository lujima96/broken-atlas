"""A loopback WSGI image classifier with a narrow versioned JSON contract."""

from http import HTTPStatus
import json
import logging
import pickle
from time import perf_counter

import torch

from releases import load_release, read_pointer
import settings
from telemetry import Telemetry


MAX_BYTES = 8192
LOGGER = logging.getLogger("loom.inference")


class InvalidRequest(ValueError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def validate_pixels(body):
    if not isinstance(body, dict) or body.keys() != {"pixels"}:
        raise InvalidRequest(400, "Send one JSON object with a pixels field.")
    pixels = body["pixels"]
    if (not isinstance(pixels, list) or len(pixels) != 784
            or any(type(value) is not int or not 0 <= value <= 255 for value in pixels)):
        raise InvalidRequest(400, "Provide exactly 784 integer pixels from 0 to 255.")
    return pixels


def parse_request(environ):
    media_type = environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise InvalidRequest(415, "Send Content-Type application/json.")
    try:
        length = int(environ.get("CONTENT_LENGTH", ""))
    except ValueError as error:
        raise InvalidRequest(400, "Send a valid JSON body length.") from error
    if length > MAX_BYTES:
        raise InvalidRequest(413, "Prediction body exceeds 8192 bytes.")
    if length <= 0:
        raise InvalidRequest(400, "Send a JSON body.")
    try:
        body = json.loads(environ["wsgi.input"].read(length))
    except (UnicodeError, ValueError, RecursionError) as error:
        raise InvalidRequest(400, "The body is not valid JSON.") from error
    return validate_pixels(body)


def predict(release, pixels):
    tensor = torch.tensor(pixels, dtype=torch.float32).reshape(1, 1, 28, 28) / 255.0
    if release.normalizer == "invert":
        tensor = 1.0 - tensor
    elif release.normalizer == "half":
        tensor = .5 * tensor
    with torch.inference_mode():
        logits = release.model(tensor)
        if logits.shape != (1, 10) or not torch.isfinite(logits).all():
            raise ValueError("Invalid model scores.")
        probability = logits.softmax(dim=1)
        confidence, label = probability.max(dim=1)
    return {"version": release.name, "class_id": int(label.item()),
            "confidence": float(confidence.item()), "scores": logits[0].tolist()}


def create_app(registry, baseline):
    telemetry = Telemetry(settings.WINDOW, settings.MIN_SAMPLES, settings.THRESHOLD, baseline)
    release = None
    try:
        release = load_release(registry, read_pointer(registry)["current"])
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError,
            pickle.UnpicklingError, EOFError) as error:
        LOGGER.warning("Release load failed: %s", type(error).__name__)
    version = release.name if release else None

    def app(environ, start_response):
        def reply(status, payload, allow=None):
            data = json.dumps(payload, allow_nan=False).encode("utf-8")
            headers = [("Content-Type", "application/json"), ("Content-Length", str(len(data)))]
            if allow:
                headers.append(("Allow", allow))
            start_response(f"{status} {HTTPStatus(status).phrase}", headers)
            return [data]

        path = environ.get("PATH_INFO")
        methods = {"/healthz": "GET", "/readyz": "GET", "/metrics": "GET", "/predict": "POST"}
        if path not in methods:
            return reply(404, {"error": "Unknown endpoint."})
        if environ.get("REQUEST_METHOD") != methods[path]:
            return reply(405, {"error": "Method not allowed."}, methods[path])
        if path == "/healthz":
            return reply(200, {"live": True})
        if path == "/readyz":
            return reply(200 if release else 503, {"ready": bool(release), "version": version})
        if path == "/metrics":
            return reply(200, {"version": version, **telemetry.snapshot()})

        start = perf_counter()
        brightness = None
        try:
            pixels = parse_request(environ)
            if release is None:
                raise InvalidRequest(503, "No model is ready.")
            result = predict(release, pixels)
            status = 200
            brightness = sum(pixels) / (255 * len(pixels))
        except InvalidRequest as error:
            status, result = error.status, {"error": str(error)}
        except (RuntimeError, ValueError) as error:
            status, result = 500, {"error": "Prediction failed."}
            LOGGER.warning("Prediction failed: %s", type(error).__name__)
        elapsed = 1000 * (perf_counter() - start)
        telemetry.record(status, elapsed, brightness)
        LOGGER.info(json.dumps({"event": "prediction", "version": version,
                                "status": status, "latency_ms": round(elapsed, 3)}))
        return reply(status, result)
    return app
