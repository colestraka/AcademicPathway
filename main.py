from models.course import Course

course1 = Course(
    course_id="MCS-101",
    name="Computer Science I",
    credits=4.0,
    prerequisites=[],
    requirements=["Computer Science"],
    offered_semesters=["Fall", "Spring"]
)

course2 = Course(
    course_id="MCS-102",
    name="Computer Science II",
    credits=4.0,
    prerequisites=["MCS-101"],
    requirements=["Computer Science"],
    offered_semesters=["Spring"]
)

print(course1.name)
print(course1.prerequisites)

print(course2.name)
print(course2.prerequisites)

print(course1.is_offered("Fall"))
print(course1.is_offered("Spring"))
print(course2.is_offered("Fall"))
print(course2.is_offered("Spring"))

print(course1.has_prerequisites())
print(course2.has_prerequisites())

print(course1.prerequisites_met(set()))
print(course2.prerequisites_met(set()))
print(course2.prerequisites_met({"MCS-101"}))
print(course2.prerequisites_met({"MCS-150"}))
print(course2.prerequisites_met({"MCS-101", "MCS-150"}))