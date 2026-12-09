"""Preview expanded-data winners separately from the existing comparison app."""
import argparse
from pathlib import Path
import sys

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=ROOT / "models/comparison_top3_scaled_v1.joblib")
    parser.add_argument("--port", type=int, default=8521)
    args = parser.parse_args()
    if not args.model.is_file():
        raise SystemExit("Finish the expanded comparison before launching its preview.")
    import src.model_comparison as scoring
    scoring.MODEL_FILE = args.model.resolve()
    from app.comparison import app
    uvicorn.run(app, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
