-- (a) PENDING transfers older than one hour, with customer and recipient names.
SELECT
    t.id AS transfer_id,
    c.name AS customer_name,
    r.name AS recipient_name,
    t.amount,
    t.fee,
    t.total,
    t.status,
    t.created_at
FROM transfers AS t
JOIN customers AS c ON c.id = t.customer_id
JOIN recipients AS r
    ON r.id = t.recipient_id
   AND r.customer_id = t.customer_id
WHERE t.status = 'PENDING'
  AND t.created_at < datetime('now', '-1 hour')
ORDER BY t.created_at ASC;

-- (b) Total transfer amount and fees per customer for the current month.
-- Values are in cents; divide by 100 when displaying as USD.
SELECT
    c.id AS customer_id,
    c.name AS customer_name,
    COALESCE(SUM(t.amount), 0) AS total_amount_cents,
    COALESCE(SUM(t.fee), 0) AS total_fees_cents
FROM customers AS c
JOIN transfers AS t ON t.customer_id = c.id
WHERE t.created_at >= datetime('now', 'start of month')
  AND t.created_at < datetime('now', 'start of month', '+1 month')
GROUP BY c.id, c.name
ORDER BY total_amount_cents DESC;

-- (c) Customers who have never sent a transfer.
SELECT c.id, c.name, c.email
FROM customers AS c
WHERE NOT EXISTS (
    SELECT 1
    FROM transfers AS t
    WHERE t.customer_id = c.id
)
ORDER BY c.name;
