-- ============================================================
-- LIBRARY MANAGEMENT SYSTEM - Security & Administration
-- NEU-College of Technology | DATCOM Lab
-- ============================================================

USE library_db;

-- Drop existing users cleanly before recreating
DROP USER IF EXISTS 'lib_admin'@'localhost';
DROP USER IF EXISTS 'lib_librarian'@'localhost';
DROP USER IF EXISTS 'lib_reader'@'localhost';
DROP USER IF EXISTS 'lib_app'@'localhost';

-- Drop existing audit triggers before recreating
DROP TRIGGER IF EXISTS trg_Audit_Books_Update;
DROP TRIGGER IF EXISTS trg_Audit_Books_Delete;

-- ============================================================
-- 1. USER MANAGEMENT & ROLE-BASED PERMISSIONS
-- ============================================================

-- (a) Admin: full access
CREATE USER IF NOT EXISTS 'lib_admin'@'localhost'
    IDENTIFIED BY 'Admin@Lib#2025!'
    PASSWORD EXPIRE INTERVAL 90 DAY
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1;

GRANT ALL PRIVILEGES ON library_db.* TO 'lib_admin'@'localhost' WITH GRANT OPTION;

-- (b) Librarian: manage data but no DROP/GRANT
CREATE USER IF NOT EXISTS 'lib_librarian'@'localhost'
    IDENTIFIED BY 'Librarian@2025!'
    PASSWORD EXPIRE INTERVAL 90 DAY
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1;

GRANT SELECT, INSERT, UPDATE, DELETE ON library_db.* TO 'lib_librarian'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_BorrowBook   TO 'lib_librarian'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_ReturnBook   TO 'lib_librarian'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_OverdueReport TO 'lib_librarian'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_RemainingBooksReport TO 'lib_librarian'@'localhost';

-- (c) Reader/viewer: read-only on views only
CREATE USER IF NOT EXISTS 'lib_reader'@'localhost'
    IDENTIFIED BY 'Reader@2025!'
    PASSWORD EXPIRE INTERVAL 180 DAY
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1;

GRANT SELECT ON library_db.vw_BookDetails       TO 'lib_reader'@'localhost';
GRANT SELECT ON library_db.vw_RemainingBooks    TO 'lib_reader'@'localhost';
GRANT SELECT ON library_db.vw_ActiveBorrowings  TO 'lib_reader'@'localhost';

-- (d) Application user for Python app (least privilege)
CREATE USER IF NOT EXISTS 'lib_app'@'localhost'
    IDENTIFIED BY 'AppUser@Lib#2025!'
    PASSWORD EXPIRE INTERVAL 90 DAY
    FAILED_LOGIN_ATTEMPTS 10 PASSWORD_LOCK_TIME 2;

GRANT SELECT, INSERT, UPDATE ON library_db.Books     TO 'lib_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON library_db.Readers   TO 'lib_app'@'localhost';
GRANT SELECT, INSERT         ON library_db.Authors   TO 'lib_app'@'localhost';
GRANT SELECT, INSERT         ON library_db.Categories TO 'lib_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON library_db.Borrowing TO 'lib_app'@'localhost';
GRANT SELECT ON library_db.vw_BookDetails            TO 'lib_app'@'localhost';
GRANT SELECT ON library_db.vw_ActiveBorrowings       TO 'lib_app'@'localhost';
GRANT SELECT ON library_db.vw_OverdueBooks           TO 'lib_app'@'localhost';
GRANT SELECT ON library_db.vw_ReaderSummary          TO 'lib_app'@'localhost';
GRANT SELECT ON library_db.vw_RemainingBooks         TO 'lib_app'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_BorrowBook          TO 'lib_app'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_ReturnBook          TO 'lib_app'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_OverdueReport       TO 'lib_app'@'localhost';
GRANT EXECUTE ON PROCEDURE library_db.sp_RemainingBooksReport TO 'lib_app'@'localhost';
GRANT EXECUTE ON FUNCTION  library_db.fn_IsOverdue           TO 'lib_app'@'localhost';
GRANT EXECUTE ON FUNCTION  library_db.fn_OverdueDays         TO 'lib_app'@'localhost';
GRANT EXECUTE ON FUNCTION  library_db.fn_ReaderActiveCount   TO 'lib_app'@'localhost';

FLUSH PRIVILEGES;

-- ============================================================
-- 2. AUDIT LOG TABLE
-- ============================================================

