"""
Library Management System - Python Application
NEU-College of Technology | DATCOM Lab
Uses SQLAlchemy ORM + mysql-connector-python driver
"""

# ── install dependencies ──────────────────────────────────────────────────────
# pip install sqlalchemy mysql-connector-python tabulate

from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import (
    Column, Date, Enum, ForeignKey, Index, Integer,
    String, create_engine, text,
)
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker
from tabulate import tabulate

# ─────────────────────────────────────────────────────────────────────────────
# 1.  DATABASE CONNECTION
# ─────────────────────────────────────────────────────────────────────────────

DB_USER     = os.getenv("DB_USER",     "lib_app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "AppUser@Lib#2025!")
DB_HOST     = os.getenv("DB_HOST",     "localhost")
DB_PORT     = int(os.getenv("DB_PORT", "3306"))
DB_NAME     = os.getenv("DB_NAME",     "library_db")

# Use URL.create() so special characters in password (@, #, !) are handled safely
DATABASE_URL = URL.create(
    drivername="mysql+mysqlconnector",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
    query={"charset": "utf8mb4"},
)

engine = create_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,       # verify connections before use
    echo=False,               # set True for SQL debug output
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# ─────────────────────────────────────────────────────────────────────────────
# 2.  ORM MODELS
# ─────────────────────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "Categories"

    CategoryID   = Column(Integer, primary_key=True, autoincrement=True)
    CategoryName = Column(String(100), nullable=False, unique=True)

    books = relationship("Book", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category id={self.CategoryID} name={self.CategoryName!r}>"


class Author(Base):
    __tablename__ = "Authors"

    AuthorID   = Column(Integer, primary_key=True, autoincrement=True)
    AuthorName = Column(String(150), nullable=False)

    books = relationship("Book", back_populates="author")

    def __repr__(self) -> str:
        return f"<Author id={self.AuthorID} name={self.AuthorName!r}>"


class Book(Base):
    __tablename__ = "Books"
    __table_args__ = (
        Index("idx_books_name",     "BookName"),
        Index("idx_books_author",   "AuthorID"),
        Index("idx_books_category", "CategoryID"),
    )

    BookID      = Column(Integer, primary_key=True, autoincrement=True)
    BookName    = Column(String(255), nullable=False)
    AuthorID    = Column(Integer, ForeignKey("Authors.AuthorID"),     nullable=False)
    PublishYear = Column(Integer, nullable=False)
    Quantity    = Column(Integer, nullable=False, default=0)
    Remaining   = Column(Integer, nullable=False, default=0)
    CategoryID  = Column(Integer, ForeignKey("Categories.CategoryID"), nullable=False)

    author      = relationship("Author",    back_populates="books")
    category    = relationship("Category",  back_populates="books")
    borrowings  = relationship("Borrowing", back_populates="book")

    def __repr__(self) -> str:
        return (
            f"<Book id={self.BookID} title={self.BookName!r} "
            f"remaining={self.Remaining}/{self.Quantity}>"
        )


class Reader(Base):
    __tablename__ = "Readers"
    __table_args__ = (
        Index("idx_readers_phone", "PhoneNumber"),
    )

    ReaderID     = Column(Integer, primary_key=True, autoincrement=True)
    ReaderName   = Column(String(150), nullable=False)
    Address      = Column(String(255))
    PhoneNumber  = Column(String(15), nullable=False, unique=True)
    Email        = Column(String(150), unique=True)
    RegisteredAt = Column(Date, nullable=False, default=date.today)

    borrowings = relationship("Borrowing", back_populates="reader")

    def __repr__(self) -> str:
        return f"<Reader id={self.ReaderID} name={self.ReaderName!r}>"


class Borrowing(Base):
    __tablename__ = "Borrowing"
    __table_args__ = (
        Index("idx_borrow_reader", "ReaderID"),
        Index("idx_borrow_book",   "BookID"),
        Index("idx_borrow_status", "Status"),
    )

    BorrowID   = Column(Integer, primary_key=True, autoincrement=True)
    ReaderID   = Column(Integer, ForeignKey("Readers.ReaderID"), nullable=False)
    BookID     = Column(Integer, ForeignKey("Books.BookID"),     nullable=False)
    BorrowDate = Column(Date, nullable=False, default=date.today)
    DueDate    = Column(Date, nullable=False)
    ReturnDate = Column(Date, default=None)
    Status     = Column(
        Enum("borrowed", "returned", "overdue"),
        nullable=False,
        default="borrowed",
    )

    reader = relationship("Reader", back_populates="borrowings")
    book   = relationship("Book",   back_populates="borrowings")

    def __repr__(self) -> str:
        return (
            f"<Borrowing id={self.BorrowID} reader={self.ReaderID} "
            f"book={self.BookID} status={self.Status!r}>"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 3.  HELPER UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def _divider(title: str = "", width: int = 65) -> None:
    if title:
        pad = (width - len(title) - 2) // 2
        print("=" * pad + f" {title} " + "=" * pad)
    else:
        print("=" * width)


import re

def _validate_phone(phone: str) -> bool:
    """Allow optional leading +, then 7-15 digits only."""
    return bool(re.fullmatch(r'\+?\d{7,15}', phone))


def _input_phone(prompt: str) -> str:
    """Keep prompting until a valid phone number is entered."""
    while True:
        phone = input(prompt).strip()
        if _validate_phone(phone):
            return phone
        print("  [ERROR] Invalid phone number. Use digits only (7-15 digits), optional leading +.")


def _input_phone_optional(prompt: str) -> Optional[str]:
    """For updates: empty = skip, otherwise validate before accepting."""
    while True:
        phone = input(prompt).strip()
        if phone == "":
            return None
        if _validate_phone(phone):
            return phone
        print("  [ERROR] Invalid phone number. Use digits only (7-15 digits), optional leading +.")


# ─────────────────────────────────────────────────────────────────────────────
# 4.  CATEGORY MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

def add_category(name: str) -> Category:
    with SessionLocal() as session:
        cat = Category(CategoryName=name)
        session.add(cat)
        session.commit()
        session.refresh(cat)
        print(f"[OK] Category added: {cat}")
        return cat


def list_categories() -> list[Category]:
    with SessionLocal() as session:
        cats = session.query(Category).order_by(Category.CategoryName).all()
        rows = [[c.CategoryID, c.CategoryName] for c in cats]
        _divider("CATEGORIES")
        print(tabulate(rows, headers=["ID", "Name"], tablefmt="grid"))
        return cats


# ─────────────────────────────────────────────────────────────────────────────
# 5.  AUTHOR MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

def add_author(name: str) -> Author:
    with SessionLocal() as session:
        author = Author(AuthorName=name)
        session.add(author)
        session.commit()
        session.refresh(author)
        print(f"[OK] Author added: {author}")
        return author


def list_authors() -> list[Author]:
    with SessionLocal() as session:
        authors = session.query(Author).order_by(Author.AuthorName).all()
        rows = [[a.AuthorID, a.AuthorName] for a in authors]
        _divider("AUTHORS")
        print(tabulate(rows, headers=["ID", "Name"], tablefmt="grid"))
        return authors


# ─────────────────────────────────────────────────────────────────────────────
# 6.  BOOK MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

def add_book(
    name: str,
    author_id: int,
    publish_year: int,
    quantity: int,
    category_id: int,
) -> Optional[Book]:
    with SessionLocal() as session:
        # Check for duplicate book name (case-insensitive)
        existing = session.query(Book).filter(
            Book.BookName.ilike(name)
        ).first()
        if existing:
            print(f"[ERROR] A book named '{existing.BookName}' (ID={existing.BookID}) already exists. Choose a different title.")
            return None
        # Validate AuthorID exists
        if not session.get(Author, author_id):
            print(f"[ERROR] AuthorID {author_id} does not exist. Use option 8 to see valid IDs.")
            return None
        # Validate CategoryID exists
        if not session.get(Category, category_id):
            print(f"[ERROR] CategoryID {category_id} does not exist. Use option 6 to see valid IDs.")
            return None
        book = Book(
            BookName=name,
            AuthorID=author_id,
            PublishYear=publish_year,
            Quantity=quantity,
            Remaining=quantity,
            CategoryID=category_id,
        )
        session.add(book)
        session.commit()
        session.refresh(book)
        print(f"[OK] Book added: {book}")
        return book


def edit_book(
    book_id: int,
    name: Optional[str] = None,
    quantity: Optional[int] = None,
    category_id: Optional[int] = None,
) -> None:
    with SessionLocal() as session:
        book = session.get(Book, book_id)
        if not book:
            print(f"[ERROR] Book ID {book_id} not found.")
            return
        if name:
            book.BookName = name
        if quantity is not None:
            diff = quantity - book.Quantity
            book.Quantity  = quantity
            book.Remaining = max(0, book.Remaining + diff)
        if category_id:
            book.CategoryID = category_id
        session.commit()
        print(f"[OK] Book updated: {book}")


def delete_book(book_id: int) -> None:
    with SessionLocal() as session:
        book = session.get(Book, book_id)
        if not book:
            print(f"[ERROR] Book ID {book_id} not found.")
            return
        active = (
            session.query(Borrowing)
            .filter(Borrowing.BookID == book_id, Borrowing.ReturnDate.is_(None))
            .count()
        )
        if active:
            print(f"[ERROR] Cannot delete: {active} active borrowing(s) exist.")
            return
        session.delete(book)
        session.commit()
        print(f"[OK] Book ID {book_id} deleted.")


def search_books(
    keyword: str = "",
    category_id: Optional[int] = None,
    author_id: Optional[int] = None,
) -> list[Book]:
    with SessionLocal() as session:
        q = (
            session.query(Book)
            .join(Author)
            .join(Category)
        )
        if keyword:
            q = q.filter(Book.BookName.ilike(f"%{keyword}%"))
        if category_id:
            q = q.filter(Book.CategoryID == category_id)
        if author_id:
            q = q.filter(Book.AuthorID == author_id)
        books = q.order_by(Book.BookName).all()
        rows = [
            [b.BookID, b.BookName, b.author.AuthorName,
             b.category.CategoryName, b.PublishYear,
             b.Quantity, b.Remaining]
            for b in books
        ]
        _divider("BOOK SEARCH RESULTS")
        print(tabulate(
            rows,
            headers=["ID", "Title", "Author", "Category", "Year", "Total", "Remaining"],
            tablefmt="grid",
        ))
        return books


# ─────────────────────────────────────────────────────────────────────────────
# 7.  READER MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

def register_reader(
    name: str,
    phone: str,
    address: str = "",
    email: str = "",
) -> Optional[Reader]:
    if not _validate_phone(phone):
        print("  [ERROR] Invalid phone number. Use digits only (7-15 digits), optional leading +.")
        return None
    with SessionLocal() as session:
        reader = Reader(
            ReaderName=name,
            PhoneNumber=phone,
            Address=address,
            Email=email or None,
            RegisteredAt=date.today(),
        )
        session.add(reader)
        session.commit()
        session.refresh(reader)
        print(f"[OK] Reader registered: {reader}")
        return reader


def update_reader(
    reader_id: int,
    name: Optional[str] = None,
    address: Optional[str] = None,
    phone: Optional[str] = None,
    email: Optional[str] = None,
) -> None:
    if phone and not _validate_phone(phone):
        print("  [ERROR] Invalid phone number. Use digits only (7-15 digits), optional leading +.")
        return
    with SessionLocal() as session:
        reader = session.get(Reader, reader_id)
        if not reader:
            print(f"[ERROR] Reader ID {reader_id} not found.")
            return
        if name:    reader.ReaderName  = name
        if address: reader.Address     = address
        if phone:   reader.PhoneNumber = phone
        if email:   reader.Email       = email
        session.commit()
        print(f"[OK] Reader updated: {reader}")


def list_readers() -> list[Reader]:
    with SessionLocal() as session:
        readers = session.query(Reader).order_by(Reader.ReaderName).all()
        rows = [
            [r.ReaderID, r.ReaderName, r.PhoneNumber, r.Address or "-", r.RegisteredAt]
            for r in readers
        ]
        _divider("READERS")
        print(tabulate(
            rows,
            headers=["ID", "Name", "Phone", "Address", "Registered"],
            tablefmt="grid",
        ))
        return readers


# ─────────────────────────────────────────────────────────────────────────────
# 8.  BORROW / RETURN MANAGEMENT (via Stored Procedures)
# ─────────────────────────────────────────────────────────────────────────────

def borrow_book(
    reader_id: int,
    book_id: int,
    loan_days: int = 14,
) -> Optional[int]:
    """Call sp_BorrowBook stored procedure and return BorrowID on success."""
    due_date = date.today() + timedelta(days=loan_days)
    with engine.begin() as conn:
        conn.execute(text("SET @borrow_id = 0, @msg = ''"))
        conn.execute(
            text(
                "CALL sp_BorrowBook(:reader, :book, :due, @borrow_id, @msg)"
            ),
            {"reader": reader_id, "book": book_id, "due": due_date},
        )
        result = conn.execute(
            text("SELECT @borrow_id AS borrow_id, @msg AS msg")
        ).fetchone()
    borrow_id = result.borrow_id
    msg       = result.msg
    print(f"[sp_BorrowBook] {msg}")
    return borrow_id if borrow_id > 0 else None


def return_book(borrow_id: int) -> bool:
    """Call sp_ReturnBook stored procedure."""
    with engine.begin() as conn:
        conn.execute(text("SET @msg = ''"))
        conn.execute(
            text("CALL sp_ReturnBook(:bid, @msg)"),
            {"bid": borrow_id},
        )
        result = conn.execute(text("SELECT @msg AS msg")).fetchone()
    msg = result.msg
    print(f"[sp_ReturnBook] {msg}")
    return msg.startswith("SUCCESS")


# ─────────────────────────────────────────────────────────────────────────────
# 9.  REPORTS
# ─────────────────────────────────────────────────────────────────────────────

def report_remaining_books() -> None:
    """Display remaining books using vw_BookDetails view."""
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT BookID, BookName, AuthorName, CategoryName, "
                "       TotalCopies, RemainingCopies, BorrowedCopies "
                "FROM vw_BookDetails "
                "ORDER BY RemainingCopies ASC"
            )
        ).fetchall()

    _divider("REMAINING BOOKS REPORT")
    if not rows:
        print("No books found.")
        return

    table_data = [
        [
            r.BookID,
            r.BookName[:35],
            r.AuthorName[:20],
            r.CategoryName[:15],
            r.TotalCopies,
            r.RemainingCopies,
            r.BorrowedCopies,
            f"{round(r.RemainingCopies / r.TotalCopies * 100, 1)}%" if r.TotalCopies else "0%"
        ]
        for r in rows
    ]
    print(tabulate(
        table_data,
        headers=["ID", "Title", "Author", "Category",
                 "Total", "Remaining", "Borrowed", "Avail%"],
        tablefmt="grid",
    ))
    total_copies    = sum(r.TotalCopies     for r in rows)
    total_remaining = sum(r.RemainingCopies for r in rows)
    total_borrowed  = sum(r.BorrowedCopies  for r in rows)
    print(f"\n  TOTALS — Copies: {total_copies}  |  "
          f"Remaining: {total_remaining}  |  Borrowed: {total_borrowed}")
    _divider()


def report_overdue_books() -> None:
    """Display overdue borrowings using sp_OverdueReport."""
    with engine.connect() as conn:
        rows = conn.execute(text("CALL sp_OverdueReport()")).fetchall()

    _divider("OVERDUE BOOKS REPORT")
    if not rows:
        print("No overdue books — great news!")
        _divider()
        return

    table_data = [
        [r.BorrowID, r.ReaderName, r.PhoneNumber,
         r.BookName[:35], r.BorrowDate, r.DueDate, r.DaysOverdue]
        for r in rows
    ]
    print(tabulate(
        table_data,
        headers=["BorrowID", "Reader", "Phone", "Book",
                 "Borrowed", "Due", "Days Overdue"],
        tablefmt="grid",
    ))
    _divider()


def report_active_borrowings() -> None:
    """Display all currently borrowed (not returned) books."""
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT BorrowID, ReaderName, PhoneNumber, BookName, "
                "       BorrowDate, DueDate, DaysOverdue "
                "FROM vw_ActiveBorrowings "
                "ORDER BY DueDate ASC"
            )
        ).fetchall()

    _divider("ACTIVE BORROWINGS")
    if not rows:
        print("No active borrowings.")
        _divider()
        return

    table_data = []
    for r in rows:
        days_overdue = r.DaysOverdue
        if days_overdue > 0:
            status    = f"OVERDUE +{days_overdue}d"
            days_left = "-"
        else:
            days_left = f"{abs(days_overdue)}d left"
            status    = "On time"
        table_data.append([
            r.BorrowID, r.ReaderName, r.PhoneNumber,
            r.BookName[:35], r.BorrowDate, r.DueDate,
            days_left, status
        ])

    print(tabulate(
        table_data,
        headers=["BorrowID", "Reader", "Phone", "Book",
                 "Borrowed", "Due", "Days Left", "Status"],
        tablefmt="grid",
    ))
    _divider()


