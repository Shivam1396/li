# Data Product Lineage & Reproducibility Registry

Traces which input files, transformation version and quality checks produced each dashboard metric.
Stack: **HTML + CSS + JavaScript** (green/white UI) · **Python/Flask** · **MongoDB** (pymongo).

## Run it
```
pip install -r requirements.txt
mongod                 # optional – if MongoDB is not running the app falls back to an in-memory mock
python make_data.py    # (optional) regenerate the 3 raw files
python app.py          # open http://localhost:5000
```
Env vars: `MONGO_URI` (default mongodb://localhost:27017), `MONGO_DB` (default lineage_registry).

## Steps
1. **Inputs** (`data/raw/`): `sales_online.csv`, `sales_store.csv`, `partner_api_response.json` (saved mock of an online API).
2. **Registry**: every file, script, table and report is an *asset* (Mongo `assets`): add / view / update / delete in the UI.
3. **Pipeline** (`pipeline.py`, v1.2.0): reads all active source assets → checks missing values, invalid entries
   (qty/price <= 0, bad dates, unknown region) and duplicate order_ids (also across files) → combines → saves
   `data/cleaned/cleaned_sales_<RUN>.csv`, `rejected_rows_<RUN>.csv` and a chart PNG in `reports/`.
4. **Run log** (Mongo `runs`): run time, source versions + checksums, transform version + checksum, rows in/out,
   missing/invalid/duplicates, validation status (PASS <=10% rejected, WARN <=25%, else FAIL), output paths, metrics.
5. **UI**: Dashboard (KPIs + 2 labelled charts), Assets CRUD, searchable Run History (update note / delete), Lineage Report per metric & run.

## Findings (RUN-001)
111 rows in → 102 clean rows out. Removed 3 missing, 4 invalid, 2 duplicates (8.1% rejected → PASS).
Total revenue ₹42,17,500; average order value ₹41,348; North is the top region (₹12,15,600), South the lowest (₹8,24,800).
