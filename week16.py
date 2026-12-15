"""University Course Registration System (single-file version).

Run the app:    python course_registration.py
Run the tests:  python course_registration.py test

Sections: 1) domain classes  2) business logic + JSON storage
          3) command-line interface  4) unit tests

Inheritance map
    Person
      |-- Student ----\
      |-- Instructor --+-- TeachingAssistant   (multiple inheritance)
    Course (abstract)
      |-- OnlineCourse
      |-- InPersonCourse
    Department, Enrollment  (plain data classes)
"""
import json
import os
import sys
import tempfile
import unittest
from abc import ABC, abstractmethod
from datetime import date


# ======================================================================
# 1. DOMAIN CLASSES
# ======================================================================
# --------------------------------------------------------------------- people
class Person:
    """Base class. Uses **kwargs + super() so multiple inheritance works."""

    def __init__(self, person_id, name, email, **kwargs):
        super().__init__(**kwargs)
        self.person_id = person_id
        self.name = name
        self.email = email

    def to_dict(self):
        return {"type": type(self).__name__, "person_id": self.person_id,
                "name": self.name, "email": self.email}

    @staticmethod
    def from_dict(data):
        data = dict(data)
        kind = data.pop("type")
        return PERSON_TYPES[kind](**data)

    def __str__(self):
        return f"{self.name} ({self.person_id})"


class Student(Person):
    def __init__(self, major="Undeclared", **kwargs):
        super().__init__(**kwargs)
        self.major = major

    def to_dict(self):
        d = super().to_dict()
        d["major"] = self.major
        return d


class Instructor(Person):
    def __init__(self, department_code=None, **kwargs):
        super().__init__(**kwargs)
        self.department_code = department_code

    def to_dict(self):
        d = super().to_dict()
        d["department_code"] = self.department_code
        return d


class TeachingAssistant(Student, Instructor):
    """A grad student who both takes courses AND helps teach them.

    MRO: TeachingAssistant -> Student -> Instructor -> Person
    """

    def __init__(self, hours_per_week=10, **kwargs):
        super().__init__(**kwargs)
        self.hours_per_week = hours_per_week

    def to_dict(self):
        d = super().to_dict()
        d["hours_per_week"] = self.hours_per_week
        return d


PERSON_TYPES = {c.__name__: c for c in (Person, Student, Instructor, TeachingAssistant)}


# -------------------------------------------------------------------- courses
class Course(ABC):
    """Abstract course. Subclasses say how the course is delivered."""

    def __init__(self, code, title, credits, capacity, department_code,
                 instructor_id=None, days="", start="", end=""):
        self.code = code
        self.title = title
        self.credits = credits
        self.capacity = capacity
        self.department_code = department_code
        self.instructor_id = instructor_id
        self.days = days      # e.g. "MWF" or "TR"; empty = no fixed meeting time
        self.start = start    # "HH:MM", 24-hour, zero padded
        self.end = end

    @abstractmethod
    def delivery_info(self):
        """Human-readable description of where/how the course is delivered."""

    def meeting_text(self):
        return f"{self.days} {self.start}-{self.end}" if self.days else "No set meeting time"

    def conflicts_with(self, other):
        if not self.days or not other.days:
            return False
        shares_day = set(self.days) & set(other.days)
        return bool(shares_day) and self.start < other.end and other.start < self.end

    def to_dict(self):
        return {"type": type(self).__name__, "code": self.code, "title": self.title,
                "credits": self.credits, "capacity": self.capacity,
                "department_code": self.department_code,
                "instructor_id": self.instructor_id,
                "days": self.days, "start": self.start, "end": self.end}

    @staticmethod
    def from_dict(data):
        data = dict(data)
        kind = data.pop("type")
        return COURSE_TYPES[kind](**data)


class OnlineCourse(Course):
    def __init__(self, platform="Canvas", synchronous=False, **kwargs):
        super().__init__(**kwargs)
        self.platform = platform
        self.synchronous = synchronous

    def delivery_info(self):
        mode = "live sessions" if self.synchronous else "self-paced"
        return f"Online via {self.platform} ({mode})"

    def to_dict(self):
        d = super().to_dict()
        d.update(platform=self.platform, synchronous=self.synchronous)
        return d


class InPersonCourse(Course):
    def __init__(self, building="TBA", room="TBA", **kwargs):
        super().__init__(**kwargs)
        self.building = building
        self.room = room

    def delivery_info(self):
        return f"In person: {self.building} {self.room}"

    def to_dict(self):
        d = super().to_dict()
        d.update(building=self.building, room=self.room)
        return d


