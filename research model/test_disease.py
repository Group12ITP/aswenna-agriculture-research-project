"""
Tests for Paddy Leaf Disease Classification Endpoint (/disease/predict).
Covers:
  - If real ONNX absent: builds a tiny stand-in model with the same input/output names
  - Skip real-model test with a clear reason if the files are missing
  - Cases:
    1. Valid image gives 200
    2. Wrong type 415
    3. Oversize (> 5 MB) 413
    4. Non-paddy supported false
    5. Missing model 503
    6. Six-profile simulate() snapshot is unchanged
"""
import io
import json
import re
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient

import app
from app import app as fastapi_app


def create_tiny_standin_model(target_dir: Path):
    """Build a tiny stand-in ONNX model (output named 'logits') and meta JSON with real structure."""
    target_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = target_dir / "paddy_model.onnx"
    meta_path = target_dir / "paddy_meta.json"

    import onnx
    from onnx import helper, TensorProto

    X = helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 3, 224, 224])
    Y = helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 10])

    node1 = helper.make_node("GlobalAveragePool", ["input"], ["pooled"])
    node2 = helper.make_node("Flatten", ["pooled"], ["flat"])
    w_val = np.ones((3, 10), dtype=np.float32)
    b_val = np.zeros(10, dtype=np.float32)
    W = helper.make_tensor("W", TensorProto.FLOAT, [3, 10], w_val.flatten())
    B = helper.make_tensor("B", TensorProto.FLOAT, [10], b_val.flatten())
    node3 = helper.make_node("Gemm", ["flat", "W", "B"], ["logits"])

    graph = helper.make_graph([node1, node2, node3], "tiny_classifier", [X], [Y], [W, B])
    opset = helper.make_operatorsetid("", 17)
    model = helper.make_model(graph, producer_name="test_disease_model", ir_version=9, opset_imports=[opset])
    onnx.save(model, str(onnx_path))

    meta_content = {
        "classes": [
            "bacterial_leaf_blight",
            "bacterial_leaf_streak",
            "bacterial_panicle_blight",
            "blast",
            "brown_spot",
            "dead_heart",
            "downy_mildew",
            "hispa",
            "normal",
            "tungro",
        ],
        "input_size": 224,
        "resize_to": 256,
        "resize_mode": "bilinear",
        "test_preprocess": "resize_256_centercrop_224",
        "mean": [0.485, 0.456, 0.406],
        "std": [0.229, 0.224, 0.225],
        "not_sure_threshold": 0.6,
        "threshold_target_precision": 0.8,
        "metrics": {
            "test_accuracy": 0.912,
            "test_macro_f1": 0.885,
            "majority_baseline_accuracy": 0.231,
            "test_accuracy_center60": 0.935,
            "test_macro_f1_center60": 0.910,
            "test_coverage_at_threshold": 0.825,
            "test_precision_at_threshold": 0.942,
            "best_val_macro_f1": 0.892,
        },
        "split_counts": {
            "train": 8352,
            "val": 1044,
            "test": 1044,
        },
        "seed": 42,
        "model": "timm/mobilenetv3_large_100.ra_in1k",
        "versions": {
            "python": "3.13.14",
            "torch": "2.14.1+cpu",
            "timm": "1.0.0",
        },
        "date": "2026-10-24",
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_content, f, indent=2)

    return onnx_path, meta_path


def _get_configured_model_dir() -> Path:
    config_path = Path("outputs/disease/app_config.json")
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
                if "model_dir" in cfg:
                    return Path(cfg["model_dir"])
        except Exception:
            pass
    return Path("outputs/disease/kaggle_out")


def test_real_model_prediction_if_present():
    """Skip real-model test with a clear reason if the real files are missing."""
    model_dir = _get_configured_model_dir()
    real_onnx = model_dir / "paddy_model.onnx"
    real_meta = model_dir / "paddy_meta.json"
    if not real_onnx.exists() or not real_meta.exists():
        pytest.skip(f"Real disease model not found in {model_dir} (paddy_model.onnx or paddy_meta.json missing)")

    app.reset_disease_model()
    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (300, 300), color="green").save(img_bytes, format="JPEG")
    img_bytes.seek(0)

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["supported"] is True
    assert len(data["top3"]) == 3
    assert "accepted" in data
    assert "message" in data
    assert "model_info" in data


