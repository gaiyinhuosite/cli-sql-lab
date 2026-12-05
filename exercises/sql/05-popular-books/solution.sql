SELECT books.title AS title, SUM(sales.quantity) AS total_qty
FROM books
JOIN sales ON sales.book_id = books.id
GROUP BY books.id, books.title
HAVING SUM(sales.quantity) >= 5
ORDER BY total_qty DESC, books.title ASC;