COURSE_TYPES = {c.__name__: c for c in (OnlineCourse, InPersonCourse)}


# ----------------------------------------------------------- department / etc
class Department:
    def __init__(self, code, name):
        self.code = code
        self.name = name

    def to_dict(self):
        return {"code": self.code, "name": self.name}


class Enrollment:
    """Links one student to one course. Dropped rows are kept as history."""

    def __init__(self, student_id, course_code, enrolled_on=None, status="enrolled"):
        self.student_id = student_id
        self.course_code = course_code
        self.enrolled_on = enrolled_on or date.today().isoformat()
        self.status = status  # "enrolled" or "dropped"

    @property
    def active(self):
        return self.status == "enrolled"

    def to_dict(self):
        return {"student_id": self.student_id, "course_code": self.course_code,
                "enrolled_on": self.enrolled_on, "status": self.status}


# ======================================================================
# 2. BUSINESS LOGIC + JSON STORAGE
# ======================================================================
MAX_CREDITS = 18


class RegistrationError(Exception):
    """Raised when a registration rule is broken (message is user-friendly)."""


class RegistrationSystem:
    def __init__(self):
        self.people = {}        # person_id -> Person
        self.courses = {}       # course code -> Course
        self.departments = {}   # dept code -> Department
        self.enrollments = []   # list[Enrollment]

    # ------------------------------------------------------- admin operations
    def add_department(self, dept):
        if dept.code in self.departments:
            raise RegistrationError(f"Department {dept.code} already exists.")
        self.departments[dept.code] = dept

    def add_person(self, person):
        if person.person_id in self.people:
            raise RegistrationError(f"ID {person.person_id} is already in use.")
        self.people[person.person_id] = person

    def add_course(self, course):
        if course.code in self.courses:
            raise RegistrationError(f"Course {course.code} already exists.")
        if course.department_code not in self.departments:
            raise RegistrationError(f"Unknown department {course.department_code}.")
        if course.instructor_id is not None:
            if not isinstance(self.people.get(course.instructor_id), Instructor):
                raise RegistrationError("Instructor ID not found.")
        self.courses[course.code] = course

    def remove_course(self, code):
        self.courses.pop(code, None)
        for e in self.enrollments:
            if e.course_code == code and e.active:
                e.status = "dropped"

    # ------------------------------------------------------------- queries
    def seats_taken(self, code):
        return sum(1 for e in self.enrollments if e.course_code == code and e.active)

    def seats_left(self, code):
        return self.courses[code].capacity - self.seats_taken(code)

    def available_courses(self):
        return [c for c in self.courses.values() if self.seats_left(c.code) > 0]

    def schedule(self, student_id):
        codes = [e.course_code for e in self.enrollments
                 if e.student_id == student_id and e.active]
        return sorted((self.courses[c] for c in codes), key=lambda c: (c.days, c.start))

    def roster(self, code):
        return [self.people[e.student_id] for e in self.enrollments
                if e.course_code == code and e.active]

    def courses_taught_by(self, instructor_id):
        return [c for c in self.courses.values() if c.instructor_id == instructor_id]

    # ----------------------------------------------------- student operations
    def register(self, student_id, code):
        student = self.people.get(student_id)
        if not isinstance(student, Student):
            raise RegistrationError("Student ID not found.")
        course = self.courses.get(code)
        if course is None:
            raise RegistrationError(f"Course {code} does not exist.")
        current = self.schedule(student_id)
        if any(c.code == code for c in current):
            raise RegistrationError(f"Already registered for {code}.")
        if course.instructor_id == student_id:      # possible for a TeachingAssistant
            raise RegistrationError("You cannot enroll in a course you teach.")
        if self.seats_left(code) <= 0:
            raise RegistrationError(f"{code} is full.")
        for other in current:
            if course.conflicts_with(other):
                raise RegistrationError(
                    f"Time conflict with {other.code} ({other.meeting_text()}).")
        if sum(c.credits for c in current) + course.credits > MAX_CREDITS:
            raise RegistrationError(f"That would exceed {MAX_CREDITS} credits.")
        self.enrollments.append(Enrollment(student_id, code))

    def drop(self, student_id, code):
        for e in self.enrollments:
            if e.student_id == student_id and e.course_code == code and e.active:
                e.status = "dropped"
                return
        raise RegistrationError(f"You are not registered for {code}.")

    # --------------------------------------------------------- persistence
    def to_dict(self):
        return {"departments": [d.to_dict() for d in self.departments.values()],
                "people": [p.to_dict() for p in self.people.values()],
                "courses": [c.to_dict() for c in self.courses.values()],
                "enrollments": [e.to_dict() for e in self.enrollments]}

    @classmethod
    def from_dict(cls, data):
        s = cls()
        for d in data.get("departments", []):
            s.departments[d["code"]] = Department(**d)
        for p in data.get("people", []):
            person = Person.from_dict(p)
            s.people[person.person_id] = person
        for c in data.get("courses", []):
            course = Course.from_dict(c)
            s.courses[course.code] = course
        s.enrollments = [Enrollment(**e) for e in data.get("enrollments", [])]
        return s

    def save(self, path):
        tmp = path + ".tmp"          # write-then-rename so a crash can't corrupt data
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))