def report_reader_summary() -> None:
    """Display borrowing statistics per reader."""
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT ReaderID, ReaderName, PhoneNumber, "
                "       TotalBorrowed, CurrentlyBorrowing, OverdueCount "
                "FROM vw_ReaderSummary "
                "ORDER BY TotalBorrowed DESC"
            )
        ).fetchall()

    _divider("READER BORROWING SUMMARY")
    table_data = [
        [r.ReaderID, r.ReaderName, r.PhoneNumber,
         r.TotalBorrowed, r.CurrentlyBorrowing, r.OverdueCount]
        for r in rows
    ]
    print(tabulate(
        table_data,
        headers=["ID", "Name", "Phone", "Total", "Active", "Overdue"],
        tablefmt="grid",
    ))
    _divider()


def report_overdue_books() -> None:
    """Display overdue borrowings using sp_OverdueReport."""
    with engine.connect() as conn:
        rows = conn.execute(text("CALL sp_OverdueReport()")).fetchall()

    _divider("OVERDUE BOOKS REPORT")
    if not rows:
        print("No overdue books — great news!")
        _divider()
        return

    table_data = [
        [r.BorrowID, r.ReaderName, r.PhoneNumber,
         r.BookName[:35], r.BorrowDate, r.DueDate, r.DaysOverdue]
        for r in rows
    ]
    print(tabulate(
        table_data,
        headers=["BorrowID", "Reader", "Phone", "Book",
                 "Borrowed", "Due", "Days Overdue"],
        tablefmt="grid",
    ))
    _divider()


