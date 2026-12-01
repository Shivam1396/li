"""Clean -> validate -> combine -> save, and log everything as a run in MongoDB."""
import os, json, time, hashlib
from datetime import datetime
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
TRANSFORM_VERSION = "v1.2.0"
REQUIRED = ["order_id", "order_date", "region", "product", "quantity", "unit_price"]
REGIONS = {"North", "South", "East", "West"}

def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()[:10]

def load(path):
    if path.endswith(".json"):
        return pd.DataFrame(json.load(open(path))["orders"])
    return pd.read_csv(path, dtype=str)

def run_pipeline(db, triggered_by="analyst", notes=""):
    t0 = time.time()
    n = db.runs.count_documents({}) + 1
    run_id = f"RUN-{n:03d}"
    frames, inputs, errors = [], [], []
    for a in db.assets.find({"type": "source", "status": "active"}):
        path = os.path.join(BASE, a["location"])
        if not os.path.exists(path):
            errors.append(f"{a['name']}: file not found"); continue
        df = load(path); df["source"] = a["name"]; frames.append(df)
        inputs.append({"asset_id": a["_id"], "name": a["name"], "version": a["version"],
                       "location": a["location"], "checksum": md5(path), "rows": len(df)})
    if not frames:
        raise ValueError("No readable active source assets. " + "; ".join(errors))

    df = pd.concat(frames, ignore_index=True)
    rows_in = len(df)
    df = df.replace(r"^\s*$", pd.NA, regex=True)

    # 1) missing values
    miss_mask = df[REQUIRED].isna().any(axis=1)
    rejected = df[miss_mask].assign(reject_reason="missing value")
    df = df[~miss_mask]
    # 2) invalid entries
    df = df.assign(quantity=pd.to_numeric(df.quantity, errors="coerce"),
                   unit_price=pd.to_numeric(df.unit_price, errors="coerce"),
                   order_date=pd.to_datetime(df.order_date, errors="coerce"))
    bad = (df.quantity.isna() | (df.quantity <= 0) | df.unit_price.isna() | (df.unit_price <= 0)
           | df.order_date.isna() | ~df.region.isin(REGIONS))
    rejected = pd.concat([rejected, df[bad].assign(reject_reason="invalid entry")])
    df = df[~bad]
    # 3) duplicates (same order_id, within or across files)
    dup = df.duplicated("order_id", keep="first")
    rejected = pd.concat([rejected, df[dup].assign(reject_reason="duplicate order_id")])
    df = df[~dup].copy()

    df["revenue"] = df.quantity * df.unit_price
    df["order_date"] = df.order_date.dt.strftime("%Y-%m-%d")
    counts = rejected.reject_reason.value_counts().to_dict()

    # save outputs
    out_rel, rej_rel, chart_rel = (f"data/cleaned/cleaned_sales_{run_id}.csv",
                                   f"data/cleaned/rejected_rows_{run_id}.csv", f"reports/chart_{run_id}.png")
    df.to_csv(os.path.join(BASE, out_rel), index=False)
    df.to_csv(os.path.join(BASE, "data/cleaned/cleaned_sales_latest.csv"), index=False)
    rejected.to_csv(os.path.join(BASE, rej_rel), index=False)

    by_region = df.groupby("region").revenue.sum().round(2).to_dict()
    metrics = {"total_revenue": round(float(df.revenue.sum()), 2), "order_count": int(len(df)),
               "avg_order_value": round(float(df.revenue.mean()), 2) if len(df) else 0,
               "revenue_by_region": by_region}
    try:  # static chart image for the written report
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 3.5))
        bars = ax.bar(by_region.keys(), by_region.values(), color="#1b7f4b")
        ax.bar_label(bars, fmt="%.0f", fontsize=8)
        ax.set(title=f"Revenue by region ({run_id})", xlabel="Region", ylabel="Revenue (INR)")
        fig.tight_layout(); fig.savefig(os.path.join(BASE, chart_rel), dpi=110); plt.close(fig)
    except Exception:
        chart_rel = ""

    rej_pct = 100 * len(rejected) / rows_in
    status = "PASS" if rej_pct <= 10 else "WARN" if rej_pct <= 25 else "FAIL"
    run = {"_id": run_id, "run_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "duration_s": round(time.time() - t0, 2), "triggered_by": triggered_by, "notes": notes,
           "transform_version": TRANSFORM_VERSION, "transform_script": "pipeline.py",
           "transform_checksum": md5(os.path.join(BASE, "pipeline.py")), "inputs": inputs,
           "rows_in": rows_in, "rows_out": len(df), "rows_rejected": len(rejected),
           "missing": counts.get("missing value", 0), "invalid": counts.get("invalid entry", 0),
           "duplicates": counts.get("duplicate order_id", 0), "reject_pct": round(rej_pct, 1),
           "validation_status": status, "output_location": out_rel, "rejected_location": rej_rel,
           "chart_location": chart_rel, "metrics": metrics, "errors": errors}
    db.runs.insert_one(run)
    return run