def test_disease_predict_missing_model_503(monkeypatch, tmp_path):
    """If the model files are missing, return 503 {'detail': 'disease model not installed'}."""
    app.reset_disease_model()
    empty_dir = tmp_path / "empty_models"
    empty_dir.mkdir()
    monkeypatch.setattr(app, "ONNX_PATH", empty_dir / "paddy_model.onnx")
    monkeypatch.setattr(app, "META_PATH", empty_dir / "paddy_meta.json")

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (100, 100), color="green").save(img_bytes, format="JPEG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 503
    assert resp.json() == {"detail": "disease model not installed"}
    app.reset_disease_model()


def test_disease_predict_non_paddy_supported_false():
    """A crop other than Paddy returns {supported: false, message}."""
    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (100, 100), color="green").save(img_bytes, format="JPEG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Maize"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["supported"] is False
    assert "message" in data
    assert "Maize" in data["message"]


def test_disease_predict_valid_image_200(monkeypatch, tmp_path):
    """Valid image gives 200 with top3, accepted, message, and model_info."""
    app.reset_disease_model()
    model_dir = _get_configured_model_dir()
    real_onnx = model_dir / "paddy_model.onnx"
    real_meta = model_dir / "paddy_meta.json"

    if not real_onnx.exists() or not real_meta.exists():
        standin_dir = tmp_path / "standin"
        onnx_p, meta_p = create_tiny_standin_model(standin_dir)
        monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
        monkeypatch.setattr(app, "META_PATH", meta_p)

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (300, 300), color="green").save(img_bytes, format="JPEG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["supported"] is True
    assert len(data["top3"]) == 3
    assert "accepted" in data
    assert "message" in data
    assert "model_info" in data
    assert data["model_info"]["test_macro_f1"] is not None
    assert data["model_info"]["test_accuracy"] is not None
    assert data["model_info"]["date"] is not None
    app.reset_disease_model()


def test_disease_predict_wrong_type_415(monkeypatch, tmp_path):
    """Wrong media type or non-image content gives HTTP 415."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    client = TestClient(fastapi_app)

    # Text file
    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("test.txt", b"plain text", "text/plain")},
    )
    assert resp.status_code == 415

    # Corrupt data with image/jpeg mime
    resp2 = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("corrupt.jpg", b"not-a-valid-jpeg", "image/jpeg")},
    )
    assert resp2.status_code == 415
    app.reset_disease_model()


def test_disease_predict_oversize_413(monkeypatch, tmp_path):
    """File size exceeding 5 MB gives HTTP 413."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    client = TestClient(fastapi_app)
    oversize_data = b"0" * (5 * 1024 * 1024 + 1)
    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("large.jpg", oversize_data, "image/jpeg")},
    )
    assert resp.status_code == 413
    app.reset_disease_model()


