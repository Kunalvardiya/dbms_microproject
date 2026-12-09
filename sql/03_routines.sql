-- Run after 01_schema.sql, or in an existing CourseLedger database.
DROP TRIGGER IF EXISTS BeforeStudentInsert;
DROP TRIGGER IF EXISTS BeforeStudentUpdate;
DROP TRIGGER IF EXISTS BeforeEnrollmentInsert;
DROP TRIGGER IF EXISTS AfterStudentInsertProfile;
DROP TRIGGER IF EXISTS BeforeStudentProfileDelete;
DROP PROCEDURE IF EXISTS EnrollStudent;
DROP PROCEDURE IF EXISTS RecordExamResult;
DROP PROCEDURE IF EXISTS GetStudentResults;

DELIMITER $$

-- @trigger AfterStudentInsertProfile | Creates a profile in the same statement as the student.
CREATE TRIGGER AfterStudentInsertProfile
AFTER INSERT ON Student
FOR EACH ROW
INSERT INTO StudentProfile (student_id) VALUES (NEW.student_id)$$

-- @trigger BeforeStudentProfileDelete | Keeps the profile while its student exists. A student deletion cascades to the profile.
CREATE TRIGGER BeforeStudentProfileDelete
BEFORE DELETE ON StudentProfile
FOR EACH ROW
SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Delete the parent student to remove a profile.'$$

-- @trigger BeforeStudentInsert | Normalizes the email before a student is added.
CREATE TRIGGER BeforeStudentInsert
BEFORE INSERT ON Student
FOR EACH ROW
SET NEW.email = LOWER(TRIM(NEW.email))$$

-- @trigger BeforeStudentUpdate | Applies the same email format after an email is edited.
CREATE TRIGGER BeforeStudentUpdate
BEFORE UPDATE ON Student
FOR EACH ROW
SET NEW.email = LOWER(TRIM(NEW.email))$$

-- @trigger BeforeEnrollmentInsert | Rejects enrollment dates later than the MySQL server date.
CREATE TRIGGER BeforeEnrollmentInsert
BEFORE INSERT ON Enrollment
FOR EACH ROW
BEGIN
    IF NEW.enroll_date > CURRENT_DATE THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Enrollment date cannot be in the future.';
    END IF;
END$$

-- @procedure EnrollStudent | Inserts one student-course registration using the existing keys.
CREATE PROCEDURE EnrollStudent(
    IN p_student INT, IN p_course INT, IN p_date DATE, IN p_status VARCHAR(12)
)
MODIFIES SQL DATA
BEGIN
    INSERT INTO Enrollment (student_id, course_id, enroll_date, status)
    VALUES (p_student, p_course, p_date, p_status);
END$$

-- @procedure RecordExamResult | Records one mark for an existing enrollment.
CREATE PROCEDURE RecordExamResult(
    IN p_result INT, IN p_student INT, IN p_course INT, IN p_marks DECIMAL(5,2)
)
MODIFIES SQL DATA
BEGIN
    INSERT INTO ExamResult (result_id, student_id, course_id, marks)
    VALUES (p_result, p_student, p_course, p_marks);
END$$

-- @procedure GetStudentResults | Lists a student's courses, enrollment status, and recorded marks.
CREATE PROCEDURE GetStudentResults(IN p_student INT)
READS SQL DATA
BEGIN
    SELECT c.course_id, c.title, e.status, r.marks
    FROM Enrollment AS e
    JOIN Course AS c ON c.course_id = e.course_id
    LEFT JOIN ExamResult AS r
        ON r.student_id = e.student_id AND r.course_id = e.course_id
    WHERE e.student_id = p_student
    ORDER BY c.title, c.course_id;
END$$

DELIMITER ;

-- Backfill one profile per student already in the database, including the seed data.
INSERT INTO StudentProfile (student_id)
SELECT s.student_id FROM Student AS s
LEFT JOIN StudentProfile AS p USING (student_id)
WHERE p.student_id IS NULL;
