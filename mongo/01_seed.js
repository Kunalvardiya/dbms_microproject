// Run with mongosh --file mongo/01_seed.js. Existing demo documents are preserved.
const demo = db.getSiblingDB("courseledger_mongo");

const courses = [
  {_id: 201, title: "Database Fundamentals", instructor: "Anita Bose", duration_weeks: 8},
  {_id: 202, title: "Web Essentials", instructor: "Ravi Mehta", duration_weeks: 6},
  {_id: 203, title: "Data Visualization", instructor: "Leena Iyer", duration_weeks: 4},
];

const students = [
  {_id: 101, name: "Asha Rao", dept: "CSE", enrollments: [
    {course_id: 201, status: "Completed", marks: 92}, {course_id: 202, status: "Completed", marks: 65},
  ]},
  {_id: 102, name: "Dev Shah", dept: "ISE", enrollments: [
    {course_id: 201, status: "Completed", marks: 92},
  ]},
  {_id: 103, name: "Ira Das", dept: "CSE", enrollments: [
    {course_id: 201, status: "Completed", marks: 76},
  ]},
  {_id: 104, name: "Kabir Sen", dept: "ECE", enrollments: [
    {course_id: 201, status: "Completed", marks: 60}, {course_id: 202, status: "Completed", marks: 55},
  ]},
  {_id: 105, name: "Mira Jain", dept: "ISE", enrollments: [
    {course_id: 201, status: "Active", marks: null}, {course_id: 202, status: "Completed", marks: 45},
  ]},
  {_id: 106, name: "Neel Roy", dept: "ECE", enrollments: []},
];

for (const [collection, documents] of [[demo.courses, courses], [demo.students, students]]) {
  for (const {_id, ...fields} of documents) {
    collection.updateOne({_id}, {$setOnInsert: fields}, {upsert: true});
  }
}
printjson({students: demo.students.countDocuments(), courses: demo.courses.countDocuments()});
