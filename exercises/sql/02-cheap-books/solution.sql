SELECT title, price_cents
FROM books
WHERE price_cents < 3000
ORDER BY price_cents ASC, title ASC;
