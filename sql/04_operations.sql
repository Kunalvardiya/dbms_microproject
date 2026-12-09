-- Run the examples in an initialized CourseLedger database.
-- Examples assume the supplied sample data. The transaction rolls back demo writes.

-- Read: student directory, department filter, and course roster.
SELECT student_id, name, email, dept FROM Student ORDER BY name, student_id;

SELECT student_id, name, dept FROM Student
WHERE dept = 'CSE' ORDER BY name, student_id;

SELECT s.student_id, s.name, e.enroll_date, e.status
FROM Enrollment AS e JOIN Student AS s ON s.student_id = e.student_id
WHERE e.course_id = 201 ORDER BY s.name, s.student_id;

-- Procedure: show a student's results. NULL means marks have not been entered.
CALL GetStudentResults(105);

START TRANSACTION;

-- Insert a student and a course. The student trigger normalizes the email.
INSERT INTO Student (student_id, name, email, dept)
VALUES (9001, 'Demo Student', 'DEMO@EXAMPLE.COM', 'CSE');

INSERT INTO Course (course_id, title, instructor_name, duration_weeks)
VALUES (9001, 'Demo Course', 'Demo Instructor', 6);

SELECT email FROM Student WHERE student_id = 9001;

-- Insert through a procedure, then update enrollment status.
CALL EnrollStudent(9001, 9001, CURRENT_DATE, 'Active');
UPDATE Enrollment SET status = 'Completed'
WHERE student_id = 9001 AND course_id = 9001;

-- Record exam marks through a procedure.
CALL RecordExamResult(9001, 9001, 9001, 85.00);
CALL GetStudentResults(9001);

-- Delete an ungraded enrollment. The foreign key protects graded enrollments.
CALL EnrollStudent(9001, 203, CURRENT_DATE, 'Active');
DELETE FROM Enrollment WHERE student_id = 9001 AND course_id = 203;

ROLLBACK;

-- Run this separately with the original sample data to see the trigger rejection:
-- CALL EnrollStudent(106, 203, CURRENT_DATE + INTERVAL 1 DAY, 'Active');
