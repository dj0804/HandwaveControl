# inspect_model.py
import sys, traceback, joblib, pandas as pd, numpy as np, argparse, os

def find_estimator(obj):
    # try direct classifier attributes first
    for name in ("classes_", "predict", "predict_proba"):
        if hasattr(obj, name):
            return obj, f"direct ({type(obj).__name__})"
    # sklearn Pipeline
    if hasattr(obj, "named_steps"):
        for k,v in getattr(obj, "named_steps").items():
            if hasattr(v, "predict"):
                return v, f"pipeline.named_steps['{k}'] ({type(v).__name__})"
    # common wrapper keys/attrs
    for attr in ("estimator", "model", "clf"):
        if hasattr(obj, attr):
            v = getattr(obj, attr)
            if hasattr(v, "predict"):
                return v, f"attr.{attr} ({type(v).__name__})"
    # try dict-like
    try:
        if isinstance(obj, dict):
            for k,v in obj.items():
                if hasattr(v, "predict"):
                    return v, f"dict['{k}'] ({type(v).__name__})"
    except Exception:
        pass
    return None, None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/gesture_model.joblib", help="model file path")
    parser.add_argument("--data",  default="models/dataset2.csv", help="csv to sample features from")
    args = parser.parse_args()

    print("PWD:", os.getcwd(), flush=True)
    print("Model path:", args.model, flush=True)
    try:
        mdl = joblib.load(args.model)
        print("Loaded object type:", type(mdl), flush=True)
    except Exception as e:
        print("ERROR loading model:", file=sys.stdout, flush=True)
        traceback.print_exc()
        sys.exit(1)

    est, where = find_estimator(mdl)
    if est is None:
        print("Could NOT find estimator inside the loaded object. Dumping dir() of object:", flush=True)
        for line in dir(mdl):
            print("  ", line)
    else:
        print("Estimator found at:", where, "->", type(est), flush=True)
        # print key attrs
        for attr in ("classes_", "n_classes_", "n_features_in_", "feature_names_in_", "predict_proba"):
            if hasattr(est, attr):
                print(f" * {attr}:", getattr(est, attr))
        # print predict/proba presence
        print("Has predict:", hasattr(est, "predict"), " Has predict_proba:", hasattr(est, "predict_proba"), flush=True)

    # Inspect data CSV (safe)
    if os.path.exists(args.data):
        try:
            df_head = pd.read_csv(args.data, nrows=5)
            print("\nCSV columns (first 5 rows):", list(df_head.columns), flush=True)
            print(df_head.head().to_string(index=False), flush=True)
            # try to pick a single row of numeric features for model test
            row = None
            # try known label column names
            label_cols = [c for c in df_head.columns if c.lower() in ("label","gesture_label","gesture","y")]
            if len(label_cols)>0:
                lab = label_cols[0]
                print("Detected label column:", lab, flush=True)
                full = pd.read_csv(args.data, nrows=5000)
                # pick first row that isn't 'none' if exists
                sample = full.iloc[0]
                if lab in sample.index:
                    feat = sample.drop([lab]).astype(float, errors="ignore").values[:63]
                else:
                    feat = sample.astype(float, errors="ignore").values[:63]
            else:
                sample = df_head.iloc[0]
                feat = sample.astype(float, errors="ignore").values[:63]

            # ensure length matches
            feat = np.array(feat, dtype=float)
            print("\nSample feature vector length:", feat.shape, flush=True)

            if est is not None and hasattr(est, "predict"):
                try:
                    pred = est.predict([feat])
                    print("Predict on sample ->", pred, flush=True)
                except Exception:
                    print("Predict failed; traceback:", flush=True)
                    traceback.print_exc()
                if hasattr(est, "predict_proba"):
                    try:
                        proba = est.predict_proba([feat])
                        print("Predict_proba ->", proba, flush=True)
                    except Exception:
                        print("predict_proba failed; traceback:", flush=True)
                        traceback.print_exc()
            else:
                print("No usable estimator found to run predictions.", flush=True)
        except Exception:
            print("Error reading CSV or preparing sample:", flush=True)
            traceback.print_exc()
    else:
        print("CSV not found at", args.data, " — skipping data checks.", flush=True)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
