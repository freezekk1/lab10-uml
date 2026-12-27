import inspect
import io
import re
import unittest
from datetime import date
from contextlib import redirect_stdout
from unittest.mock import patch

import main
import domain
import roundtrip
from domain import (
    AdministrativeEmployee, Course, Employee, Faculty, Institute,
    Lecturer, Project, ResearchAssociate, University,
)


class UniversityTests(unittest.TestCase):
    def setUp(self):
        self.u = main.demo()
        self.lecturer = self.u.researcher("S01")
        self.name = "Цифровой кампус"

    def test_staff_and_teaching_hours(self):
        self.assertEqual(self.u.headcount(), 5)
        self.assertEqual(self.lecturer.weekly_hours(), 4)
        self.assertEqual(len(self.u.researcher("S02").institutes), 2)
        self.assertIsInstance(self.u.faculties[0].dean, AdministrativeEmployee)
        with self.assertRaises(TypeError):
            Employee("D", "Имя", "a@example.org")

    def test_register_lecturer(self):
        data = ["S05", "Ирина", "i@example.org", "Базы", "1 2", "да"]
        with patch("builtins.input", side_effect=data * 2), redirect_stdout(io.StringIO()):
            main.register(self.u)
            with self.assertRaises(ValueError):
                main.register(self.u)
        self.assertEqual(self.u.headcount(), 6)
        self.assertIsInstance(self.u.staff["S05"], Lecturer)
        self.assertEqual(len(self.u.staff["S05"].institutes), 2)

    def test_requires_existing_department(self):
        with self.assertRaises(ValueError):
            ResearchAssociate("X", "A", "a@b", "ИИ", (), [])
        outsider = Institute("Другая", "1")
        with self.assertRaises(ValueError):
            self.u.register(ResearchAssociate("X", "A", "a@b", "ИИ", (outsider,), []))
        self.assertEqual(self.u.headcount(), 5)

    def test_dean_must_be_on_staff(self):
        other = AdministrativeEmployee("D02", "Елена", "e@example.org")
        faculty = Faculty("Физика", other, self.lecturer.institutes)
        with self.assertRaises(ValueError):
            University("Вуз", (faculty,), self.u.staff, {}, {})

    def test_project_entry_and_duplicate(self):
        self.u.assign_project("S01", self.name, 36)
        self.assertIs(self.lecturer.work[0].project, self.u.projects[self.name])
        with self.assertRaises(ValueError):
            self.u.assign_project("S01", self.name, 10)
        self.assertEqual(self.lecturer.project_hours(), 36)
        self.assertEqual(self.lecturer.weekly_hours(), 4)

    def test_invalid_assignments_are_atomic(self):
        for args in [("S01", self.name, 0), ("S01", self.name, -1),
                     ("S01", "?", 12), ("D01", self.name, 5), ("?", self.name, 3)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.u.assign_project(*args)
        self.assertEqual(self.lecturer.work, [])

    def test_teaching_constraints(self):
        self.u.assign_course("S01", 102)
        for args in [("S01", 102), ("S01", 500), ("S02", 101), ("D01", 101)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.u.assign_course(*args)
        self.assertEqual(self.lecturer.weekly_hours(), 6)

    def test_dates_and_duration(self):
        with self.assertRaises(ValueError):
            Project("P", date(2027, 1, 1), date(2026, 12, 31))
        with self.assertRaises(ValueError):
            Course(200, "Теория графов", 0)

    def session(self, *answers):
        out = io.StringIO()
        with patch("builtins.input", side_effect=[*answers, "0"]), redirect_stdout(out):
            main.main()
        return out.getvalue()

    def test_project_menu(self):
        out = self.session("3", "1", "1", "36", "3", "1", "1", "36", "1")
        self.assertIn("добавлено 36 ч", out)
        self.assertIn("уже участвует", out)
        self.assertIn("84 ч", out)
        self.assertNotIn("120 ч", out)

    def test_course_menu(self):
        out = self.session("4", "1", "2", "1")
        self.assertIn("8 ч/нед.", out)
        self.assertIn("Соломатин", out)

    def test_registration_menu(self):
        out = self.session("2", "S05", "Новый сотрудник", "x@example.org",
                           "Графы", "1 2", "нет", "1")
        self.assertIn("Новый сотрудник   |   Научный сотрудник   |   ПиИТ, ИС", out)

    def test_invalid_input(self):
        out = self.session("8", "3", "0", "3", "1", "1", "abc", "1")
        self.assertIn("Такого номера нет", out)
        self.assertIn("Введите целое число", out)
        self.assertIn("48 ч", out)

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
