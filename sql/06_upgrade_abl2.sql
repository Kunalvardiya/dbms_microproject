-- Extend a previous CourseLedger schema without replacing its data.
CREATE TABLE IF NOT EXISTS Department (
    dept_code VARCHAR(50) PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

INSERT INTO Department (dept_code, department_name) VALUES
    ('CSE', 'Computer Science and Engineering'),
    ('ISE', 'Information Science and Engineering'),
    ('ECE', 'Electronics and Communication Engineering')
ON DUPLICATE KEY UPDATE department_name = Department.department_name;

INSERT INTO Department (dept_code, department_name)
SELECT DISTINCT s.dept, s.dept FROM Student AS s
WHERE NOT EXISTS (SELECT 1 FROM Department AS d WHERE d.dept_code = s.dept);

SET @department_fk_sql = IF(
    EXISTS (
        SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
        WHERE TABLE_SCHEMA = DATABASE() AND LOWER(TABLE_NAME) = 'student'
          AND CONSTRAINT_NAME = 'fk_student_department'
          AND CONSTRAINT_TYPE = 'FOREIGN KEY'
    ),
    'DO 0',
    'ALTER TABLE Student ADD CONSTRAINT fk_student_department FOREIGN KEY (dept) REFERENCES Department (dept_code)'
);
PREPARE department_fk FROM @department_fk_sql;
EXECUTE department_fk;
DEALLOCATE PREPARE department_fk;

CREATE TABLE IF NOT EXISTS StudentProfile (
    student_id INT PRIMARY KEY,
    preferred_mode VARCHAR(12) NOT NULL DEFAULT 'Online',
    CONSTRAINT chk_profile_mode CHECK (preferred_mode IN ('Online', 'Hybrid')),
    CONSTRAINT fk_profile_student FOREIGN KEY (student_id)
        REFERENCES Student (student_id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