def sample_system():
    """Starter data so the app is usable on first run."""
    s = RegistrationSystem()
    s.add_department(Department("CS", "Computer Science"))
    s.add_department(Department("MATH", "Mathematics"))
    s.add_person(Instructor(person_id="I100", name="Dr. Ada Byron",
                            email="ada@uni.edu", department_code="CS"))
    s.add_person(Instructor(person_id="I200", name="Dr. Emmy Noether",
                            email="emmy@uni.edu", department_code="MATH"))
    s.add_person(Student(person_id="S001", name="Sam Rivera",
                         email="sam@uni.edu", major="CS"))
    s.add_person(Student(person_id="S002", name="Priya Patel",
                         email="priya@uni.edu", major="Math"))
    s.add_person(TeachingAssistant(person_id="T001", name="Jordan Lee",
                                   email="jordan@uni.edu", major="CS",
                                   department_code="CS", hours_per_week=15))
    s.add_course(InPersonCourse(code="CS101", title="Intro to Programming", credits=4,
                                capacity=30, department_code="CS", instructor_id="I100",
                                days="MWF", start="09:00", end="09:50",
                                building="Science", room="204"))
    s.add_course(OnlineCourse(code="CS240", title="Data Structures", credits=3,
                              capacity=2, department_code="CS", instructor_id="I100",
                              days="TR", start="13:00", end="14:15",
                              platform="Zoom", synchronous=True))
    s.add_course(InPersonCourse(code="MATH150", title="Calculus I", credits=4,
                                capacity=40, department_code="MATH", instructor_id="I200",
                                days="MWF", start="09:30", end="10:20",
                                building="Hall", room="12"))
    s.add_course(OnlineCourse(code="MATH220", title="Discrete Math", credits=3,
                              capacity=25, department_code="MATH", instructor_id="I200",
                              platform="Canvas", synchronous=False))
    return s


# ======================================================================
# 3. COMMAND-LINE INTERFACE
# ======================================================================
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "university.json")


def load_or_create():
    if os.path.exists(DATA_FILE):
        return RegistrationSystem.load(DATA_FILE)
    system = sample_system()
    system.save(DATA_FILE)
    return system


def show_courses(system, courses):
    if not courses:
        print("  (none)")
    for c in courses:
        inst = system.people.get(c.instructor_id)
        print(f"  {c.code:8} {c.title:24} {c.credits} cr | {c.meeting_text():18} | "
              f"{c.delivery_info()} | {inst.name if inst else 'TBA'} | "
              f"seats left: {system.seats_left(c.code)}")


def ask(prompt):
    return input(prompt).strip()


# ------------------------------------------------------------------- student
def student_menu(system):
    sid = ask("Student ID: ")
    me = system.people.get(sid)
    if not isinstance(me, Student):
        print("  ! No student with that ID.")
        return
    print(f"\nWelcome, {me.name}!")
    while True:
        print("\n[Student] 1) Available courses  2) Register  3) Drop  "
              "4) My schedule  0) Back")
        choice = ask("> ")
        try:
            if choice == "1":
                show_courses(system, system.available_courses())
            elif choice == "2":
                system.register(sid, ask("Course code: ").upper())
                system.save(DATA_FILE)
                print("  Registered.")
            elif choice == "3":
                system.drop(sid, ask("Course code: ").upper())
                system.save(DATA_FILE)
                print("  Dropped.")
            elif choice == "4":
                mine = system.schedule(sid)
                show_courses(system, mine)
                print(f"  Total credits: {sum(c.credits for c in mine)}")
            elif choice == "0":
                return
        except RegistrationError as err:
            print(f"  ! {err}")


