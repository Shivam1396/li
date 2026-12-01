"""Flask API + pages for the Data Product Lineage & Reproducibility Registry."""
import os
from datetime import datetime
from uuid import uuid4
from flask import Flask, jsonify, request, render_template, send_from_directory, abort
import db as dbmod
from pipeline import run_pipeline, BASE

app = Flask(__name__)
db = dbmod.get_db()

SEED_ASSETS = [
    ("sales_online.csv", "source", "v1.0", "data/raw/sales_online.csv", "Web Team"),
    ("sales_store.csv", "source", "v1.0", "data/raw/sales_store.csv", "Retail Ops"),
    ("partner_api_response.json", "source", "v1.0", "data/raw/partner_api_response.json", "Partner Mgmt"),
    ("pipeline.py", "transformation", "v1.2.0", "pipeline.py", "Data Team"),
    ("cleaned_sales (table)", "table", "latest", "data/cleaned/cleaned_sales_latest.csv", "Data Team"),
    ("Sales Dashboard", "report", "r1", "reports/", "BI Team"),
]

def new_asset(name, typ, version, location, owner, status="active"):
    return {"_id": "AST-" + uuid4().hex[:6].upper(), "name": name, "type": typ, "version": version,
            "location": location, "owner": owner, "status": status,
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M")}

if db.assets.count_documents({}) == 0:
    db.assets.insert_many([new_asset(*a) for a in SEED_ASSETS])
if db.runs.count_documents({}) == 0:
    run_pipeline(db, "system", "Initial seeded run")

@app.route("/")
def index():
    return render_template("index.html", mode=dbmod.MODE)

# ---------- Assets CRUD ----------
@app.get("/api/assets")
def assets_list():
    return jsonify(list(db.assets.find().sort("name", 1)))

@app.post("/api/assets")
def assets_add():
    d = request.json
    if not d.get("name") or not d.get("type"):
        return jsonify(error="Name and type are required"), 400
    a = new_asset(d["name"], d["type"], d.get("version", "v1.0"), d.get("location", ""), d.get("owner", ""))
    db.assets.insert_one(a)
    return jsonify(a), 201

@app.put("/api/assets/<aid>")
def assets_update(aid):
    d = {k: v for k, v in request.json.items() if k in ("name", "type", "version", "location", "owner", "status")}
    d["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    if db.assets.update_one({"_id": aid}, {"$set": d}).matched_count == 0:
        abort(404)
    return jsonify(db.assets.find_one({"_id": aid}))

@app.delete("/api/assets/<aid>")
def assets_delete(aid):
    db.assets.delete_one({"_id": aid})
    return jsonify(ok=True)

# ---------- Runs ----------
@app.get("/api/runs")
def runs_list():
    q, status = request.args.get("q", "").strip(), request.args.get("status", "")
    runs = list(db.runs.find().sort("_id", -1))
    if status:
        runs = [r for r in runs if r["validation_status"] == status]
    if q:
        ql = q.lower()
        runs = [r for r in runs if ql in " ".join([r["_id"], r["run_time"], r["transform_version"], r["notes"],
                r["triggered_by"], r["output_location"]] + [i["name"] + i["version"] for i in r["inputs"]]).lower()]
    return jsonify(runs)

@app.post("/api/runs")
def runs_start():
    d = request.json or {}
    try:
        return jsonify(run_pipeline(db, d.get("triggered_by", "analyst"), d.get("notes", ""))), 201
    except ValueError as e:
        return jsonify(error=str(e)), 400

@app.put("/api/runs/<rid>")
def runs_update(rid):
    d = request.json
    db.runs.update_one({"_id": rid}, {"$set": {"notes": d.get("notes", ""), "triggered_by": d.get("triggered_by", "analyst")}})
    return jsonify(db.runs.find_one({"_id": rid}))

@app.delete("/api/runs/<rid>")
def runs_delete(rid):
    db.runs.delete_one({"_id": rid})
    return jsonify(ok=True)

# ---------- Summaries ----------
@app.get("/api/summary")
def summary():
    runs = list(db.runs.find().sort("_id", 1))
    if not runs:
        return jsonify(total_runs=0, pass_rate=0, avg_reject_pct=0, latest=None, history=[])
    passed = sum(r["validation_status"] == "PASS" for r in runs)
    return jsonify(total_runs=len(runs), pass_rate=round(100 * passed / len(runs), 1),
                   avg_reject_pct=round(sum(r["reject_pct"] for r in runs) / len(runs), 1),
                   total_assets=db.assets.count_documents({}), latest=runs[-1],
                   history=[{"run": r["_id"], "rows_in": r["rows_in"], "rows_out": r["rows_out"],
                             "rejected": r["rows_rejected"]} for r in runs])

# ---------- Lineage ----------
METRICS = {"total_revenue": "Total Revenue (INR)", "order_count": "Order Count",
           "avg_order_value": "Average Order Value (INR)", "revenue_by_region": "Revenue by Region"}

@app.get("/api/lineage")
def lineage():
    metric, rid = request.args.get("metric", "total_revenue"), request.args.get("run_id")
    if metric not in METRICS:
        return jsonify(error="Unknown metric"), 400
    run = db.runs.find_one({"_id": rid}) if rid else (list(db.runs.find().sort("_id", -1).limit(1)) or [None])[0]
    if not run:
        return jsonify(error="No run found"), 404
    return jsonify(metric=metric, label=METRICS[metric], value=run["metrics"][metric], run=run,
                   chain=[{"stage": "Published metric", "detail": f"{METRICS[metric]} on Sales Dashboard"},
                          {"stage": "Output table", "detail": run["output_location"]},
                          {"stage": "Quality checks", "detail": f"{run['validation_status']} – {run['missing']} missing, "
                           f"{run['invalid']} invalid, {run['duplicates']} duplicates removed"},
                          {"stage": "Transformation", "detail": f"{run['transform_script']} {run['transform_version']} (checksum {run['transform_checksum']})"},
                          {"stage": "Source inputs", "detail": f"{len(run['inputs'])} files, {run['rows_in']} rows"}])

@app.get("/files/<path:p>")
def files(p):
    if not p.startswith(("data/", "reports/")):
        abort(404)
    return send_from_directory(BASE, p, as_attachment=not p.endswith(".png"))

if __name__ == "__main__":
    app.run(debug=False, port=5000)
