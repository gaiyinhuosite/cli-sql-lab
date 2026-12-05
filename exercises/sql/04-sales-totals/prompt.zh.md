表 `sales(id, book_id, store, quantity, sold_on)` 是销售记录，`book_id` 指向 `books.id`。

统计每一本书卖掉的册数（`quantity` 之和）。输出 `title`、`total_qty`。按 `total_qty` 降序，册数相同再按 `title` 升序。

只提交一条 `SELECT`（或 `WITH`）语句。
