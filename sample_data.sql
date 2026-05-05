-- ============================================================
-- LIBRARY MANAGEMENT SYSTEM - Sample Data
-- ============================================================

USE library_db;

-- Categories (8 records)
INSERT INTO Categories (CategoryName) VALUES
('Computer Science'),
('Mathematics'),
('Literature'),
('History'),
('Physics'),
('Economics'),
('Biology'),
('Philosophy');

-- Authors (10 records)
INSERT INTO Authors (AuthorName) VALUES
('Thomas H. Cormen'),
('Robert C. Martin'),
('Donald E. Knuth'),
('George Orwell'),
('Yuval Noah Harari'),
('Stephen Hawking'),
('Adam Smith'),
('Charles Darwin'),
('Plato'),
('Nguyen Du');

-- Books (10 records) — Remaining = Quantity initially (triggers will manage decrements)
INSERT INTO Books (BookName, AuthorID, PublishYear, Quantity, Remaining, CategoryID) VALUES
('Introduction to Algorithms',         1, 2009, 5, 5, 1),
('Clean Code',                         2, 2008, 4, 4, 1),
('The Art of Computer Programming',    3, 1968, 3, 3, 1),
('Nineteen Eighty-Four',               4, 1949, 6, 6, 3),
('Sapiens: A Brief History',           5, 2011, 5, 5, 4),
('A Brief History of Time',            6, 1988, 4, 4, 5),
('The Wealth of Nations',              7, 1776, 3, 3, 6),
('On the Origin of Species',           8, 1859, 3, 3, 7),
('The Republic',                       9, 2000, 4, 4, 8),
('The Tale of Kieu',                  10, 1820, 7, 7, 3);

-- Readers (10 records)
INSERT INTO Readers (ReaderName, Address, PhoneNumber, Email, RegisteredAt) VALUES
('Nguyen Van An',    '12 Giai Phong, Hanoi',        '0901234561', 'an.nguyen@email.com',    '2024-01-10'),
('Tran Thi Bich',   '45 Le Duan, Hanoi',            '0901234562', 'bich.tran@email.com',    '2024-02-15'),
('Le Minh Cuong',   '8 Tran Hung Dao, HCM City',    '0901234563', 'cuong.le@email.com',     '2024-03-01'),
('Pham Thi Dung',   '21 Nguyen Hue, Da Nang',       '0901234564', 'dung.pham@email.com',    '2024-03-20'),
('Hoang Van Em',    '5 Dinh Tien Hoang, Hanoi',     '0901234565', 'em.hoang@email.com',     '2024-04-05'),
('Vu Thi Phuong',   '33 Phan Chu Trinh, Hue',       '0901234566', 'phuong.vu@email.com',    '2024-04-18'),
('Dang Quoc Hung',  '17 Ly Thuong Kiet, Hanoi',     '0901234567', 'hung.dang@email.com',    '2024-05-02'),
('Bui Thi Lan',     '9 Tran Phu, Nha Trang',        '0901234568', 'lan.bui@email.com',      '2024-05-30'),
('Do Van Minh',     '62 Ba Trieu, Hanoi',            '0901234569', 'minh.do@email.com',      '2024-06-12'),
('Nguyen Thi Ngoc', '3 Pham Ngoc Thach, HCM City',  '0901234570', 'ngoc.nguyen@email.com',  '2024-07-01');

-- Borrowing records (10 records — inserted manually to bypass trigger for sample data)
-- Note: Triggers will fire on insert, so Remaining will auto-decrement from 5/4/6... values above

INSERT INTO Borrowing (ReaderID, BookID, BorrowDate, DueDate, ReturnDate, Status) VALUES
(1,  1, '2025-03-01', '2025-03-15', '2025-03-14', 'returned'),  -- returned on time
(2,  2, '2025-03-05', '2025-03-19', '2025-03-20', 'returned'),  -- returned 1 day late
(3,  4, '2025-04-01', '2025-04-15', NULL,          'overdue'),  -- overdue
(4,  5, '2025-04-10', '2025-04-24', NULL,          'overdue'),  -- overdue
(5,  6, '2025-04-20', '2025-05-04', NULL,          'borrowed'), -- active
(6,  7, '2025-04-22', '2025-05-06', NULL,          'borrowed'), -- active
(7,  3, '2025-04-25', '2025-05-09', NULL,          'borrowed'), -- active
(8,  8, '2025-04-28', '2025-05-12', NULL,          'borrowed'), -- active
(9,  9, '2025-05-01', '2025-05-15', NULL,          'borrowed'), -- active
(10,10, '2025-05-02', '2025-05-16', '2025-05-03', 'returned'); -- returned early
