-- Example SQL you can run with:
--   sqlite3 finance.db < queries.sql

-- 1) Monthly cashflow by account for August 2025
SELECT a.name AS account,
       SUM(CASE WHEN t.amount_cents >= 0 THEN t.amount_cents ELSE 0 END) AS income_cents,
       SUM(CASE WHEN t.amount_cents <  0 THEN -t.amount_cents ELSE 0 END) AS expense_cents,
       SUM(t.amount_cents) AS net_cents
  FROM transactions t
  JOIN accounts a ON a.id = t.account_id
 WHERE substr(t.date,1,7) = '2025-08'
 GROUP BY a.id, a.name
 ORDER BY a.name;

-- 2) Spend by category for a month
SELECT COALESCE(c.name, 'Uncategorized') AS category,
       SUM(CASE WHEN t.amount_cents < 0 THEN -t.amount_cents ELSE 0 END) AS spend_cents,
       COUNT(*) AS tx_count
  FROM transactions t
  LEFT JOIN categories c ON c.id = t.category_id
 WHERE substr(t.date,1,7) = '2025-08'
 GROUP BY c.id, category
 HAVING spend_cents > 0
 ORDER BY spend_cents DESC;

-- 3) Biggest payees
SELECT t.payee AS payee,
       SUM(CASE WHEN t.amount_cents < 0 THEN -t.amount_cents ELSE 0 END) AS spend_cents,
       COUNT(*) AS tx_count
  FROM transactions t
 WHERE t.payee IS NOT NULL AND t.payee != ''
 GROUP BY t.payee
 HAVING spend_cents > 0
 ORDER BY spend_cents DESC
 LIMIT 10;
