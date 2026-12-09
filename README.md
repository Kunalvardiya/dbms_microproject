# CourseLedger

CourseLedger is a DBMS workspace for the **E-Learning and Online Examination Management System**. The ABL 2 version uses six MySQL tables. The website shows their relationships and live schema and provides forms and eight multi-table queries. The schema, seed data, triggers, procedures, and examples can all be run directly in MySQL Workbench.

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

If you already initialized CourseLedger, stop Flask and replace the setup command with `& $python setup_db.py --upgrade`. It creates Department and StudentProfile in `DB_NAME`, retains existing records, and creates a profile for every existing student. Use a MySQL account with schema and routine creation privileges for this step. Restart Flask after the upgrade. For an explicit full reset, run `& $python setup_db.py --reset elearning_demo`. The reset argument must match `DB_NAME`.

## Use the SQL directly

In MySQL Workbench, create and select an empty schema, then run the first three files in order. Run the fourth file to practice the operations.

1. [01_schema.sql](sql/01_schema.sql) creates the six related tables and their constraints.
2. [02_sample_data.sql](sql/02_sample_data.sql) adds fictional student, course, enrollment, and result rows.
3. [03_routines.sql](sql/03_routines.sql) installs five triggers and three stored procedures. Run the whole file so Workbench processes the delimiter changes.
4. [04_operations.sql](sql/04_operations.sql) demonstrates SELECT, INSERT, UPDATE, DELETE, and CALL. It rolls back its demo writes.
5. [05_complex_queries.sql](sql/05_complex_queries.sql) runs eight analyses using two or three relations each. In the website, open **SQL Operations → ABL 2 complex queries**.

Use **SQL Operations** on the website to run the student directory, department filter, course roster, or student results lookup. Write operations open the matching form under **Manage**. Expand **Triggers and procedures** to read each definition.

- **Normal SQL:** Run the course roster or ABL 2 Query 1 to see joins and aggregation without a nested query.
- **Non-correlated nested SQL:** Query 2 identifies course IDs with at least two marks using an independent `IN` subquery.
- **Correlated nested SQL:** Query 4 refers to the outer row’s `course_id` when calculating its comparison average. Query 6 uses the current `student_id` inside `NOT EXISTS`.

## MongoDB demonstration

The optional MongoDB tab shows a separate fictional dataset. Student documents embed their enrollment status and marks, and each enrollment references a course document by ID. MySQL powers the original forms, SQL operations, and constraints.

With MongoDB running locally and `mongosh` available, run these commands from the CourseLedger folder. The seed preserves existing demo documents.

```powershell
mongosh "mongodb://127.0.0.1:27017/" --file mongo/01_seed.js
mongosh "mongodb://127.0.0.1:27017/" --file mongo/02_queries.js
& $python -m pip install -r requirements-mongodb.txt
$env:MONGODB_URI = 'mongodb://127.0.0.1:27017/'
```

Start or restart Flask in that PowerShell session, then open **MongoDB**. The shell examples show `find`, `$unwind`, `$lookup`, and `$group`.

## Schema

```mermaid
erDiagram
    Department ||--o{ Student : groups
    Student ||--|| StudentProfile : has
    Student ||--o{ Enrollment : enrolls
    Course ||--o{ Enrollment : has
    Enrollment ||--o| ExamResult : receives
```

- `Student`, `Course`, and `ExamResult` use the ID columns specified in the assignment.
- `Department.dept_code` is referenced by `Student.dept`. A department can have multiple students.
- `StudentProfile.student_id` is both its primary key and its foreign key to Student. The insert trigger creates one profile per new student. A student deletion cascades to the profile.
- `Enrollment` links students and courses with its composite primary key `(student_id, course_id)`.
- A result references that full key and has a unique student–course pair. There is one final mark per enrollment. Marks are required and range from 0 to 100, with up to two decimal places.
- An enrollment can be Active or Completed. Status is recorded separately from grading, so the results lookup can show a pending mark.
- A student's department and contact details live in `Student`, and an instructor and duration live in `Course`. Enrollment and results reference IDs so these facts are stored once.
- The **ER Diagram** screen shows the one-to-one, one-to-many and many-to-many design. The **Schema** screen shows actual columns, foreign-key targets, and CREATE TABLE SQL from MySQL.
- **Constraints** lists each table’s primary, foreign, unique, check, and NOT NULL rules from live MySQL metadata. Use **View constraints** on the Schema screen to jump to the selected table.

## Demonstrate the database

1. Open Overview to see 6 students, 3 courses, 8 enrollments, 7 recorded results, and 1 enrollment awaiting marks.
2. Open **ER Diagram** and **Schema**. Select ExamResult and point out how its composite foreign key refers to the two primary-key columns of Enrollment.
3. Run **Filter by department** for CSE. Run **Course roster** for Web Essentials, and **Student results** for Mira Jain to see her pending Database Fundamentals mark.
4. In Manage, record Mira’s mark with an unused result ID such as 308. The form calls `RecordExamResult`. Run **Student results** again to see the new mark.
5. Add a student with an uppercase email and open Records to see it stored in lowercase. Try enrolling a student with tomorrow's date to demonstrate the date trigger. The SQL examples include the same operations for Workbench.