CREATE TABLE IF NOT EXISTS AuditLog (
    LogID      INT           AUTO_INCREMENT PRIMARY KEY,
    TableName  VARCHAR(50)   NOT NULL,
    Operation  ENUM('INSERT','UPDATE','DELETE') NOT NULL,
    RecordID   INT           NOT NULL,
    ChangedBy  VARCHAR(100)  NOT NULL DEFAULT (CURRENT_USER()),
    ChangedAt  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    OldData    JSON          DEFAULT NULL,
    NewData    JSON          DEFAULT NULL
);

-- Audit trigger: Books
DELIMITER $$
CREATE TRIGGER trg_Audit_Books_Update
AFTER UPDATE ON Books
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (TableName, Operation, RecordID, OldData, NewData)
    VALUES (
        'Books', 'UPDATE', NEW.BookID,
        JSON_OBJECT('BookName', OLD.BookName, 'Quantity', OLD.Quantity, 'Remaining', OLD.Remaining),
        JSON_OBJECT('BookName', NEW.BookName, 'Quantity', NEW.Quantity, 'Remaining', NEW.Remaining)
    );
END$$

CREATE TRIGGER trg_Audit_Books_Delete
BEFORE DELETE ON Books
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (TableName, Operation, RecordID, OldData)
    VALUES (
        'Books', 'DELETE', OLD.BookID,
        JSON_OBJECT('BookName', OLD.BookName, 'Quantity', OLD.Quantity)
    );
END$$
DELIMITER ;

-- ============================================================
-- 3. DATA SECURITY RECOMMENDATIONS (as SQL comments / config)
-- ============================================================
/*
  [A] Transport Encryption
      - Enable SSL/TLS in my.cnf:
          [mysqld]
          require_secure_transport = ON
          ssl-ca   = /etc/mysql/ssl/ca-cert.pem
          ssl-cert = /etc/mysql/ssl/server-cert.pem
          ssl-key  = /etc/mysql/ssl/server-key.pem

  [B] Password Policy
      -- Enforce strong passwords:
      SET GLOBAL validate_password.policy   = STRONG;
      SET GLOBAL validate_password.length   = 12;
      SET GLOBAL validate_password.mixed_case_count = 1;
      SET GLOBAL validate_password.number_count     = 1;
      SET GLOBAL validate_password.special_char_count = 1;

  [C] Sensitive Data Masking
      -- Phone/email shown only to authorized roles via views.
      -- Readers view only sees aggregated or own data.

  [D] Network Restrictions
      -- Bind MySQL to localhost only in my.cnf:
          bind-address = 127.0.0.1
      -- Use firewall rules to restrict port 3306.
*/

-- ============================================================
-- 4. BACKUP & RECOVERY PLAN
-- ============================================================
/*
  [Full Backup - Weekly]
  mysqldump -u lib_admin -p \
      --single-transaction \
      --routines \
      --triggers \
      --events \
      --hex-blob \
      library_db > backup_library_$(date +%Y%m%d).sql

  [Incremental Backup - Enable Binary Logging in my.cnf]
      [mysqld]
      log_bin        = /var/log/mysql/mysql-bin.log
      binlog_format  = ROW
      expire_logs_days = 14
      server-id      = 1

  [Point-in-Time Recovery]
  mysqlbinlog /var/log/mysql/mysql-bin.000001 | mysql -u lib_admin -p library_db

  [Automated Backup Script (Linux cron)]
  # crontab -e
  # 0 2 * * 0  /usr/local/bin/backup_library.sh   (weekly full)
  # 0 3 * * *  /usr/local/bin/incremental_backup.sh (daily binlog flush)

  [Restore from Full Backup]
  mysql -u lib_admin -p library_db < backup_library_20250504.sql
*/

-- ============================================================
-- 5. PERFORMANCE OPTIMIZATION
-- ============================================================
/*
  [InnoDB Buffer Pool - my.cnf]
      innodb_buffer_pool_size        = 512M   -- 70-80% of RAM
      innodb_buffer_pool_instances   = 4
      innodb_log_file_size           = 128M
      innodb_flush_log_at_trx_commit = 1      -- ACID compliance
      innodb_flush_method            = O_DIRECT

  [Query Cache (MySQL 5.7)]
      query_cache_type  = 1
      query_cache_size  = 64M

  [Slow Query Log]
      slow_query_log         = ON
      slow_query_log_file    = /var/log/mysql/slow.log
      long_query_time        = 1
      log_queries_not_using_indexes = ON

  [ANALYZE / OPTIMIZE periodically]
*/
ANALYZE TABLE Books, Readers, Borrowing, Authors, Categories;
OPTIMIZE TABLE Borrowing;
