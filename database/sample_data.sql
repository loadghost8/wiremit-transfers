-- Money is stored as integer cents: 10000 means USD 100.00.
INSERT OR IGNORE INTO customers (id, name, email) VALUES
    (1, 'John Moyo', 'john@example.com'),
    (2, 'Sarah Smith', 'sarah@example.com'),
    (3, 'David Brown', 'david@example.com'),
    (4, 'Lisa Jones', 'lisa@example.com');

INSERT OR IGNORE INTO recipients (id, customer_id, name, email) VALUES
    (1, 1, 'Peter Moyo', 'peter@example.com'),
    (2, 1, 'Mary Moyo', 'mary@example.com'),
    (3, 2, 'James Smith', 'james@example.com'),
    (4, 3, 'Grace Brown', 'grace@example.com');

INSERT OR IGNORE INTO transfers
    (id, customer_id, recipient_id, amount, fee, total, status, created_at)
VALUES
    (1, 1, 1, 10000, 300, 10300, 'PENDING', datetime('now', '-2 hours')),
    (2, 1, 2, 5000, 200, 5200, 'PAID', datetime('now', '-3 days')),
    (3, 1, 1, 20000, 600, 20600, 'FAILED', datetime('now', '-5 days')),
    (4, 1, 2, 1000, 200, 1200, 'CANCELLED', datetime('now', '-10 days')),
    (5, 2, 3, 50000, 1500, 51500, 'PENDING', datetime('now', '-3 hours')),
    (6, 2, 3, 7500, 225, 7725, 'PAID', datetime('now', '-1 day')),
    (7, 2, 3, 100000, 3000, 103000, 'PAID', datetime('now', '-15 days')),
    (8, 3, 4, 2500, 200, 2700, 'PENDING', datetime('now', '-30 minutes')),
    (9, 3, 4, 30000, 900, 30900, 'FAILED', datetime('now', '-20 days')),
    (10, 3, 4, 15000, 450, 15450, 'CANCELLED', datetime('now', '-2 days'));