def report_active_borrowings() -> None:
    """Display all currently borrowed (not returned) books."""
    with SessionLocal() as session:
        rows = session.execute(
            text(
                "SELECT BorrowID, ReaderName, PhoneNumber, BookName, "
                "       BorrowDate, DueDate, DaysOverdue "
                "FROM vw_ActiveBorrowings "
                "ORDER BY DueDate ASC"
            )
        ).fetchall()

    _divider("ACTIVE BORROWINGS")
    if not rows:
        print("No active borrowings.")
        _divider()
        return

    table_data = []
    for r in rows:
        days_overdue = r.DaysOverdue
        if days_overdue > 0:
            status      = f"OVERDUE +{days_overdue}d"
            days_left   = "-"
        else:
            days_left   = f"{abs(days_overdue)}d left"
            status      = "On time"
        table_data.append([
            r.BorrowID, r.ReaderName, r.PhoneNumber,
            r.BookName[:35], r.BorrowDate, r.DueDate,
            days_left, status
        ])

    print(tabulate(
        table_data,
        headers=["BorrowID", "Reader", "Phone", "Book",
                 "Borrowed", "Due", "Days Left", "Status"],
        tablefmt="grid",
    ))
    _divider()


def report_reader_summary() -> None:
    """Display borrowing statistics per reader."""
    with SessionLocal() as session:
        rows = session.execute(
            text(
                "SELECT ReaderID, ReaderName, PhoneNumber, "
                "       TotalBorrowed, CurrentlyBorrowing, OverdueCount "
                "FROM vw_ReaderSummary "
                "ORDER BY TotalBorrowed DESC"
            )
        ).fetchall()

    _divider("READER BORROWING SUMMARY")
    table_data = [
        [r.ReaderID, r.ReaderName, r.PhoneNumber,
         r.TotalBorrowed, r.CurrentlyBorrowing, r.OverdueCount]
        for r in rows
    ]
    print(tabulate(
        table_data,
        headers=["ID", "Name", "Phone", "Total", "Active", "Overdue"],
        tablefmt="grid",
    ))
    _divider()