# ---------------------------------------------------------------- instructor
def instructor_menu(system):
    iid = ask("Instructor ID: ")
    me = system.people.get(iid)
    if not isinstance(me, Instructor):
        print("  ! No instructor with that ID.")
        return
    mine = system.courses_taught_by(iid)
    print(f"\nWelcome, {me.name}! Your courses:")
    for c in mine:
        print(f"  {c.code} {c.title} ({system.seats_taken(c.code)}/{c.capacity})")
        for s in system.roster(c.code):
            print(f"      - {s}")


# --------------------------------------------------------------------- admin
def admin_menu(system):
    while True:
        print("\n[Admin] 1) All courses  2) Add department  3) Add course  "
              "4) Remove course  0) Back")
        choice = ask("> ")
        try:
            if choice == "1":
                show_courses(system, system.courses.values())
            elif choice == "2":
                system.add_department(Department(ask("Code: ").upper(), ask("Name: ")))
            elif choice == "3":
                kind = ask("Type (online/inperson): ").lower()
                common = dict(code=ask("Code: ").upper(), title=ask("Title: "),
                              credits=int(ask("Credits: ")),
                              capacity=int(ask("Capacity: ")),
                              department_code=ask("Department code: ").upper(),
                              instructor_id=ask("Instructor ID: ") or None,
                              days=ask("Days (e.g. MWF, blank if none): ").upper())
                if common["days"]:
                    common["start"] = ask("Start HH:MM: ")
                    common["end"] = ask("End HH:MM: ")
                if kind == "online":
                    course = OnlineCourse(platform=ask("Platform: "), **common)
                else:
                    course = InPersonCourse(building=ask("Building: "),
                                            room=ask("Room: "), **common)
                system.add_course(course)
            elif choice == "4":
                system.remove_course(ask("Course code: ").upper())
            elif choice == "0":
                return
            if choice in {"2", "3", "4"}:
                system.save(DATA_FILE)
                print("  Saved.")
        except (RegistrationError, ValueError) as err:
            print(f"  ! {err}")


def main():
    system = load_or_create()
    while True:
        print("\n=== University Course Registration ===")
        print("1) Student  2) Instructor  3) Administrator  0) Quit")
        choice = ask("> ")
        if choice == "1":
            student_menu(system)
        elif choice == "2":
            instructor_menu(system)
        elif choice == "3":
            admin_menu(system)
        elif choice == "0":
            break


# ======================================================================
# 4. UNIT TESTS
# ======================================================================
class Tests(unittest.TestCase):
    def setUp(self):
        self.s = sample_system()

    def test_multiple_inheritance(self):
        ta = self.s.people["T001"]
        self.assertIsInstance(ta, Student)
        self.assertIsInstance(ta, Instructor)
        self.assertEqual([c.__name__ for c in TeachingAssistant.__mro__][:4],
                         ["TeachingAssistant", "Student", "Instructor", "Person"])
        self.assertEqual(ta.major, "CS")
        self.assertEqual(ta.department_code, "CS")

    def test_register_and_schedule(self):
        self.s.register("S001", "CS101")
        self.assertEqual([c.code for c in self.s.schedule("S001")], ["CS101"])
        with self.assertRaises(RegistrationError):
            self.s.register("S001", "CS101")          # duplicate

    def test_time_conflict(self):
        self.s.register("S001", "CS101")
        with self.assertRaises(RegistrationError):
            self.s.register("S001", "MATH150")        # overlaps MWF 9:00-9:50

    def test_full_course_and_drop(self):
        self.s.register("S001", "CS240")
        self.s.register("S002", "CS240")
        with self.assertRaises(RegistrationError):
            self.s.register("T001", "CS240")          # capacity 2
        self.s.drop("S001", "CS240")
        self.s.register("T001", "CS240")              # seat freed

    def test_drop_not_registered(self):
        with self.assertRaises(RegistrationError):
            self.s.drop("S001", "CS101")

    def test_json_round_trip(self):
        self.s.register("S001", "CS101")
        path = os.path.join(tempfile.mkdtemp(), "u.json")
        self.s.save(path)
        loaded = RegistrationSystem.load(path)
        self.assertIsInstance(loaded.people["T001"], TeachingAssistant)
        self.assertIsInstance(loaded.courses["CS240"], OnlineCourse)
        self.assertEqual([c.code for c in loaded.schedule("S001")], ["CS101"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        main()
