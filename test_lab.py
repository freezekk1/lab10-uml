import inspect
import io
import re
import unittest
from datetime import date
from urllib.parse import urlencode

import app
import domain
import roundtrip
from domain import (
    AdministrativeEmployee, Course, Employee, Faculty, Institute,
    Lecturer, Project, ResearchAssociate, University,
)


class UniversityTests(unittest.TestCase):
    def setUp(self):
        self.u = app.demo()
        self.anna = self.u.researcher("S01")
        self.name = "Цифровой кампус"

    def test_staff_and_teaching_hours(self):
        self.assertEqual(self.u.headcount(), 4)
        self.assertEqual(self.anna.weekly_hours(), 4)
        self.assertEqual(len(self.anna.institutes), 2)
        self.assertIsInstance(self.u.faculties[0].dean, AdministrativeEmployee)
        with self.assertRaises(TypeError):
            Employee("D", "Имя", "a@example.org")

    def test_register_lecturer(self):
        data = dict(ssn=["S04"], name=["Ирина"], email=["i@example.org"],
                    field=["Графы"], dep=["0", "1"], lecturer=["on"])
        app.submit(self.u, "/register", data)
        self.assertEqual(self.u.headcount(), 5)
        self.assertIsInstance(self.u.staff["S04"], Lecturer)
        self.assertEqual(len(self.u.staff["S04"].institutes), 2)
        with self.assertRaises(ValueError):
            app.submit(self.u, "/register", data)

    def test_requires_existing_department(self):
        with self.assertRaises(ValueError):
            ResearchAssociate("X", "A", "a@b", "ИИ", (), [])
        outsider = Institute("Другая", "1")
        with self.assertRaises(ValueError):
            self.u.register(ResearchAssociate("X", "A", "a@b", "ИИ", (outsider,), []))
        self.assertEqual(self.u.headcount(), 4)

    def test_dean_must_be_on_staff(self):
        other = AdministrativeEmployee("D02", "Елена", "e@example.org")
        faculty = Faculty("Физика", other, self.anna.institutes)
        with self.assertRaises(ValueError):
            University("Вуз", (faculty,), self.u.staff, {}, {})

    def test_project_entry_and_duplicate(self):
        self.u.assign_project("S01", self.name, 36)
        self.assertIs(self.anna.work[0].project, self.u.projects[self.name])
        with self.assertRaises(ValueError):
            self.u.assign_project("S01", self.name, 10)
        self.assertEqual(self.anna.project_hours(), 36)
        self.assertEqual(self.anna.weekly_hours(), 4)

    def test_invalid_assignments_are_atomic(self):
        for args in [("S01", self.name, 0), ("S01", self.name, -1),
                     ("S01", "?", 12), ("D01", self.name, 5), ("?", self.name, 3)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.u.assign_project(*args)
        self.assertEqual(self.anna.work, [])

    def test_teaching_constraints(self):
        self.u.assign_course("S01", 102)
        for args in [("S01", 102), ("S01", 500), ("S02", 101), ("D01", 101)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.u.assign_course(*args)
        self.assertEqual(self.anna.weekly_hours(), 6)

    def test_dates_and_duration(self):
        with self.assertRaises(ValueError):
            Project("P", date(2027, 1, 1), date(2026, 12, 31))
        with self.assertRaises(ValueError):
            Course(200, "Теория графов", 0)

    def test_web_form_and_dashboard(self):
        handle = app.application(self.u)
        body = urlencode(dict(ssn="S01", project=self.name, hours=36)).encode()
        response = []
        handle({"REQUEST_METHOD": "POST", "PATH_INFO": "/project",
                "wsgi.input": io.BytesIO(body), "CONTENT_LENGTH": str(len(body))},
               lambda status, headers: response.append(status))
        self.assertEqual(response, ["303 See Other"])
        html = handle({"REQUEST_METHOD": "GET", "PATH_INFO": "/"}, lambda *_: None)[0].decode()
        self.assertIn("добавлено 36 ч", html)
        self.assertIn("<strong>84</strong>", html)

    def test_model_round_trip(self):
        roundtrip.main("check")

    def test_sequence_calls_match_domain_signatures(self):
        source = (roundtrip.ROOT / "uml/sequence.puml").read_text(encoding="utf-8")
        classes = {alias: getattr(domain, name) for name, alias in
                   re.findall(r'participant "\w+ : (\w+)" as (\w+)', source)}
        messages = re.findall(r'-> (\w+) : (<<create>> )?(\w+)\((.*?)\)', source)
        self.assertEqual(len(messages), 5)
        for alias, create, name, args in messages:
            target = classes[alias]
            if create:
                self.assertEqual(name, target.__name__)
                operation = target
            else:
                operation = getattr(target, name)
            parameters = [p for p in inspect.signature(operation).parameters if p != "self"]
            self.assertEqual(parameters, args.split(", ") if args else [])


if __name__ == "__main__":
    unittest.main()