# ─────────────────────────────────────────────────────────────────────────────
# 10.  INTERACTIVE CONSOLE MENU
# ─────────────────────────────────────────────────────────────────────────────

MENU = """
╔══════════════════════════════════════════╗
║     LIBRARY MANAGEMENT SYSTEM            ║
║     NEU-College of Technology            ║
╠══════════════════════════════════════════╣
║  BOOKS                                   ║
║   1. Add book          2. Edit book      ║
║   3. Delete book       4. Search books   ║
║                                          ║
║  AUTHORS & CATEGORIES                    ║
║   5. Add category      6. List categories║
║   7. Add author        8. List authors   ║
║                                          ║
║  READERS                                 ║
║   9. Register reader  10. Update reader  ║
║  11. List readers                        ║
║                                          ║
║  BORROWING                               ║
║  12. Borrow book      13. Return book    ║
║                                          ║
║  REPORTS                                 ║
║  14. Remaining books  15. Overdue books  ║
║  16. Active borrows   17. Reader summary ║
║                                          ║
║   0. Exit                                ║
╚══════════════════════════════════════════╝
"""


def _input_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt).strip())
        except ValueError:
            print("  Please enter a valid integer.")


def interactive_menu() -> None:
    print(MENU)
    while True:
        try:
            choice = input("Select option: ").strip()

            if choice == "0":
                print("Goodbye!")
                sys.exit(0)

            elif choice == "1":
                list_categories()
                list_authors()
                name   = input("Book title: ").strip()
                aid    = _input_int("Author ID : ")
                year   = _input_int("Publish year: ")
                qty    = _input_int("Quantity: ")
                cid    = _input_int("Category ID: ")
                add_book(name, aid, year, qty, cid)

            elif choice == "2":
                bid    = _input_int("Book ID to edit: ")
                name   = input("New title (Enter to skip): ").strip() or None
                qty_s  = input("New quantity (Enter to skip): ").strip()
                qty    = int(qty_s) if qty_s else None
                cid_s  = input("New Category ID (Enter to skip): ").strip()
                cid    = int(cid_s) if cid_s else None
                edit_book(bid, name, qty, cid)

            elif choice == "3":
                bid = _input_int("Book ID to delete: ")
                delete_book(bid)

            elif choice == "4":
                kw  = input("Keyword (Enter for all): ").strip()
                search_books(kw)

            elif choice == "5":
                name = input("Category name: ").strip()
                add_category(name)

            elif choice == "6":
                list_categories()

            elif choice == "7":
                name = input("Author name: ").strip()
                add_author(name)

            elif choice == "8":
                list_authors()

            elif choice == "9":
                name    = input("Reader name: ").strip()
                phone   = _input_phone("Phone number: ")
                address = input("Address: ").strip()
                email   = input("Email: ").strip()
                register_reader(name, phone, address, email)

            elif choice == "10":
                rid   = _input_int("Reader ID to update: ")
                name  = input("New name (Enter to skip): ").strip() or None
                addr  = input("New address (Enter to skip): ").strip() or None
                phone = _input_phone_optional("New phone (Enter to skip): ")
                email = input("New email (Enter to skip): ").strip() or None
                update_reader(rid, name, addr, phone, email)

            elif choice == "11":
                list_readers()

            elif choice == "12":
                list_readers()
                search_books()
                rid  = _input_int("Reader ID: ")
                bid  = _input_int("Book ID: ")
                days = _input_int("Loan period (days, default 14): ") or 14
                borrow_book(rid, bid, days)

            elif choice == "13":
                report_active_borrowings()
                borrow_id = _input_int("Borrow ID to return: ")
                return_book(borrow_id)

            elif choice == "14":
                report_remaining_books()

            elif choice == "15":
                report_overdue_books()

            elif choice == "16":
                report_active_borrowings()

            elif choice == "17":
                report_reader_summary()

            else:
                print("Invalid option. Please try again.")

        except Exception as exc:
            print(f"[ERROR] {exc}")

        print(MENU)


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Quick connectivity test
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[OK] Connected to MySQL database.")
    except Exception as exc:
        print(f"[ERROR] Cannot connect to database: {exc}")
        print("  Check DB_USER / DB_PASSWORD / DB_HOST environment variables.")
        sys.exit(1)

    interactive_menu()
