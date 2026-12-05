-- Fictional bookstore shared by every SQL exercise. Titles and people are invented.

CREATE TABLE authors (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  country TEXT NOT NULL
);

CREATE TABLE books (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  author_id INTEGER NOT NULL REFERENCES authors(id),
  year INTEGER NOT NULL,
  pages INTEGER NOT NULL,
  price_cents INTEGER NOT NULL
);

CREATE TABLE sales (
  id INTEGER PRIMARY KEY,
  book_id INTEGER NOT NULL REFERENCES books(id),
  store TEXT NOT NULL,
  quantity INTEGER NOT NULL,
  sold_on TEXT NOT NULL
);

INSERT INTO authors (id, name, country) VALUES
  (1, 'Lin Xiahe', 'China'),
  (2, 'Zhou Qiming', 'China'),
  (3, 'Mara Ellison', 'UK'),
  (4, 'Omar Farid', 'Egypt');

INSERT INTO books (id, title, author_id, year, pages, price_cents) VALUES
  (1, 'Paper Boats', 1, 2018, 220, 2800),
  (2, 'Night Market', 1, 2021, 310, 4200),
  (3, 'Quiet Arrays', 2, 2019, 180, 2500),
  (4, 'River Index', 2, 2022, 260, 3600),
  (5, 'Glass Orchard', 3, 2016, 400, 5100),
  (6, 'Copper Maps', 3, 2020, 150, 1900),
  (7, 'Salt Grammar', 4, 2023, 275, 3300),
  (8, 'Blue Ledger', 4, 2015, 198, 2400);

INSERT INTO sales (id, book_id, store, quantity, sold_on) VALUES
  (1, 1, 'East', 2, '2024-01-05'),
  (2, 1, 'West', 1, '2024-02-11'),
  (3, 2, 'East', 4, '2024-03-02'),
  (4, 3, 'East', 1, '2024-01-20'),
  (5, 3, 'West', 2, '2024-04-08'),
  (6, 4, 'North', 5, '2024-05-01'),
  (7, 5, 'East', 1, '2024-02-02'),
  (8, 6, 'West', 3, '2024-06-09'),
  (9, 6, 'East', 2, '2024-06-12'),
  (10, 7, 'North', 4, '2024-07-01'),
  (11, 8, 'West', 1, '2024-03-18'),
  (12, 2, 'North', 2, '2024-08-03');
