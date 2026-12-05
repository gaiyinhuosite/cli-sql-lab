`sales(id, book_id, store, quantity, sold_on)` records sales. `book_id` points at `books.id`.

For each book, sum `quantity`. Return `title` and `total_qty`, sorted by `total_qty` descending and then `title` ascending.

Submit one `SELECT` (or `WITH`) statement.
