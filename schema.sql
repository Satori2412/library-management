-- ============================================================
-- LIBRARY MANAGEMENT SYSTEM - MySQL Schema
-- NEU-College of Technology | DATCOM Lab
-- ============================================================

-- Drop and recreate for a clean slate
DROP DATABASE IF EXISTS library_db;
CREATE DATABASE library_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE library_db;

-- ============================================================
-- TABLE STRUCTURES
-- ============================================================

CREATE TABLE IF NOT EXISTS Categories (
    CategoryID   INT          AUTO_INCREMENT PRIMARY KEY,
    CategoryName VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Authors (
    AuthorID   INT          AUTO_INCREMENT PRIMARY KEY,
    AuthorName VARCHAR(150) NOT NULL
);

CREATE TABLE IF NOT EXISTS Books (
    BookID      INT          AUTO_INCREMENT PRIMARY KEY,
    BookName    VARCHAR(255) NOT NULL,
    AuthorID    INT          NOT NULL,
    PublishYear SMALLINT UNSIGNED NOT NULL,
    Quantity    INT          NOT NULL DEFAULT 0 CHECK (Quantity >= 0),
    Remaining   INT          NOT NULL DEFAULT 0 CHECK (Remaining >= 0),
    CategoryID  INT          NOT NULL,
    CONSTRAINT fk_book_author   FOREIGN KEY (AuthorID)   REFERENCES Authors(AuthorID)     ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_book_category FOREIGN KEY (CategoryID) REFERENCES Categories(CategoryID) ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS Readers (
    ReaderID    INT          AUTO_INCREMENT PRIMARY KEY,
    ReaderName  VARCHAR(150) NOT NULL,
    Address     VARCHAR(255),
    PhoneNumber VARCHAR(15)  NOT NULL UNIQUE,
    Email       VARCHAR(150) UNIQUE,
    RegisteredAt DATE        NOT NULL DEFAULT (CURDATE())
);

CREATE TABLE IF NOT EXISTS Borrowing (
    BorrowID    INT  AUTO_INCREMENT PRIMARY KEY,
    ReaderID    INT  NOT NULL,
    BookID      INT  NOT NULL,
    BorrowDate  DATE NOT NULL DEFAULT (CURDATE()),
    DueDate     DATE NOT NULL,
    ReturnDate  DATE DEFAULT NULL,
    Status      ENUM('borrowed','returned','overdue') NOT NULL DEFAULT 'borrowed',
    CONSTRAINT fk_borrow_reader FOREIGN KEY (ReaderID) REFERENCES Readers(ReaderID) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_borrow_book   FOREIGN KEY (BookID)   REFERENCES Books(BookID)     ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_due_date     CHECK (DueDate > BorrowDate),
    CONSTRAINT chk_return_date  CHECK (ReturnDate IS NULL OR ReturnDate >= BorrowDate)
);

-- ============================================================
-- INDEXES
-- ============================================================

CREATE INDEX idx_books_name       ON Books(BookName);
CREATE INDEX idx_books_author     ON Books(AuthorID);
CREATE INDEX idx_books_category   ON Books(CategoryID);
CREATE INDEX idx_readers_phone    ON Readers(PhoneNumber);
CREATE INDEX idx_borrow_reader    ON Borrowing(ReaderID);
CREATE INDEX idx_borrow_book      ON Borrowing(BookID);
CREATE INDEX idx_borrow_status    ON Borrowing(Status);
CREATE INDEX idx_borrow_duedate   ON Borrowing(DueDate);

-- ============================================================
-- VIEWS
-- ============================================================

-- Full book details with remaining copies
CREATE OR REPLACE VIEW vw_BookDetails AS
SELECT
    b.BookID,
    b.BookName,
    a.AuthorName,
    c.CategoryName,
    b.PublishYear,
    b.Quantity        AS TotalCopies,
    b.Remaining       AS RemainingCopies,
    (b.Quantity - b.Remaining) AS BorrowedCopies
FROM Books b
JOIN Authors    a ON b.AuthorID   = a.AuthorID
JOIN Categories c ON b.CategoryID = c.CategoryID;

-- Active borrowings (not yet returned)
CREATE OR REPLACE VIEW vw_ActiveBorrowings AS
SELECT
    br.BorrowID,
    r.ReaderName,
    r.PhoneNumber,
    b.BookName,
    br.BorrowDate,
    br.DueDate,
    DATEDIFF(CURDATE(), br.DueDate) AS DaysOverdue
FROM Borrowing br
JOIN Readers r ON br.ReaderID = r.ReaderID
JOIN Books   b ON br.BookID   = b.BookID
WHERE br.ReturnDate IS NULL;

-- Overdue books
CREATE OR REPLACE VIEW vw_OverdueBooks AS
SELECT
    br.BorrowID,
    r.ReaderName,
    r.PhoneNumber,
    b.BookName,
    br.BorrowDate,
    br.DueDate,
    DATEDIFF(CURDATE(), br.DueDate) AS DaysOverdue
FROM Borrowing br
JOIN Readers r ON br.ReaderID = r.ReaderID
JOIN Books   b ON br.BookID   = b.BookID
WHERE br.ReturnDate IS NULL
  AND br.DueDate < CURDATE();

-- Reader borrowing summary
CREATE OR REPLACE VIEW vw_ReaderSummary AS
SELECT
    r.ReaderID,
    r.ReaderName,
    r.PhoneNumber,
    COUNT(br.BorrowID)                                             AS TotalBorrowed,
    SUM(CASE WHEN br.ReturnDate IS NULL THEN 1 ELSE 0 END)        AS CurrentlyBorrowing,
    SUM(CASE WHEN br.ReturnDate IS NULL
              AND br.DueDate < CURDATE() THEN 1 ELSE 0 END)       AS OverdueCount
FROM Readers r
LEFT JOIN Borrowing br ON r.ReaderID = br.ReaderID
GROUP BY r.ReaderID, r.ReaderName, r.PhoneNumber;

-- Remaining books report
CREATE OR REPLACE VIEW vw_RemainingBooks AS
SELECT
    b.BookID,
    b.BookName,
    a.AuthorName,
    c.CategoryName,
    b.Quantity    AS TotalCopies,
    b.Remaining   AS RemainingCopies,
    ROUND((b.Remaining / b.Quantity) * 100, 1) AS AvailabilityPct
FROM Books b
JOIN Authors    a ON b.AuthorID   = a.AuthorID
JOIN Categories c ON b.CategoryID = c.CategoryID
ORDER BY b.Remaining ASC;

-- ============================================================
-- USER DEFINED FUNCTIONS
-- ============================================================

DELIMITER $$

CREATE FUNCTION fn_IsOverdue(p_BorrowID INT)
RETURNS TINYINT(1)
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_Due    DATE;
    DECLARE v_Return DATE;
    SELECT DueDate, ReturnDate INTO v_Due, v_Return
    FROM Borrowing WHERE BorrowID = p_BorrowID;
    IF v_Return IS NOT NULL THEN
        RETURN 0;
    END IF;
    RETURN IF(CURDATE() > v_Due, 1, 0);
END$$

CREATE FUNCTION fn_OverdueDays(p_BorrowID INT)
RETURNS INT
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_Due    DATE;
    DECLARE v_Return DATE;
    SELECT DueDate, ReturnDate INTO v_Due, v_Return
    FROM Borrowing WHERE BorrowID = p_BorrowID;
    IF v_Return IS NOT NULL OR CURDATE() <= v_Due THEN
        RETURN 0;
    END IF;
    RETURN DATEDIFF(CURDATE(), v_Due);
END$$

CREATE FUNCTION fn_ReaderActiveCount(p_ReaderID INT)
RETURNS INT
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_Count INT;
    SELECT COUNT(*) INTO v_Count
    FROM Borrowing
    WHERE ReaderID = p_ReaderID AND ReturnDate IS NULL;
    RETURN v_Count;
END$$

DELIMITER ;

-- ============================================================
-- STORED PROCEDURES
-- ============================================================

DELIMITER $$

-- Borrow a book
CREATE PROCEDURE sp_BorrowBook(
    IN p_ReaderID  INT,
    IN p_BookID    INT,
    IN p_DueDate   DATE,
    OUT p_BorrowID INT,
    OUT p_Message  VARCHAR(255)
)
BEGIN
    DECLARE v_Remaining INT DEFAULT 0;
    DECLARE v_Active    INT DEFAULT 0;

    -- Check remaining copies
    SELECT Remaining INTO v_Remaining FROM Books WHERE BookID = p_BookID FOR UPDATE;

    IF v_Remaining IS NULL THEN
        SET p_Message = 'ERROR: Book not found.';
        SET p_BorrowID = -1;
    ELSEIF v_Remaining <= 0 THEN
        SET p_Message = 'ERROR: No copies available.';
        SET p_BorrowID = -1;
    ELSE
        -- Check reader limit (max 3 active borrows)
        SET v_Active = fn_ReaderActiveCount(p_ReaderID);
        IF v_Active >= 3 THEN
            SET p_Message = 'ERROR: Reader has reached the borrowing limit (3 books).';
            SET p_BorrowID = -1;
        ELSE
            INSERT INTO Borrowing (ReaderID, BookID, BorrowDate, DueDate)
            VALUES (p_ReaderID, p_BookID, CURDATE(), p_DueDate);
            SET p_BorrowID = LAST_INSERT_ID();
            SET p_Message  = CONCAT('SUCCESS: BorrowID=', p_BorrowID);
        END IF;
    END IF;
END$$

-- Return a book
CREATE PROCEDURE sp_ReturnBook(
    IN  p_BorrowID INT,
    OUT p_Message  VARCHAR(255)
)
BEGIN
    DECLARE v_BookID     INT;
    DECLARE v_ReturnDate DATE;

    SELECT BookID, ReturnDate INTO v_BookID, v_ReturnDate
    FROM Borrowing WHERE BorrowID = p_BorrowID FOR UPDATE;

    IF v_BookID IS NULL THEN
        SET p_Message = 'ERROR: Borrow record not found.';
    ELSEIF v_ReturnDate IS NOT NULL THEN
        SET p_Message = 'ERROR: Book already returned.';
    ELSE
        UPDATE Borrowing
        SET ReturnDate = CURDATE(), Status = 'returned'
        WHERE BorrowID = p_BorrowID;
        SET p_Message = CONCAT('SUCCESS: Book returned for BorrowID=', p_BorrowID);
    END IF;
END$$

-- Overdue report
CREATE PROCEDURE sp_OverdueReport()
BEGIN
    SELECT
        br.BorrowID,
        r.ReaderID,
        r.ReaderName,
        r.PhoneNumber,
        b.BookID,
        b.BookName,
        br.BorrowDate,
        br.DueDate,
        fn_OverdueDays(br.BorrowID) AS DaysOverdue
    FROM Borrowing br
    JOIN Readers r ON br.ReaderID = r.ReaderID
    JOIN Books   b ON br.BookID   = b.BookID
    WHERE br.ReturnDate IS NULL
      AND br.DueDate < CURDATE()
    ORDER BY DaysOverdue DESC;
END$$

-- Remaining books report
CREATE PROCEDURE sp_RemainingBooksReport()
BEGIN
    SELECT
        BookID,
        BookName,
        AuthorName,
        CategoryName,
        TotalCopies,
        RemainingCopies,
        BorrowedCopies,
        AvailabilityPct
    FROM vw_BookDetails
    ORDER BY RemainingCopies ASC;
END$$

DELIMITER ;

-- ============================================================
-- TRIGGERS
-- ============================================================

DELIMITER $$

-- Decrease Remaining when a book is borrowed
-- BEFORE INSERT so we can SET NEW.Status without touching the Borrowing table
CREATE TRIGGER trg_BeforeBorrowInsert
BEFORE INSERT ON Borrowing
FOR EACH ROW
BEGIN
    -- Decrement available copies
    UPDATE Books
    SET Remaining = Remaining - 1
    WHERE BookID = NEW.BookID;

    -- Auto-set status to overdue if due date is already past
    IF NEW.DueDate < CURDATE() THEN
        SET NEW.Status = 'overdue';
    END IF;
END$$

-- Increase Remaining when a book is returned
CREATE TRIGGER trg_AfterBorrowUpdate
AFTER UPDATE ON Borrowing
FOR EACH ROW
BEGIN
    IF OLD.ReturnDate IS NULL AND NEW.ReturnDate IS NOT NULL THEN
        UPDATE Books
        SET Remaining = Remaining + 1
        WHERE BookID = NEW.BookID;
    END IF;
END$$

DELIMITER ;

-- Auto-mark overdue records daily (event-based; requires Event Scheduler ON)
-- Single-statement DO clause: no custom DELIMITER needed
CREATE EVENT IF NOT EXISTS evt_MarkOverdue
ON SCHEDULE EVERY 1 DAY
STARTS CURRENT_TIMESTAMP
DO
    UPDATE Borrowing
    SET Status = 'overdue'
    WHERE ReturnDate IS NULL
      AND DueDate < CURDATE()
      AND Status = 'borrowed';
