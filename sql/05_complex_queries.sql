-- 1. Enrollment and completion totals | Count registrations and completed enrollments for every course.
SELECT c.title, COUNT(e.student_id) AS enrolled,
       SUM(CASE WHEN e.status = 'Completed' THEN 1 ELSE 0 END) AS completed
FROM Course AS c
LEFT JOIN Enrollment AS e ON e.course_id = c.course_id
GROUP BY c.course_id, c.title
ORDER BY c.course_id;

-- 2. Grade summaries for multi-student courses | A non-correlated nested query finds courses with at least two results.
SELECT c.title, COUNT(r.result_id) AS graded,
       ROUND(AVG(r.marks), 2) AS average, MIN(r.marks) AS minimum, MAX(r.marks) AS maximum
FROM Course AS c
JOIN ExamResult AS r ON r.course_id = c.course_id
WHERE c.course_id IN (
    SELECT course_id FROM ExamResult GROUP BY course_id HAVING COUNT(*) >= 2
)
GROUP BY c.course_id, c.title
ORDER BY average DESC, c.course_id;

-- 3. Exam performance by department | Compare the number of results and average marks across departments.
SELECT d.dept_code, COUNT(r.result_id) AS graded, ROUND(AVG(r.marks), 2) AS average
FROM Department AS d
JOIN Student AS s ON s.dept = d.dept_code
JOIN ExamResult AS r ON r.student_id = s.student_id
GROUP BY d.dept_code
ORDER BY average DESC, d.dept_code;

-- 4. Results above the course average | A correlated nested query recalculates the average for the current course.
WITH scores AS (
    SELECT r.student_id, r.course_id, r.marks,
           (SELECT AVG(other.marks) FROM ExamResult AS other
            WHERE other.course_id = r.course_id) AS course_average
    FROM ExamResult AS r
)
SELECT s.name, c.title, x.marks, ROUND(x.course_average, 2) AS average
FROM scores AS x
JOIN Student AS s ON s.student_id = x.student_id
JOIN Course AS c ON c.course_id = x.course_id
WHERE x.marks > x.course_average
ORDER BY x.course_id, x.marks DESC, x.student_id;

-- 5. Pending results by course | Find enrollments without a corresponding exam result.
SELECT c.title, e.student_id, e.status
FROM Enrollment AS e
JOIN Course AS c ON c.course_id = e.course_id
LEFT JOIN ExamResult AS r ON r.student_id = e.student_id AND r.course_id = e.course_id
WHERE r.result_id IS NULL
ORDER BY c.course_id, e.student_id;

-- 6. Unenrolled students and their study modes | A correlated NOT EXISTS check finds students with no enrollment.
SELECT s.name, s.dept, p.preferred_mode
FROM Student AS s
JOIN StudentProfile AS p ON p.student_id = s.student_id
WHERE NOT EXISTS (
    SELECT 1 FROM Enrollment AS e WHERE e.student_id = s.student_id
)
ORDER BY s.name, s.student_id;

-- 7. Course toppers including ties | Use a window function to return all students with each course's highest mark.
WITH ranked AS (
    SELECT student_id, course_id, marks,
           DENSE_RANK() OVER (PARTITION BY course_id ORDER BY marks DESC) AS score_rank
    FROM ExamResult
)
SELECT c.title, s.name, x.marks
FROM ranked AS x
JOIN Student AS s ON s.student_id = x.student_id
JOIN Course AS c ON c.course_id = x.course_id
WHERE x.score_rank = 1
ORDER BY x.course_id, s.name, x.student_id;

-- 8. Completion percentage by department | Calculate completed registrations as a percentage of all registrations.
SELECT d.dept_code, COUNT(e.course_id) AS enrolled,
       ROUND(100 * AVG(CASE WHEN e.status = 'Completed' THEN 1 ELSE 0 END), 2) AS completion_pct
FROM Department AS d
JOIN Student AS s ON s.dept = d.dept_code
JOIN Enrollment AS e ON e.student_id = s.student_id
GROUP BY d.dept_code
ORDER BY completion_pct DESC, d.dept_code;
