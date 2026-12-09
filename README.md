# CourseLedger

CourseLedger is a DBMS workspace for the **E-Learning and Online Examination Management System**. It uses four MySQL tables. The website displays their relationships and live schema and provides forms for SQL operations. The schema, seed data, triggers, procedures, and examples can all be run directly in MySQL Workbench.

## Run on Windows

Start MySQL 8.x (8.0.16 or later) and open PowerShell in the cloned repository.

```powershell
python -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt

$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"
$env:DB_NAME = "elearning_demo"
$env:DB_USER = "root"
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "MySQL password" -AsSecureString)).Password

& $python setup_db.py
if ($LASTEXITCODE -ne 0) { throw "CourseLedger setup failed." }
& $python -m flask --app app run --host 127.0.0.1 --port 8022
```

Open [CourseLedger](http://127.0.0.1:8022/). The setup account needs privileges to create the database, tables, triggers, and procedures and insert seed records. A separate Flask account needs `SELECT`, `INSERT`, `UPDATE` and `DELETE` for its record operations, plus `EXECUTE` for the procedures. The settings in [.env.example](.env.example) are placeholders. The website reads the process environment.

If you already initialized CourseLedger, replace the setup command above with `& $python setup_db.py --upgrade`. It installs the triggers and procedures in `DB_NAME` and preserves the existing records. Restart Flask after the upgrade. For an explicit full reset, stop Flask and run `& $python setup_db.py --reset elearning_demo`. The reset argument must match `DB_NAME`.

## Use the SQL directly

In MySQL Workbench, create and select an empty schema, then run the first three files in order. Run the fourth file to practice the operations.

1. [01_schema.sql](sql/01_schema.sql) creates the four related tables and their constraints.
2. [02_sample_data.sql](sql/02_sample_data.sql) adds fictional student, course, enrollment, and result rows.
3. [03_routines.sql](sql/03_routines.sql) installs three triggers and three stored procedures. Run the whole file so Workbench processes the delimiter changes.
4. [04_operations.sql](sql/04_operations.sql) demonstrates SELECT, INSERT, UPDATE, DELETE, and CALL. It rolls back its demo writes.

Use **SQL Operations** on the website to run the student directory, department filter, course roster, or student results lookup. Write operations open the matching form under **Manage**. Expand **Triggers and procedures** to read each definition.

## Schema

```mermaid
erDiagram
    Student ||--o{ Enrollment : enrolls
    Course ||--o{ Enrollment : has
    Enrollment ||--o| ExamResult : receives
```

- `Student`, `Course`, and `ExamResult` use the ID columns specified in the assignment.
- `Enrollment` links students and courses with its composite primary key `(student_id, course_id)`.
- A result references that full key and has a unique student–course pair. There is one final mark per enrollment. Marks are required and range from 0 to 100, with up to two decimal places.
- An enrollment can be Active or Completed. Status is recorded separately from grading, so the results lookup can show a pending mark.
- A student's department and contact details live in `Student`, and an instructor and duration live in `Course`. Enrollment and results reference IDs so these facts are stored once.
- The **ER Diagram** screen shows the two one-to-many relationships and the optional one-to-one result. The **Schema** screen shows actual columns, foreign-key targets, and CREATE TABLE SQL from MySQL.

## Demonstrate the database

1. Open Overview to see 6 students, 3 courses, 8 enrollments, 7 recorded results, and 1 enrollment awaiting marks.
2. Open **ER Diagram** and **Schema**. Select ExamResult and point out how its composite foreign key refers to the two primary-key columns of Enrollment.
3. Run **Filter by department** for CSE. Run **Course roster** for Web Essentials, and **Student results** for Mira Jain to see her pending Database Fundamentals mark.
4. In Manage, record Mira’s mark with an unused result ID such as 308. The form calls `RecordExamResult`. Run **Student results** again to see the new mark.
5. Add a student with an uppercase email and open Records to see it stored in lowercase. Try enrolling a student with tomorrow's date to demonstrate the date trigger. The SQL examples include the same operations for Workbench.
