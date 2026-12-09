// Read-only MongoDB examples. Run after 01_seed.js.
const demo = db.getSiblingDB("courseledger_mongo");

print("1. Find students in CSE");
printjson(demo.students.find({dept: "CSE"}, {_id: 1, name: 1, dept: 1}).sort({name: 1}).toArray());

print("2. Find pending exam results using the embedded enrollments");
printjson(demo.students.aggregate([
  {$unwind: "$enrollments"},
  {$match: {"enrollments.marks": {$type: "null"}}},
  {$project: {_id: 0, name: 1, course_id: "$enrollments.course_id"}},
]).toArray());

print("3. Count enrollments per course using $lookup. Includes courses with zero enrollments.");
printjson(demo.courses.aggregate([
  {$lookup: {from: "students", localField: "_id", foreignField: "enrollments.course_id", as: "matches"}},
  {$project: {title: 1, enrolled: {$size: "$matches"}}},
  {$sort: {_id: 1}},
]).toArray());

print("4. Group recorded marks and calculate a course average");
printjson(demo.students.aggregate([
  {$unwind: "$enrollments"},
  {$match: {"enrollments.marks": {$type: "number"}}},
  {$group: {_id: "$enrollments.course_id", graded: {$sum: 1}, average: {$avg: "$enrollments.marks"}}},
  {$sort: {_id: 1}},
]).toArray());
