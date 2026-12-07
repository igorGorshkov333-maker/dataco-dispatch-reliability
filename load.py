import csv
import sqlite3
import sys
from datetime import datetime

fields = ("Order Id", "order date (DateOrders)", "shipping date (DateOrders)",
          "Days for shipping (real)", "Days for shipment (scheduled)",
          "Shipping Mode", "Order Status", "Delivery Status", "Order Region", "Market")


def load(db, source):
    rows = csv.DictReader(source)
    missing = (set(fields) | {"Order Item Id"}) - set(rows.fieldnames or [])
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    records, bad, errors, item_ids = {}, set(), [], {}
    for line, row in enumerate(rows, 2):
        key = (row.get(fields[0]) or "").strip()
        try:
            oid = int(key)
        except ValueError:
            errors.append((line, None, "invalid_order_id"))
            continue

        item = (row.get("Order Item Id") or "").strip()
        if not item.isdecimal():
            bad.add(oid)
            errors.append((line, oid, "invalid_item_id"))
            continue
        item = int(item)
        if item in item_ids:
            bad.update((oid, item_ids[item]))
            errors.append((line, oid, "duplicate_item_id"))
            continue
        item_ids[item] = oid

        values = tuple((row.get(k) or "").strip() for k in fields[1:])
        try:
            if not all(values):
                raise ValueError("missing_field")
            start, end = [datetime.strptime(s, "%m/%d/%Y %H:%M") for s in values[:2]]
            actual, plan = map(int, values[2:4])
            if end < start or min(actual, plan) < 0 or (end.date()-start.date()).days != actual:
                raise ValueError("invalid_interval")
            order = (start.isoformat(), end.isoformat(), actual, plan, *values[4:])
            if oid in records and order != records[oid][0]:
                raise ValueError("conflicting_lines")
            records[oid] = (order, records.get(oid, (None, 0))[1] + 1)
        except ValueError as exc:
            bad.add(oid)
            reason = str(exc)
            errors.append((line, oid, reason if reason in
                           {"missing_field", "invalid_interval", "conflicting_lines"}
                           else "invalid_value"))

    # Never overwrite an unrelated SQLite file.
    application_id = db.execute("PRAGMA application_id").fetchone()[0]
    existing = db.execute("SELECT count(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone()[0]
    if application_id != 1179797316 and (existing or application_id):
        raise ValueError("Choose a new SQLite file dedicated to Freight DataCo")
    db.execute("PRAGMA application_id=1179797316")
    db.executescript("""
      CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, placed TEXT, shipped TEXT,
        actual INTEGER, planned INTEGER, mode TEXT, status TEXT, delivery TEXT,
        region TEXT, market TEXT, lines INTEGER);
      CREATE TABLE IF NOT EXISTS exceptions(line INTEGER PRIMARY KEY, order_id INTEGER, reason TEXT);
      CREATE VIEW IF NOT EXISTS dispatch AS SELECT *, actual-planned AS delay FROM orders
        WHERE status NOT IN ('CANCELED','SUSPECTED_FRAUD') AND delivery <> 'Shipping canceled';
    """)
    with db:
        db.execute("DELETE FROM orders")
        db.execute("DELETE FROM exceptions")
        db.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       ((oid, *order, n) for oid, (order, n) in records.items() if oid not in bad))
        db.executemany("INSERT INTO exceptions VALUES (?,?,?)", errors)

    return db.execute("""SELECT count(*), sum(delay>0), sum(max(delay,0)),
                         round(100.0*avg(delay>0),2) FROM dispatch""").fetchone()


if __name__ == "__main__":
    with open(sys.argv[1], encoding="cp1252", newline="") as source:
        with sqlite3.connect(sys.argv[2]) as db:
            print(load(db, source))
