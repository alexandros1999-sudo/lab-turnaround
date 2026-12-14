"""Generate a repeatable specimen log and audit it with SQLite."""
import csv
from datetime import datetime, timedelta
from pathlib import Path
import random
import sqlite3


def simulate(n=2400):
    rng = random.Random(42)
    for i in range(n):
        bench, target = rng.choice([("Chemistry", 90), ("Haematology", 60)])
        start = datetime(2025, 4, 1) + timedelta(minutes=rng.randrange(30 * 1440))
        shift = "Day" if 8 <= start.hour < 20 else "Night"
        delay = 22 if bench == "Chemistry" and shift == "Night" else 0
        duration = round(target * rng.lognormvariate(-.42, .34)) + delay
        if i % 101 == 0:
            duration = -5
        end = None if i % 79 == 0 else str(start + timedelta(minutes=duration))
        row = (f"S{i:05d}", bench, shift, str(start), end, target)
        yield row
        if i % 151 == 0:
            yield row


def audit(rows):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE specimens(accession TEXT,bench TEXT,shift TEXT,received TEXT,released TEXT,target INT)")
    db.executemany("INSERT INTO specimens VALUES(?,?,?,?,?,?)", rows)
    db.executescript(Path(__file__).with_name("audit.sql").read_text())
    return db


def main():
    db = audit(simulate())
    out = Path("results")
    out.mkdir(exist_ok=True)
    queries = {"performance": "SELECT * FROM performance",
               "quality": "SELECT disposition,count(*) AS records FROM reviewed GROUP BY disposition",
               "daily": "SELECT day,bench,shift,count(*) AS n,sum(late) AS breaches FROM completed GROUP BY day,bench,shift"}
    for name, sql in queries.items():
        cursor = db.execute(sql)
        with (out / (name + ".csv")).open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow([column[0] for column in cursor.description])
            w.writerows(cursor)
    total, late = db.execute("SELECT count(*),sum(late) FROM completed").fetchone()
    bars = []
    for bench, shift, n, count, pct, p90 in db.execute(queries["performance"]):
        bars.append(f'<tr><th>{bench} · {shift}</th><td>{n}</td><td>{count}</td>'
                    f'<td><meter min="0" max="100" value="{pct}"></meter> {pct}%</td><td>{p90:g} min</td></tr>')
    issues = " · ".join(f"{n} {reason}" for reason, n in db.execute(queries["quality"]) if reason != "valid")
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Specimen turnaround audit</title><style>
    body{{font:16px/1.5 system-ui;color:#142f45;max-width:900px;margin:6% auto;padding:1rem}}
    h1{{font-size:2.1rem}}strong{{color:#006c64}}section{{overflow:auto}}
    table{{width:100%;text-align:left;border-collapse:collapse;white-space:nowrap}}
    td,th{{padding:1em .65em;border-bottom:1px solid #d7e1ea}}thead{{background:#e7f4f3}}
    meter{{width:110px}}p{{color:#40596e}}</style>
    <strong>APRIL 2025 &nbsp; / &nbsp; SIMULATED LABORATORY LOG</strong>
    <h1>Receipt to result release</h1><p><strong>{late:,} of {total:,}</strong> completed specimens exceeded
    the simulated target ({100*late/total:.1f}%). Chemistry allows 90 minutes and haematology 60.</p>
    <section><table><thead><tr><th>Bench and shift</th><th>Completed</th><th>Late</th><th>Late share</th>
    <th>90th percentile</th></tr></thead><tbody>{''.join(bars)}</tbody></table></section>
    <h2>Excluded rows</h2><p>{issues}</p><p>Pending specimens need a separate backlog review.
    The shift comes from the receipt time. A result released exactly at target counts as on time.</p></html>"""
    (out / "dashboard.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
