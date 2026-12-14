-- A repeated accession is ambiguous. Quarantine every copy until reconciled.
CREATE VIEW reviewed AS
WITH staged AS (
 SELECT *, COUNT(*) OVER (PARTITION BY accession) AS copies,
        unixepoch(received) AS start_s, unixepoch(released) AS end_s
 FROM specimens
)
SELECT *, CASE
 WHEN accession IS NULL OR trim(accession)='' THEN 'missing ID'
 WHEN copies>1 THEN 'duplicate'
 WHEN start_s IS NULL THEN 'invalid receipt'
 WHEN released IS NULL THEN 'pending'
 WHEN end_s IS NULL OR end_s<start_s THEN 'invalid release'
 WHEN target IS NULL OR target<=0 THEN 'invalid target'
 ELSE 'valid' END AS disposition
FROM staged;

CREATE VIEW completed AS
SELECT accession, bench, shift, date(received) AS day, target,
       (end_s-start_s)/60.0 AS minutes,
       (end_s-start_s)>target*60 AS late
FROM reviewed WHERE disposition='valid';

-- The nearest-rank p90 is the first duration reaching the 90th percentile.
CREATE VIEW performance AS
WITH ordered AS (
 SELECT *,cume_dist() OVER (PARTITION BY bench,shift ORDER BY minutes) AS fraction
 FROM completed
)
SELECT bench,shift,count(*) AS n,sum(late) AS breaches,
       round(100.0*avg(late),1) AS breach_pct,
       min(minutes) FILTER (WHERE fraction>=0.9) AS p90
FROM ordered GROUP BY bench,shift ORDER BY breach_pct DESC;
