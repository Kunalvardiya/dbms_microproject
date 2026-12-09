START TRANSACTION;

INSERT INTO Department (dept_code, department_name) VALUES
    ('CSE', 'Computer Science and Engineering'),
    ('ISE', 'Information Science and Engineering'),
    ('ECE', 'Electronics and Communication Engineering');

INSERT INTO Student (student_id, name, email, dept) VALUES
    (101, 'Asha Rao', 'asha.rao@example.com', 'CSE'),
    (102, 'Dev Shah', 'dev.shah@example.com', 'ISE'),
    (103, 'Ira Das', 'ira.das@example.com', 'CSE'),
    (104, 'Kabir Sen', 'kabir.sen@example.com', 'ECE'),
    (105, 'Mira Jain', 'mira.jain@example.com', 'ISE'),
    (106, 'Neel Roy', 'neel.roy@example.com', 'ECE');

INSERT INTO Course (course_id, title, instructor_name, duration_weeks) VALUES
    (201, 'Database Fundamentals', 'Anita Bose', 8),
    (202, 'Web Essentials', 'Ravi Mehta', 6),
    (203, 'Data Visualization', 'Leena Iyer', 4);

INSERT INTO Enrollment (student_id, course_id, enroll_date, status) VALUES
    (101, 201, '2026-08-03', 'Completed'),
    (102, 201, '2026-08-03', 'Completed'),
    (103, 201, '2026-08-04', 'Completed'),
    (104, 201, '2026-08-05', 'Completed'),
    (105, 201, '2026-08-06', 'Active'),
    (101, 202, '2026-09-14', 'Completed'),
    (104, 202, '2026-09-15', 'Completed'),
    (105, 202, '2026-09-15', 'Completed');

INSERT INTO ExamResult (result_id, student_id, course_id, marks) VALUES
    (301, 101, 201, 92),
    (302, 102, 201, 92),
    (303, 103, 201, 76),
    (304, 104, 201, 60),
    (305, 101, 202, 65),
    (306, 104, 202, 55),
    (307, 105, 202, 45);

COMMIT;
