"""Build the minimal Phase 5 Colab input archive from the frozen splits."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import joblib
import numpy as np

from experiments.phase5.compare import DATA, MODELS, OUT, read, score
from src.language_predict import load_language
from src.semantic_encoder import Encoder


def main():
    rows = read("validation")
    blend = json.loads((MODELS / "blend.json").read_text())
    unified = load_language("unified")
    head = joblib.load(MODELS / (blend["head"] + ".joblib"))
    encoder = Encoder(MODELS.parent / "semantic_encoder")
    classes = unified.classes_
    np.testing.assert_array_equal(classes, head.classes_)
    weight = blend["encoder_weight"]
    probabilities = (
        (1 - weight) * unified.predict_proba(rows[:, 0])
        + weight * head.predict_proba(encoder.encode(rows[:, 0]))
    )
    result = score("colab_pilot", rows, probabilities, classes, 0)
    expected = json.loads((OUT / f"blend{round(weight * 100)}.json").read_text(encoding="utf8"))
    np.testing.assert_allclose(result, expected["macro_f1"], atol=1e-12, rtol=0)
    pilot = {
        "blend": blend,
        "labels": classes.tolist(),
        "rows": [
            {"index": i, "row": row.tolist(), "probabilities": probs.tolist()}
            for i, (row, probs) in enumerate(zip(rows, probabilities))
        ],
    }
    files = {name: (DATA / name).read_bytes() for name in ("train.json", "validation.json")}
    files["pilot_predictions.json"] = json.dumps(pilot, ensure_ascii=False).encode("utf8")
    (OUT / "pilot_predictions.json").write_bytes(files["pilot_predictions.json"])
    manifest = {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}
    files["sha256.json"] = json.dumps(manifest, indent=2).encode("utf8")
    with ZipFile(OUT / "colab_inputs.zip", "w", compression=ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
        assert archive.testzip() is None
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
