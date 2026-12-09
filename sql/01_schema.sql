-- Run in an empty MySQL 8.0.16+ database.
CREATE TABLE Department (
    dept_code VARCHAR(50) PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE Student (
    student_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL,
    dept VARCHAR(50) NOT NULL,
    CONSTRAINT fk_student_department FOREIGN KEY (dept)
        REFERENCES Department (dept_code)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE StudentProfile (
    student_id INT PRIMARY KEY,
    preferred_mode VARCHAR(12) NOT NULL DEFAULT 'Online',
    CONSTRAINT chk_profile_mode CHECK (preferred_mode IN ('Online', 'Hybrid')),
    CONSTRAINT fk_profile_student FOREIGN KEY (student_id)
        REFERENCES Student (student_id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE Course (
    course_id INT PRIMARY KEY,
    title VARCHAR(120) NOT NULL,
    instructor_name VARCHAR(100) NOT NULL,
    duration_weeks INT NOT NULL,
    CONSTRAINT chk_course_duration CHECK (duration_weeks > 0)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE Enrollment (
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    enroll_date DATE NOT NULL,
    status VARCHAR(12) NOT NULL,
    PRIMARY KEY (student_id, course_id),
    CONSTRAINT fk_enrollment_student FOREIGN KEY (student_id)
        REFERENCES Student (student_id),
    CONSTRAINT fk_enrollment_course FOREIGN KEY (course_id)
        REFERENCES Course (course_id),
    CONSTRAINT chk_enrollment_status CHECK (status IN ('Active', 'Completed'))
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE ExamResult (
    result_id INT PRIMARY KEY,
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    marks DECIMAL(5, 2) NOT NULL,
    CONSTRAINT uq_examresult_enrollment UNIQUE (student_id, course_id),
    CONSTRAINT fk_examresult_enrollment FOREIGN KEY (student_id, course_id)
        REFERENCES Enrollment (student_id, course_id),
    CONSTRAINT chk_examresult_marks CHECK (marks BETWEEN 0 AND 100)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