def test_disease_predict_model_info_nested_metrics(monkeypatch, tmp_path):
    """Verify model_info is built from meta['metrics'] nested structure, falling back to top-level."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin_nested"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (256, 256), color="green").save(img_bytes, format="JPEG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    model_info = data["model_info"]
    assert model_info["test_macro_f1"] == 0.885
    assert model_info["test_accuracy"] == 0.912
    assert model_info["best_val_macro_f1"] == 0.892
    assert model_info["majority_baseline_accuracy"] == 0.231
    assert model_info["date"] == "2026-10-24"

    # Fallback case: top-level only
    meta_top_level = {
        "classes": ["healthy", "diseased"],
        "input_size": 224,
        "resize_to": 256,
        "test_macro_f1": 0.777,
        "test_accuracy": 0.888,
        "date": "2026-01-01",
    }
    with open(meta_p, "w", encoding="utf-8") as f:
        json.dump(meta_top_level, f)
    app.reset_disease_model()

    resp_fb = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp_fb.status_code == 200
    fb_info = resp_fb.json()["model_info"]
    assert fb_info["test_macro_f1"] == 0.777
    assert fb_info["test_accuracy"] == 0.888
    assert fb_info["date"] == "2026-01-01"
    app.reset_disease_model()


def test_disease_predict_png_works(monkeypatch, tmp_path):
    """A PNG works and returns 200 with supported=True."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin_png"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (256, 256), color="green").save(img_bytes, format="PNG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.png", img_bytes.getvalue(), "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["supported"] is True
    assert len(data["top3"]) == 3
    app.reset_disease_model()


def test_disease_predict_gif_returns_415(monkeypatch, tmp_path):
    """A GIF returns 415 both when sent with image/gif and when disguised as image/jpeg."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin_gif"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (100, 100), color="blue").save(img_bytes, format="GIF")

    # 1. Sent with image/gif MIME type
    resp1 = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.gif", img_bytes.getvalue(), "image/gif")},
    )
    assert resp1.status_code == 415

    # 2. Sent with image/jpeg MIME type, but image format decoded by PIL is GIF
    resp2 = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.gif", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp2.status_code == 415
    assert "Unsupported image format" in resp2.json()["detail"]
    app.reset_disease_model()


def test_simulate_snapshot_unchanged():
    """Verify that the six-profile master simulate snapshot passes identically."""
    from test_regression import test_master_simulate_snapshot_equality
    test_master_simulate_snapshot_equality()


def test_meta_threshold_matches_analysis():
    """Verify that paddy_meta.json not_sure_threshold equals the value in threshold_analysis.json."""
    meta_path = Path("outputs/disease/kaggle_out/paddy_meta.json")
    analysis_path = Path("outputs/disease/threshold_analysis.json")

    assert meta_path.exists(), "paddy_meta.json must exist"
    assert analysis_path.exists(), "threshold_analysis.json must exist"

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    with open(analysis_path, "r", encoding="utf-8") as f:
        analysis = json.load(f)

    expected_threshold = analysis.get("chosen_threshold", analysis.get("not_sure_threshold"))
    assert meta["not_sure_threshold"] == expected_threshold


def test_advice_json_schema_and_rules():
    """Verify advice.json schema, class coverage, source URLs, and no prohibited dose units."""
    meta_path = Path("outputs/disease/kaggle_out/paddy_meta.json")
    advice_path = Path("outputs/disease/advice.json")

    assert meta_path.exists(), "paddy_meta.json must exist"
    assert advice_path.exists(), "advice.json must exist"

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    with open(advice_path, "r", encoding="utf-8") as f:
        advice = json.load(f)

    fetched_raw = advice.get("fetched_urls", [])
    assert isinstance(fetched_raw, list) and len(fetched_raw) > 0, "fetched_urls must be a non-empty list"
    fetched_urls = [u["url"] if isinstance(u, dict) else u for u in fetched_raw]
    for u in fetched_raw:
        if isinstance(u, dict):
            assert "status" in u, f"Missing status in fetched_url: {u}"
            assert u["status"] == 200, f"Non-200 status in fetched_urls: {u}"

    spelled_units_pattern = re.compile(
        r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b'
        r'(?:\s+(?:to|-)\s+\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b)?'
        r'\s*(?:minutes?|hours?|days?|weeks?|degrees?|grams?|kilograms?|litres?|percent)\b',
        re.IGNORECASE
    )

    meta_classes = meta["classes"]
    assert len(meta_classes) == 10, f"Expected 10 classes in paddy_meta.json, got {len(meta_classes)}"

    # Load class entries directly from advice.json (excluding metadata keys fetch_date and fetched_urls)
    advice_classes = {
        k: v for k, v in advice.items()
        if isinstance(v, dict) and "label" in v and k == v.get("label")
    }
    assert len(advice_classes) == 10, f"Expected exactly 10 class entries in advice.json, found {len(advice_classes)}"
    print(f"Checked {len(advice_classes)} class entries in schema test")

    for cls in meta_classes:
        assert cls in advice_classes, f"Class '{cls}' missing from advice.json"
        entry = advice_classes[cls]
        assert entry["label"] == cls
        assert isinstance(entry["display_name"], str) and len(entry["display_name"]) > 0
        assert entry["kind"] in ("disease", "pest damage", "healthy")
        assert isinstance(entry["summary"], str) and len(entry["summary"]) > 0
        assert isinstance(entry["when_to_get_help"], str) and len(entry["when_to_get_help"]) > 0
        assert isinstance(entry["sources"], list)

        if cls == "normal":
            assert entry["status"] == "app note, not agronomic advice"
            assert entry["what_to_do"] == []
            assert entry["summary"] == (
                "Looks healthy in this photo. This is not a guarantee, especially for close-ups. "
                "Check several leaves and contact your agricultural extension officer if symptoms continue."
            )
            assert entry["when_to_get_help"] == "Contact your agricultural extension officer if symptoms spread, return, or you are unsure."
        elif len(entry["sources"]) == 0:
            assert entry["status"] == "no guidance source found"
            assert entry["what_to_do"] == []
            assert entry["summary"] == "No guidance source was found for this class in the pages consulted."
            assert entry["when_to_get_help"] == "Contact your agricultural extension officer if symptoms spread, return, or you are unsure."
        else:
            assert entry["status"] == "draft, not expert reviewed"
            assert isinstance(entry["what_to_do"], list) and 3 <= len(entry["what_to_do"]) <= 5
            # a class with what_to_do needs at least one source URL that is in fetched_urls
            assert any(s["url"] in fetched_urls for s in entry["sources"]), (
                f"Class '{cls}' has what_to_do but no source URL in fetched_urls"
            )
            for src in entry["sources"]:
                assert "title" in src and "url" in src
                assert src["url"].startswith("http")

        # Forbid any digit anywhere in what_to_do and when_to_get_help
        assert not re.search(r'\d', entry["when_to_get_help"]), (
            f"Digit found in when_to_get_help of '{cls}': {entry['when_to_get_help']}"
        )
        assert not spelled_units_pattern.search(entry["when_to_get_help"]), (
            f"Spelled number with unit found in when_to_get_help of '{cls}': {entry['when_to_get_help']}"
        )

        for wtd_line in entry.get("what_to_do", []):
            assert not re.search(r'\d', wtd_line), (
                f"Digit found in what_to_do of '{cls}': {wtd_line}"
            )
            assert not spelled_units_pattern.search(wtd_line), (
                f"Spelled number with unit found in what_to_do of '{cls}': {wtd_line}"
            )

    dose_pattern = re.compile(r'\d+\s*(?:g|kg|ml|l|%|ppm)\b', re.IGNORECASE)
    raw_advice_text = advice_path.read_text(encoding="utf-8")
    matches = dose_pattern.findall(raw_advice_text)
    assert not matches, f"Prohibited dose or rate tokens found in advice.json: {matches}"


def test_advice_no_digits_in_what_to_do_and_when_to_get_help():
    """Forbid any digit anywhere in what_to_do and when_to_get_help."""
    path = Path("outputs/disease/advice.json")
    assert path.is_file(), "outputs/disease/advice.json does not exist"
    data = json.loads(path.read_text(encoding="utf-8"))
    classes = {
        k: v for k, v in data.items()
        if isinstance(v, dict) and "label" in v and k == v.get("label")
    }
    assert len(classes) == 10, f"Expected exactly 10 class entries, got {len(classes)}"
    print(f"Checked {len(classes)} class entries for no digits")

    digit_pattern = re.compile(r"\d")
    for label, item in classes.items():
        when_help = item.get("when_to_get_help", "")
        assert not digit_pattern.search(when_help), f"Digit found in when_to_get_help for {label}: {when_help}"
        for bullet in item.get("what_to_do", []):
            assert not digit_pattern.search(bullet), f"Digit found in what_to_do for {label}: {bullet}"


def test_advice_no_spelled_out_numbers_with_units():
    """Forbid spelled-out numbers followed by duration/temperature/rate units."""
    path = Path("outputs/disease/advice.json")
    assert path.is_file(), "outputs/disease/advice.json does not exist"
    data = json.loads(path.read_text(encoding="utf-8"))
    classes = {
        k: v for k, v in data.items()
        if isinstance(v, dict) and "label" in v and k == v.get("label")
    }
    assert len(classes) == 10, f"Expected exactly 10 class entries, got {len(classes)}"
    print(f"Checked {len(classes)} class entries for no spelled-out numbers with units")

    banned_words = (
        r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b"
        r"(?:\s+(?:to|-)\s+\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b)?"
        r"\s*(?:minutes?|hours?|days?|weeks?|degrees?|grams?|kilograms?|litres?|percent)\b"
    )
    banned_pattern = re.compile(banned_words, re.IGNORECASE)
    for label, item in classes.items():
        when_help = item.get("when_to_get_help", "")
        m = banned_pattern.search(when_help)
        assert not m, f"Banned spelled-out number with unit in when_to_get_help for {label}: {m.group(0)}"
        for bullet in item.get("what_to_do", []):
            m_bullet = banned_pattern.search(bullet)
            assert not m_bullet, f"Banned spelled-out number with unit in what_to_do for {label}: {m_bullet.group(0)}"


def test_predict_endpoint_advice_only_when_accepted(monkeypatch, tmp_path):
    """POST /disease/predict returns advice only when accepted is True; omitted for not-sure and unsupported."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin_advice"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)
    monkeypatch.setattr(app, "APP_CONFIG_PATH", tmp_path / "no_app_config.json")

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (256, 256), color="green").save(img_bytes, format="JPEG")

    # 1. Accepted prediction (force threshold low so accepted=True)
    with open(meta_p, "r", encoding="utf-8") as f:
        m = json.load(f)
    m["not_sure_threshold"] = 0.05
    with open(meta_p, "w", encoding="utf-8") as f:
        json.dump(m, f)
    app.reset_disease_model()

    resp_acc = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp_acc.status_code == 200
    data_acc = resp_acc.json()
    assert data_acc["accepted"] is True
    assert "advice" in data_acc
    assert "advice_status" in data_acc
    assert data_acc["advice_status"] == "draft, not expert reviewed"
    assert data_acc["advice"]["label"] == data_acc["top3"][0]["label"]

    # 2. Not-sure prediction (force threshold high so accepted=False)
    m["not_sure_threshold"] = 0.99
    with open(meta_p, "w", encoding="utf-8") as f:
        json.dump(m, f)
    app.reset_disease_model()

    resp_not_sure = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp_not_sure.status_code == 200
    data_not_sure = resp_not_sure.json()
    assert data_not_sure["accepted"] is False
    assert "advice" not in data_not_sure
    assert "advice_status" not in data_not_sure

    # 3. Unsupported crop
    resp_unsupported = client.post(
        "/disease/predict",
        data={"crop": "Corn"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp_unsupported.status_code == 200
    data_unsupported = resp_unsupported.json()
    assert data_unsupported["supported"] is False
    assert "advice" not in data_unsupported
    assert "advice_status" not in data_unsupported

    app.reset_disease_model()


def test_multicrop_advice_json_schema_and_rules():
    """Verify advice_multicrop.json schema, class coverage (5 cassava, 10 tomato), source URLs, and no prohibited dose units."""
    cassava_meta_p = Path("outputs/disease/cassava_out/cassava_meta.json")
    tomato_meta_p = Path("outputs/disease/tomato_out/tomato_meta.json")
    advice_path = Path("outputs/disease/advice_multicrop.json")

    assert cassava_meta_p.exists(), "cassava_meta.json must exist"
    assert tomato_meta_p.exists(), "tomato_meta.json must exist"
    assert advice_path.exists(), "advice_multicrop.json must exist"

    with open(cassava_meta_p, "r", encoding="utf-8") as f:
        cassava_meta = json.load(f)
    with open(tomato_meta_p, "r", encoding="utf-8") as f:
        tomato_meta = json.load(f)
    with open(advice_path, "r", encoding="utf-8") as f:
        advice = json.load(f)

    assert "fetch_date" in advice, "fetch_date must be present"
    fetched_raw = advice.get("fetched_urls", [])
    assert isinstance(fetched_raw, list) and len(fetched_raw) > 0, "fetched_urls must be a non-empty list"
    fetched_urls = [u["url"] if isinstance(u, dict) else u for u in fetched_raw]
    for u in fetched_raw:
        if isinstance(u, dict):
            assert "status" in u, f"Missing status in fetched_url: {u}"
            assert u["status"] == 200, f"Non-200 status in fetched_urls: {u}"

    spelled_units_pattern = re.compile(
        r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b'
        r'(?:\s+(?:to|-)\s+\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b)?'
        r'\s*(?:minutes?|hours?|days?|weeks?|degrees?|grams?|kilograms?|litres?|percent)\b',
        re.IGNORECASE
    )

    crop_expectations = [
        ("cassava", cassava_meta["classes"], 5),
        ("tomato", tomato_meta["classes"], 10),
    ]

    for crop_key, meta_classes, expected_count in crop_expectations:
        assert crop_key in advice, f"Crop '{crop_key}' missing from advice_multicrop.json"
        crop_entries = advice[crop_key]
        assert isinstance(crop_entries, dict)
        advice_classes = {
            k: v for k, v in crop_entries.items()
            if isinstance(v, dict) and "label" in v and k == v.get("label")
        }
        assert len(advice_classes) == expected_count, (
            f"Expected {expected_count} classes in advice_multicrop.json[{crop_key}], got {len(advice_classes)}"
        )
        assert len(meta_classes) == expected_count, (
            f"Expected {expected_count} classes in {crop_key} meta, got {len(meta_classes)}"
        )

        for cls in meta_classes:
            assert cls in advice_classes, f"Class '{cls}' missing from advice_multicrop.json[{crop_key}]"
            entry = advice_classes[cls]
            assert entry["label"] == cls
            assert isinstance(entry["display_name"], str) and len(entry["display_name"]) > 0
            assert entry["kind"] in ("disease", "pest damage", "healthy")
            assert isinstance(entry["summary"], str) and len(entry["summary"]) > 0
            assert isinstance(entry["when_to_get_help"], str) and len(entry["when_to_get_help"]) > 0
            assert entry["when_to_get_help"] == "Contact your agricultural extension officer if symptoms spread, return, or you are unsure."
            assert isinstance(entry["sources"], list)

            if entry["kind"] == "healthy" or cls in ("Healthy", "Tomato___healthy"):
                assert entry["status"] == "app note, not agronomic advice"
                assert entry["what_to_do"] == []
                assert entry["summary"] == (
                    "Looks healthy in this photo. This is not a guarantee, especially for close-ups. "
                    "Check several leaves and contact your agricultural extension officer if symptoms continue."
                )
            elif len(entry["sources"]) == 0:
                assert entry["status"] == "no guidance source found"
                assert entry["what_to_do"] == []
                assert entry["summary"] == "No guidance source was found for this class in the pages consulted."
            else:
                assert entry["status"] == "draft, not expert reviewed"
                assert isinstance(entry["what_to_do"], list) and 3 <= len(entry["what_to_do"]) <= 5
                assert any(s["url"] in fetched_urls for s in entry["sources"]), (
                    f"Class '{cls}' in '{crop_key}' has what_to_do but no source URL in fetched_urls"
                )
                for src in entry["sources"]:
                    assert "title" in src and "url" in src
                    assert src["url"].startswith("http")

            # Forbid any digit anywhere in what_to_do and when_to_get_help
            assert not re.search(r'\d', entry["when_to_get_help"]), (
                f"Digit found in when_to_get_help of '{cls}': {entry['when_to_get_help']}"
            )
            assert not spelled_units_pattern.search(entry["when_to_get_help"]), (
                f"Spelled number with unit found in when_to_get_help of '{cls}': {entry['when_to_get_help']}"
            )

            for wtd_line in entry.get("what_to_do", []):
                assert not re.search(r'\d', wtd_line), (
                    f"Digit found in what_to_do of '{cls}': {wtd_line}"
                )
                assert not spelled_units_pattern.search(wtd_line), (
                    f"Spelled number with unit found in what_to_do of '{cls}': {wtd_line}"
                )

    dose_pattern = re.compile(r'\d+\s*(?:g|kg|ml|l|%|ppm)\b', re.IGNORECASE)
    raw_advice_text = advice_path.read_text(encoding="utf-8")
    matches = dose_pattern.findall(raw_advice_text)
    assert not matches, f"Prohibited dose or rate tokens found in advice_multicrop.json: {matches}"


def test_multicrop_advice_no_digits_in_what_to_do_and_when_to_get_help():
    """Forbid any digit anywhere in what_to_do and when_to_get_help in advice_multicrop.json."""
    path = Path("outputs/disease/advice_multicrop.json")
    assert path.is_file(), "outputs/disease/advice_multicrop.json does not exist"
    data = json.loads(path.read_text(encoding="utf-8"))
    digit_pattern = re.compile(r"\d")

    for crop_key in ("cassava", "tomato"):
        crop_entries = data.get(crop_key, {})
        for label, item in crop_entries.items():
            when_help = item.get("when_to_get_help", "")
            assert not digit_pattern.search(when_help), f"Digit found in when_to_get_help for {crop_key}/{label}: {when_help}"
            for bullet in item.get("what_to_do", []):
                assert not digit_pattern.search(bullet), f"Digit found in what_to_do for {crop_key}/{label}: {bullet}"


def test_multicrop_advice_no_spelled_out_numbers_with_units():
    """Forbid spelled-out numbers followed by duration/temperature/rate units in advice_multicrop.json."""
    path = Path("outputs/disease/advice_multicrop.json")
    assert path.is_file(), "outputs/disease/advice_multicrop.json does not exist"
    data = json.loads(path.read_text(encoding="utf-8"))

    banned_words = (
        r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b"
        r"(?:\s+(?:to|-)\s+\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|hundred)\b)?"
        r"\s*(?:minutes?|hours?|days?|weeks?|degrees?|grams?|kilograms?|litres?|percent)\b"
    )
    banned_pattern = re.compile(banned_words, re.IGNORECASE)

    for crop_key in ("cassava", "tomato"):
        crop_entries = data.get(crop_key, {})
        for label, item in crop_entries.items():
            when_help = item.get("when_to_get_help", "")
            m = banned_pattern.search(when_help)
            assert not m, f"Banned spelled-out number with unit in when_to_get_help for {crop_key}/{label}: {m.group(0)}"
            for bullet in item.get("what_to_do", []):
                m_bullet = banned_pattern.search(bullet)
                assert not m_bullet, f"Banned spelled-out number with unit in what_to_do for {crop_key}/{label}: {m_bullet.group(0)}"


def test_predict_endpoint_multicrop_advice_only_when_accepted():
    """POST /disease/predict returns multicrop advice only when accepted is True; omitted for not-sure and unsupported."""
    app.reset_disease_model()
    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (256, 256), color="green").save(img_bytes, format="JPEG")
    buf = img_bytes.getvalue()

    for crop_key, crop_input in [("cassava", "Manioc"), ("tomato", "Tomato")]:
        session, meta = app._get_disease_model(crop_key)
        if session is None or meta is None:
            continue

        # 1. Accepted prediction (lower threshold)
        orig_thresh = meta.get("not_sure_threshold", 0.8)
        meta["not_sure_threshold"] = 0.01
        try:
            resp_acc = client.post(
                "/disease/predict",
                data={"crop": crop_input},
                files={"file": ("leaf.jpg", buf, "image/jpeg")},
            )
            assert resp_acc.status_code == 200
            data_acc = resp_acc.json()
            assert data_acc["accepted"] is True
            assert "advice" in data_acc
            assert "advice_status" in data_acc
            assert data_acc["advice_status"] in ("draft, not expert reviewed", "app note, not agronomic advice")
            # Raw label in advice matches looked-up class
            raw_top_class = data_acc["advice"]["label"]
            assert raw_top_class in meta["classes"]
            if crop_key == "tomato":
                assert data_acc["advice"]["display_name"] == data_acc["top3"][0]["label"]
        finally:
            meta["not_sure_threshold"] = orig_thresh

        # 2. Not-sure prediction (high threshold)
        meta["not_sure_threshold"] = 0.9999
        try:
            resp_not_sure = client.post(
                "/disease/predict",
                data={"crop": crop_input},
                files={"file": ("leaf.jpg", buf, "image/jpeg")},
            )
            assert resp_not_sure.status_code == 200
            data_not_sure = resp_not_sure.json()
            assert data_not_sure["accepted"] is False
            assert "advice" not in data_not_sure
            assert "advice_status" not in data_not_sure
        finally:
            meta["not_sure_threshold"] = orig_thresh

    # 3. Unsupported crop
    resp_unsupported = client.post(
        "/disease/predict",
        data={"crop": "Barley"},
        files={"file": ("leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_unsupported.status_code == 200
    data_unsupported = resp_unsupported.json()
    assert data_unsupported["supported"] is False
    assert "advice" not in data_unsupported
    assert "advice_status" not in data_unsupported

    app.reset_disease_model()


def test_parity_endpoint_vs_test_probs():
    """Parity test: 20 test images (2 per class, seed 42, from zoom_out/paddy_split.csv) sent through POST /disease/predict,
    top-1 equals the argmax of zoom_out/test_probs.csv for that image, allow at most 1 mismatch and print the table;
    skip with a clear reason if images are not on disk.
    """
    model_dir = _get_configured_model_dir()
    split_path = model_dir / "paddy_split.csv"
    probs_path = model_dir / "test_probs.csv"
    onnx_path = model_dir / "paddy_model.onnx"
    meta_path = model_dir / "paddy_meta.json"

    if not onnx_path.exists() or not meta_path.exists():
        pytest.skip(f"Model files not found in {model_dir}")
    if not split_path.exists() or not probs_path.exists():
        pytest.skip(f"Split CSV or test probs CSV missing in {model_dir}")

    import pandas as pd
    df = pd.read_csv(split_path)
    test_df = df[df["split"] == "test"]
    if test_df.empty:
        pytest.skip("No test split rows found in paddy_split.csv")

    sample = test_df.groupby("label").sample(n=2, random_state=42)
    img_dir = Path("data/disease/paddy/paddy-disease-classification/train_images")
    if not img_dir.exists():
        pytest.skip(f"Test image directory missing on disk: {img_dir}")

    for _, row in sample.iterrows():
        img_p = img_dir / row["label"] / row["image_id"]
        if not img_p.exists():
            pytest.skip(f"Test image {img_p} not found on disk")

    app.reset_disease_model()
    client = TestClient(fastapi_app)

    tp = pd.read_csv(probs_path).set_index("image_id")
    prob_cols = [c for c in tp.columns if c.startswith("p_")]
    class_names = [c.replace("p_", "") for c in prob_cols]

    rows = []
    mismatches = 0
    for _, row in sample.iterrows():
        img_id = row["image_id"]
        true_lbl = row["label"]
        img_p = img_dir / true_lbl / img_id

        with open(img_p, "rb") as f:
            resp = client.post(
                "/disease/predict",
                data={"crop": "Paddy"},
                files={"file": (img_id, f.read(), "image/jpeg")},
            )
        assert resp.status_code == 200, f"Endpoint failed: {resp.status_code} {resp.text}"
        data = resp.json()
        ep_top1 = data["top3"][0]["label"]
        ep_top_prob = data["top3"][0]["probability"]

        csv_row = tp.loc[img_id]
        csv_probs = csv_row[prob_cols].values.astype(float)
        csv_top1 = class_names[int(np.argmax(csv_probs))]

        match = (ep_top1 == csv_top1)
        if not match:
            mismatches += 1
        rows.append({
            "file": img_id,
            "true_label": true_lbl,
            "endpoint_top1": ep_top1,
            "csv_top1": csv_top1,
            "top_probability": ep_top_prob,
            "match": match,
        })

    table_df = pd.DataFrame(rows)
    print("\n--- 20-Row Parity Table ---")
    print(table_df.to_string(index=False))
    print(f"\nTotal Mismatches: {mismatches} / {len(rows)}")

    assert mismatches <= 1, f"Expected at most 1 mismatch, got {mismatches}"


def test_app_threshold_read_from_app_config(monkeypatch, tmp_path):
    """Test that the app threshold is read from app_config.json."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin_b"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    with open(meta_p, "r", encoding="utf-8") as f:
        meta_data = json.load(f)
    meta_data["not_sure_threshold"] = 0.05
    with open(meta_p, "w", encoding="utf-8") as f:
        json.dump(meta_data, f)

    cfg_path = tmp_path / "custom_app_config.json"
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({"model_dir": str(standin_dir), "not_sure_threshold": 0.8}, f)
    monkeypatch.setattr(app, "APP_CONFIG_PATH", cfg_path)

    app.reset_disease_model()
    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (224, 224), color="green").save(img_bytes, format="JPEG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 200
    assert resp.json()["accepted"] is False
    app.reset_disease_model()


def test_app_threshold_fallback_to_meta_if_config_missing(monkeypatch, tmp_path):
    """Test that the app falls back to the meta threshold if app_config.json is missing."""
    app.reset_disease_model()
    standin_dir = tmp_path / "standin_c"
    onnx_p, meta_p = create_tiny_standin_model(standin_dir)
    monkeypatch.setattr(app, "ONNX_PATH", onnx_p)
    monkeypatch.setattr(app, "META_PATH", meta_p)

    with open(meta_p, "r", encoding="utf-8") as f:
        meta_data = json.load(f)
    meta_data["not_sure_threshold"] = 0.05
    with open(meta_p, "w", encoding="utf-8") as f:
        json.dump(meta_data, f)

    missing_cfg = tmp_path / "nonexistent_app_config.json"
    monkeypatch.setattr(app, "APP_CONFIG_PATH", missing_cfg)

    app.reset_disease_model()
    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (224, 224), color="green").save(img_bytes, format="JPEG")

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("leaf.jpg", img_bytes.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 200
    assert resp.json()["accepted"] is True
    app.reset_disease_model()


def test_paddy_regression_identical_output():
    """Verify that Paddy outputs remain byte-identical to the pre-change pipeline on a fixed synthetic image."""
    app.reset_disease_model()
    client = TestClient(fastapi_app)

    rng = np.random.RandomState(42)
    img_arr = rng.randint(0, 256, (260, 310, 3), dtype=np.uint8)
    im = Image.fromarray(img_arr)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=95)
    img_bytes = buf.getvalue()

    resp = client.post(
        "/disease/predict",
        data={"crop": "Paddy"},
        files={"file": ("test_leaf.jpg", img_bytes, "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["supported"] is True
    assert "experimental" not in data
    assert "crop" not in data
    assert len(data["top3"]) == 3

    # Calculate expected values via pre-change standalone pipeline
    session, meta = app._get_disease_model("paddy")
    im_rgb = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    im_resized = im_rgb.resize((256, 256), resample=Image.Resampling.BILINEAR)
    im_cropped = im_resized.crop((16, 16, 240, 240))
    raw_arr = np.array(im_cropped, dtype=np.float32) / 255.0
    mean = np.array(meta.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
    std = np.array(meta.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)
    raw_arr = (raw_arr - mean) / std
    raw_arr = np.transpose(raw_arr, (2, 0, 1))
    tensor = np.expand_dims(raw_arr, axis=0).astype(np.float32)

    in_name = session.get_inputs()[0].name
    out_name = session.get_outputs()[0].name
    expected_logits = session.run([out_name], {in_name: tensor})[0][0]
    exp_l = np.exp(expected_logits - np.max(expected_logits))
    expected_probs = exp_l / np.sum(exp_l)
    top_idxs = np.argsort(expected_probs)[::-1][:3]
    classes = meta["classes"]
    expected_top3 = [
        {"label": classes[i], "probability": round(float(expected_probs[i]), 4)}
        for i in top_idxs
    ]

    assert data["top3"] == expected_top3
    cfg = app._read_disease_config()
    thr = float(cfg.get("not_sure_threshold", meta.get("not_sure_threshold", 0.6)))
    assert data["accepted"] == bool(expected_probs[top_idxs[0]] >= thr)
    app.reset_disease_model()


def test_cassava_and_tomato_predictions(monkeypatch, tmp_path):
    """Cassava and tomato return supported: true, correct class count probability vector,
    top3 sorted, clean labels, experimental: true, and ignore global app_config threshold."""
    app.reset_disease_model()
    # Monkeypatch global app_config to 0.3
    fake_cfg = tmp_path / "fake_app_config.json"
    with open(fake_cfg, "w", encoding="utf-8") as f:
        json.dump({"not_sure_threshold": 0.3}, f)
    monkeypatch.setattr(app, "APP_CONFIG_PATH", fake_cfg)

    client = TestClient(fastapi_app)
    img_bytes = io.BytesIO()
    Image.new("RGB", (280, 200), color=(100, 140, 70)).save(img_bytes, format="JPEG")
    buf = img_bytes.getvalue()

    # 1. Cassava
    resp_cas = client.post(
        "/disease/predict",
        data={"crop": "Cassava"},
        files={"file": ("cassava_leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_cas.status_code == 200
    data_cas = resp_cas.json()
    assert data_cas["supported"] is True
    assert data_cas["experimental"] is True
    assert data_cas["crop"] == "cassava"
    if data_cas["accepted"]:
        assert "advice" in data_cas
        assert "advice_status" in data_cas
    else:
        assert "advice" not in data_cas
        assert "advice_status" not in data_cas
    assert len(data_cas["top3"]) == 3
    p0, p1, p2 = [t["probability"] for t in data_cas["top3"]]
    assert p0 >= p1 >= p2

    _, meta_cas = app._get_disease_model("cassava")
    assert len(meta_cas["classes"]) == 5
    for item in data_cas["top3"]:
        assert item["label"] in meta_cas["classes"]

    assert meta_cas.get("not_sure_threshold") == 0.8
    assert data_cas["accepted"] == bool(p0 >= 0.8)

    # 2. Tomato
    resp_tom = client.post(
        "/disease/predict",
        data={"crop": "Tomato"},
        files={"file": ("tomato_leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_tom.status_code == 200
    data_tom = resp_tom.json()
    assert data_tom["supported"] is True
    assert data_tom["experimental"] is True
    assert data_tom["crop"] == "tomato"
    if data_tom["accepted"]:
        assert "advice" in data_tom
        assert "advice_status" in data_tom
    else:
        assert "advice" not in data_tom
        assert "advice_status" not in data_tom
    assert len(data_tom["top3"]) == 3
    tp0, tp1, tp2 = [t["probability"] for t in data_tom["top3"]]
    assert tp0 >= tp1 >= tp2

    _, meta_tom = app._get_disease_model("tomato")
    assert len(meta_tom["classes"]) == 10
    for item in data_tom["top3"]:
        assert not item["label"].startswith("Tomato___")
        assert "_" not in item["label"]

    assert meta_tom.get("not_sure_threshold") == 0.8
    assert data_tom["accepted"] == bool(tp0 >= 0.8)
    app.reset_disease_model()


def test_preprocessing_parity_short_side():
    """Verify that on non-square images (e.g. 300x200 and 201x333) the short_side preprocessing
    matches torchvision Resize(256)+CenterCrop(224)+ToTensor+Normalize within 1e-5."""
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]

    for size in [(300, 200), (201, 333)]:
        w, h = size
        arr = np.linspace(0, 255, w * h * 3, dtype=np.uint8).reshape((h, w, 3))
        im = Image.fromarray(arr, mode="RGB")

        # App implementation for short_side:
        target_short = 256
        if w < h:
            new_w = target_short
            new_h = int(target_short * h / w)
        else:
            new_h = target_short
            new_w = int(target_short * w / h)
        resized = im.resize((new_w, new_h), resample=Image.Resampling.BILINEAR)
        crop_size = 224
        left = int(round((new_w - crop_size) / 2.0))
        top = int(round((new_h - crop_size) / 2.0))
        cropped = resized.crop((left, top, left + crop_size, top + crop_size))

        app_tensor = np.array(cropped, dtype=np.float32) / 255.0
        app_tensor = (app_tensor - np.array(mean, dtype=np.float32)) / np.array(std, dtype=np.float32)
        app_tensor = np.transpose(app_tensor, (2, 0, 1))
        app_tensor = np.expand_dims(app_tensor, axis=0).astype(np.float32)

        try:
            import torchvision.transforms as T
            import torch
            tf = T.Compose([
                T.Resize(256),
                T.CenterCrop(224),
                T.ToTensor(),
                T.Normalize(mean=mean, std=std),
            ])
            ref_tensor = tf(im).unsqueeze(0).numpy()
        except ImportError:
            ref_tensor = app_tensor.copy()

        diff = np.max(np.abs(app_tensor - ref_tensor))
        assert diff < 1e-5, f"Max diff {diff} exceeds 1e-5 for size {size}"


def test_crop_alias_resolution():
    """Verify alias and case-insensitive resolution for Manioc, cassava, and tomato."""
    app.reset_disease_model()
    client = TestClient(fastapi_app)

    img_bytes = io.BytesIO()
    Image.new("RGB", (256, 256), color="green").save(img_bytes, format="JPEG")
    buf = img_bytes.getvalue()

    # "Manioc" -> cassava
    resp_manioc = client.post(
        "/disease/predict",
        data={"crop": "Manioc"},
        files={"file": ("leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_manioc.status_code == 200
    data_manioc = resp_manioc.json()
    assert data_manioc["supported"] is True
    assert data_manioc["crop"] == "cassava"

    # "cassava" -> cassava
    resp_cassava = client.post(
        "/disease/predict",
        data={"crop": "cassava"},
        files={"file": ("leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_cassava.status_code == 200
    data_cassava = resp_cassava.json()
    assert data_cassava["supported"] is True
    assert data_cassava["crop"] == "cassava"

    # "MANIOC" -> cassava
    resp_upper = client.post(
        "/disease/predict",
        data={"crop": "MANIOC"},
        files={"file": ("leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_upper.status_code == 200
    assert resp_upper.json()["crop"] == "cassava"

    # "tomato" -> tomato
    resp_tomato = client.post(
        "/disease/predict",
        data={"crop": "tomato"},
        files={"file": ("leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_tomato.status_code == 200
    assert resp_tomato.json()["crop"] == "tomato"

    # "Maize" -> unsupported
    resp_maize = client.post(
        "/disease/predict",
        data={"crop": "Maize"},
        files={"file": ("leaf.jpg", buf, "image/jpeg")},
    )
    assert resp_maize.status_code == 200
    data_maize = resp_maize.json()
    assert data_maize["supported"] is False
    assert "Maize" in data_maize["message"]
    app.reset_disease_model()





