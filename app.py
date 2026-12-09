"""Flask interface for the four-table e-learning assignment."""
from datetime import date, datetime
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import os
import re

from flask import Flask, g, jsonify, render_template, request
from flask.json.provider import DefaultJSONProvider
from mysql.connector import Error

from db import connect


class AppJSON(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        return DefaultJSONProvider.default(value)


app = Flask(__name__)
app.json = AppJSON(app)
app.json.sort_keys = False

TABLES = {
    "Student": "student_id", "Course": "course_id",
    "Enrollment": "student_id, course_id", "ExamResult": "result_id",
    "Department": "dept_code", "StudentProfile": "student_id",
}
WRITES = {
    "student": ("INSERT INTO Student (student_id, name, email, dept) VALUES (%s, %s, %s, %s)",
                (("student_id", "id"), ("name", 100), ("email", "email"), ("dept", 50))),
    "course": ("INSERT INTO Course (course_id, title, instructor_name, duration_weeks) VALUES (%s, %s, %s, %s)",
               (("course_id", "id"), ("title", 120), ("instructor_name", 100), ("duration_weeks", "id"))),
    "enrollment": ("CALL EnrollStudent(%s, %s, %s, %s)",
                   (("student_id", "id"), ("course_id", "id"), ("enroll_date", "date"), ("status", "status"))),
    "result": ("CALL RecordExamResult(%s, %s, %s, %s)",
               (("result_id", "id"), ("student_id", "id"), ("course_id", "id"), ("marks", "marks"))),
    "status": ("UPDATE Enrollment SET status = %s WHERE student_id = %s AND course_id = %s",
               (("status", "status"), ("student_id", "id"), ("course_id", "id"))),
    "remove": ("DELETE FROM Enrollment WHERE student_id = %s AND course_id = %s",
               (("student_id", "id"), ("course_id", "id"))),
}

READS = {
    "directory": ("Student directory", "List registered students in name order.",
                  "SELECT student_id, name, email, dept FROM Student ORDER BY name, student_id", ""),
    "department": ("Filter by department", "Find students in one department.",
                   "SELECT student_id, name, dept FROM Student\nWHERE dept = %s ORDER BY name, student_id", "dept"),
    "roster": ("Course roster", "Join enrollments to students for the chosen course.",
               "SELECT s.student_id, s.name, e.enroll_date, e.status\n"
               "FROM Enrollment AS e JOIN Student AS s ON s.student_id = e.student_id\n"
               "WHERE e.course_id = %s ORDER BY s.name, s.student_id", "course_id"),
    "transcript": ("Student results", "Call a procedure to show the student's courses and marks.",
                   "CALL GetStudentResults(%s)", "student_id"),
}
WRITE_LABELS = {
    "student": ("Add a student", "Insert a student. The email trigger normalizes the address."),
    "course": ("Add a course", "Insert a course with a positive duration."),
    "enrollment": ("Enroll a student", "Call EnrollStudent to add a student to a course."),
    "status": ("Update enrollment status", "Change an enrollment to Active or Completed."),
    "result": ("Record exam marks", "Call RecordExamResult to save one final mark."),
    "remove": ("Remove an ungraded enrollment", "Delete a registration by its composite key."),
}
routines_sql = Path(__file__).with_name("sql").joinpath("03_routines.sql").read_text(encoding="utf-8")
DEFINITIONS = re.findall(r"^-- @(trigger|procedure) (\w+) \| ([^\n]+)\n(.*?)\$\$",
                         routines_sql, flags=re.M | re.S)
analysis_sql = Path(__file__).with_name("sql").joinpath("05_complex_queries.sql").read_text(encoding="utf-8")
analysis_matches = re.findall(r"^-- (\d+)\. (.*?) \| ([^\n]+)\n(.*?)(?=^-- \d+\. |\Z)",
                              analysis_sql, flags=re.M | re.S)
ANALYSIS = {f"analysis-{number}": (title, description, sql.strip().removesuffix(";"), "")
            for number, title, description, sql in analysis_matches}
QUERY_TYPES = {
    "analysis-2": "Nested · Non-correlated",
    "analysis-4": "Nested · Correlated",
    "analysis-6": "Nested · Correlated",
    "analysis-7": "Window SQL",
}


def db():
    if "connection" not in g:
        g.connection = connect()
    return g.connection


@app.teardown_appcontext
def close_db(_error):
    connection = g.pop("connection", None)
    if connection:
        connection.close()


def grid(sql, params=()):
    with db().cursor(dictionary=True, buffered=True) as cursor:
        cursor.execute(sql, params)
        columns = list(cursor.column_names)
        result = cursor.fetchall()
        while cursor.nextset():
            if cursor.with_rows:
                cursor.fetchall()
        return {"columns": columns, "rows": result}


def rows(sql, params=()):
    return grid(sql, params)["rows"]


def positive_integer(raw):
    if not re.fullmatch(r"[0-9]{1,10}", raw) or not 1 <= int(raw) <= 2_147_483_647:
        raise ValueError("must be a positive whole number.")
    return int(raw)


def field_value(raw, rule):
    if rule == "id":
        return positive_integer(raw)
    if rule == "email":
        if len(raw) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", raw):
            raise ValueError("must be a valid email address.")
        return raw
    if rule == "date":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            raise ValueError("must be a valid date.")
        try:
            return date.fromisoformat(raw)
        except ValueError:
            raise ValueError("must be a valid date.") from None
    if rule == "status":
        if raw not in ("Active", "Completed"):
            raise ValueError("must be Active or Completed.")
        return raw
    if rule == "marks":
        if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?", raw) or Decimal(raw) > 100:
            raise ValueError("must be between 0 and 100, with up to two decimal places.")
        return Decimal(raw)
    if not raw or len(raw) > rule:
        raise ValueError(f"must contain 1 to {rule} characters.")
    return raw


@app.errorhandler(Error)
def mysql_error(error):
    app.logger.warning("MySQL returned error %s", error.errno)
    messages = {
        1045: "Check your MySQL username, password, and privileges.",
        1049: "Run setup_db.py to create the e-learning database.",
        1146: "The database is missing a table. Check setup_db.py.",
        1305: "A stored procedure is missing. Run setup_db.py --upgrade on this database.",
        2003: "Could not connect to MySQL. Check the server, host and port.",
    }
    return jsonify(error=messages.get(error.errno, f"MySQL could not complete the request (error {error.errno}).")), 503


@app.errorhandler(KeyError)
def missing_setting(error):
    if error.args == ("DB_USER",):
        return jsonify(error="Set DB_USER and the other connection variables in PowerShell."), 503
    return jsonify(error="The application could not complete this request."), 500


@app.get("/")
def index():
    return render_template("index.html", tables=TABLES, reads=READS, writes=WRITES,
                           write_labels=WRITE_LABELS, definitions=DEFINITIONS, analysis=ANALYSIS,
                           query_types=QUERY_TYPES)


@app.get("/api/mongodb")
def mongodb_demo():
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        return jsonify(error="Set MONGODB_URI before starting Flask to connect the MongoDB demo."), 503
    try:
        from pymongo import MongoClient
        from pymongo.errors import PyMongoError
    except ImportError:
        return jsonify(error="Install requirements-mongodb.txt to use the website's MongoDB demo."), 503

    try:
        with MongoClient(uri, serverSelectionTimeoutMS=2500, timeoutMS=4000) as client:
            demo = client.courseledger_mongo
            students = list(demo.students.find({}, {"_id": 1, "name": 1, "dept": 1}).sort("_id").limit(20))
            courses = list(demo.courses.aggregate([
                {"$lookup": {"from": "students", "localField": "_id",
                             "foreignField": "enrollments.course_id", "as": "matches"}},
                {"$project": {"title": 1, "enrolled": {"$size": "$matches"}}},
                {"$sort": {"_id": 1}},
                {"$limit": 20},
            ]))
    except PyMongoError:
        return jsonify(error="Could not read MongoDB. Check its connection settings."), 503
    return jsonify(students=students, courses=courses)


@app.get("/api/dashboard")
def dashboard():
    counts = rows("""
        SELECT (SELECT COUNT(*) FROM Student) AS students,
               (SELECT COUNT(*) FROM Course) AS courses,
               (SELECT COUNT(*) FROM Enrollment) AS enrollments,
               (SELECT COUNT(*) FROM ExamResult) AS graded,
               (SELECT COUNT(*) FROM Enrollment AS e
                WHERE NOT EXISTS (SELECT 1 FROM ExamResult AS r
                                  WHERE r.student_id = e.student_id AND r.course_id = e.course_id)) AS awaiting_marks
    """)[0]
    return jsonify(
        counts=counts,
        results=rows("""SELECT s.name, c.title, r.marks FROM ExamResult AS r
                        JOIN Student AS s USING (student_id) JOIN Course AS c USING (course_id)
                        ORDER BY r.result_id DESC LIMIT 6"""),
        courses=rows("""SELECT c.course_id, c.title, c.instructor_name, c.duration_weeks,
                              COUNT(e.student_id) AS enrolled_students
                       FROM Course AS c LEFT JOIN Enrollment AS e USING (course_id)
                       GROUP BY c.course_id, c.title, c.instructor_name, c.duration_weeks
                       ORDER BY c.title, c.course_id LIMIT 6"""),
    )


@app.get("/api/options")
def options():
    return jsonify(
        departments=rows("SELECT dept_code, department_name FROM Department ORDER BY dept_code"),
        students=rows("SELECT student_id, name FROM Student ORDER BY name, student_id"),
        courses=rows("SELECT course_id, title FROM Course ORDER BY title, course_id"),
        enrollments=rows("""SELECT e.student_id, e.course_id, s.name, c.title, e.status,
                                   (r.result_id IS NOT NULL) AS graded
                            FROM Enrollment AS e JOIN Student AS s USING (student_id)
                            JOIN Course AS c USING (course_id)
                            LEFT JOIN ExamResult AS r USING (student_id, course_id)
                            ORDER BY s.name, c.title, e.student_id, e.course_id"""),
        today=rows("SELECT CURRENT_DATE AS today")[0]["today"],
    )


@app.get("/api/tables/<name>")
def table(name):
    if name not in TABLES:
        return jsonify(error="Unknown table."), 404
    page = request.args.get("page", 1, type=int)
    if not 1 <= page <= 100000:
        return jsonify(error="Page must be between 1 and 100000."), 400
    result = grid(f"SELECT * FROM {name} ORDER BY {TABLES[name]} LIMIT 51 OFFSET %s", ((page - 1) * 50,))
    return jsonify(columns=result["columns"], rows=result["rows"][:50], has_next=len(result["rows"]) > 50, page=page)


@app.get("/api/queries/<name>")
def read_query(name):
    query = READS.get(name) or ANALYSIS.get(name)
    if query is None:
        return jsonify(error="Unknown read operation."), 404
    _, _, sql, parameter = query
    params = ()
    if parameter:
        try:
            rule = 50 if parameter == "dept" else "id"
            params = (field_value(request.args.get("value", "").strip(), rule),)
        except ValueError as error:
            return jsonify(error=f"{parameter.replace('_', ' ').capitalize()} {error}"), 400
    return jsonify(**grid(sql, params))


def schema_columns(name):
    return rows("""
        SELECT COLUMN_NAME AS name, COLUMN_TYPE AS data_type, IS_NULLABLE AS nullable,
               COLUMN_KEY = 'PRI' AS primary_key
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND LOWER(TABLE_NAME) = LOWER(%s)
        ORDER BY ORDINAL_POSITION
    """, (name,))


@app.get("/api/schema/<name>")
def schema(name):
    if name not in TABLES:
        return jsonify(error="Unknown table."), 404
    columns = schema_columns(name)
    references = rows("""
        SELECT COLUMN_NAME AS name, REFERENCED_TABLE_NAME AS target_table,
               REFERENCED_COLUMN_NAME AS target_column, CONSTRAINT_NAME AS constraint_name
        FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = DATABASE() AND LOWER(TABLE_NAME) = LOWER(%s)
            AND REFERENCED_TABLE_NAME IS NOT NULL
        ORDER BY CONSTRAINT_NAME, ORDINAL_POSITION
    """, (name,))
    ddl = rows(f"SHOW CREATE TABLE {name}")[0]["Create Table"]
    return jsonify(columns=columns, references=references, ddl=ddl)


@app.get("/api/constraints/<name>")
def constraints(name):
    if name not in TABLES:
        return jsonify(error="Unknown table."), 404
    metadata = rows("""
        SELECT t.CONSTRAINT_NAME AS name, t.CONSTRAINT_TYPE AS kind,
               k.COLUMN_NAME AS column_name, k.REFERENCED_TABLE_NAME AS target_table,
               k.REFERENCED_COLUMN_NAME AS target_column, c.CHECK_CLAUSE AS expression,
               t.ENFORCED AS enforced
        FROM information_schema.TABLE_CONSTRAINTS AS t
        LEFT JOIN information_schema.KEY_COLUMN_USAGE AS k
            USING (CONSTRAINT_SCHEMA, CONSTRAINT_NAME, TABLE_SCHEMA, TABLE_NAME)
        LEFT JOIN information_schema.CHECK_CONSTRAINTS AS c
            ON t.CONSTRAINT_TYPE = 'CHECK'
           AND c.CONSTRAINT_SCHEMA = t.CONSTRAINT_SCHEMA
           AND c.CONSTRAINT_NAME = t.CONSTRAINT_NAME
        WHERE t.TABLE_SCHEMA = DATABASE() AND LOWER(t.TABLE_NAME) = LOWER(%s)
        ORDER BY FIELD(t.CONSTRAINT_TYPE, 'PRIMARY KEY', 'FOREIGN KEY', 'UNIQUE', 'CHECK'),
                 t.CONSTRAINT_NAME, k.ORDINAL_POSITION
    """, (name,))
    results = []
    for (kind, label), items in groupby(metadata, key=lambda row: (row["kind"], row["name"])):
        parts = list(items)
        first = parts[0]
        fields = ", ".join(part["column_name"] for part in parts if part["column_name"])
        rule = {
            "PRIMARY KEY": "Uniquely identifies each row.",
            "UNIQUE": "Prevents duplicate values for the listed column or column combination.",
        }.get(kind, "")
        if kind == "FOREIGN KEY":
            targets = ", ".join(part["target_column"] for part in parts)
            rule = f"References {first['target_table']} ({targets})."
        if kind == "CHECK":
            rule = first["expression"]
            if first["enforced"] == "NO":
                rule += " (not enforced)"
        results.append({"kind": kind, "name": label, "columns": fields or None, "rule": rule})
    for column in schema_columns(name):
        if column["nullable"] == "NO":
            results.append({"kind": "NOT NULL", "name": None, "columns": column["name"],
                            "rule": "Requires a value in this column."})
    return jsonify(constraints=results)


@app.post("/api/operations/<name>")
def operation(name):
    if name not in WRITES:
        return jsonify(error="Unknown operation."), 404
    fields = request.get_json(silent=True)
    if not isinstance(fields, dict):
        return jsonify(error="Send a JSON object with the form fields."), 400
    sql, rules = WRITES[name]
    params = []
    for column, rule in rules:
        value = fields.get(column)
        raw = value.strip() if isinstance(value, str) else ""
        try:
            params.append(field_value(raw, rule))
        except ValueError as error:
            return jsonify(error=f"{column.replace('_', ' ').capitalize()} {error}"), 400
    try:
        with db().cursor() as cursor:
            cursor.execute(sql, params)
            if name == "status" and cursor.rowcount == 0:
                cursor.execute("SELECT 1 FROM Enrollment WHERE student_id = %s AND course_id = %s", params[1:])
                if cursor.fetchone() is None:
                    return jsonify(error="No enrollment matches this student and course."), 404
            if name == "remove" and cursor.rowcount == 0:
                return jsonify(error="No enrollment matches this student and course."), 404
            while cursor.nextset():
                if cursor.with_rows:
                    cursor.fetchall()
    except Error as error:
        if error.errno == 1062:
            messages = {
                "student": "That student ID already exists.", "course": "That course ID already exists.",
                "enrollment": "This student is already enrolled in that course.",
                "result": "That result ID is in use or the enrollment already has a final mark.",
            }
            return jsonify(error=messages.get(name, "That record already exists.")), 409
        if error.errno == 1452:
            message = {
                "result": "Record a matching enrollment before entering marks.",
                "student": "Select an existing department.",
            }.get(name, "Select an existing student and course.")
            return jsonify(error=message), 409
        if error.errno == 1451:
            return jsonify(error="An enrollment with recorded marks cannot be removed."), 409
        if error.sqlstate == "45000":
            return jsonify(error=error.msg), 400
        raise
    return jsonify(ok=True), 200 if name in ("status", "remove") else 201
