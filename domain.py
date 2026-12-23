from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


@dataclass
class Institute:
    name: str
    address: str


@dataclass
class Project:
    name: str
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("Проект не может закончиться до начала.")


@dataclass
class Course:
    id: int
    name: str
    weekly_hours: int

    def __post_init__(self) -> None:
        if self.weekly_hours <= 0:
            raise ValueError("Укажите положительную длительность курса.")


@dataclass
class Participation:
    project: Project  # UML "0..*" --> "1" Project
    hours: int

    def __post_init__(self) -> None:
        if self.hours <= 0:
            raise ValueError("Число часов должно быть больше нуля.")


@dataclass
class Employee(ABC):
    ssn: str
    name: str
    email: str

    @abstractmethod
    def role(self) -> str:
        raise NotImplementedError


@dataclass
class AdministrativeEmployee(Employee):

    def role(self) -> str:
        return "Административный сотрудник"


@dataclass
class ResearchAssociate(Employee):
    field: str
    institutes: tuple[Institute, ...]  # UML "0..*" --> "1..*" Institute
    work: list[Participation]  # UML "1" *-- "0..*" Participation

    def __post_init__(self) -> None:
        if not self.institutes or not self.field.strip():
            raise ValueError("Нужны кафедра и область исследований.")

    def role(self) -> str:
        return "Научный сотрудник"

    def join(self, project: Project, hours: int) -> None:
        if any(p.project.name == project.name for p in self.work):
            raise ValueError("Сотрудник уже участвует в этом проекте.")
        self.work.append(Participation(project, hours))

    def project_hours(self) -> int:
        return sum(p.hours for p in self.work)


@dataclass
class Lecturer(ResearchAssociate):
    courses: list[Course]  # UML "0..*" --> "0..*" Course

    def role(self) -> str:
        return "Преподаватель"

    def teach(self, course: Course) -> None:
        if any(c.id == course.id for c in self.courses):
            raise ValueError("Этот курс уже закреплён за преподавателем.")
        self.courses.append(course)

    def weekly_hours(self) -> int:
        return sum(c.weekly_hours for c in self.courses)


@dataclass
class Faculty:
    name: str
    dean: Employee  # UML "0..*" --> "1" Employee
    institutes: tuple[Institute, ...]  # UML "1" *-- "1..*" Institute


@dataclass
class University:
    name: str
    faculties: tuple[Faculty, ...]  # UML "1" *-- "1..*" Faculty
    staff: dict[str, Employee]  # UML "1" o-- "1..*" Employee
    projects: dict[str, Project]  # UML "1" o-- "0..*" Project
    courses: dict[int, Course]  # UML "1" o-- "0..*" Course

    def __post_init__(self) -> None:
        if not self.faculties or any(not f.institutes for f in self.faculties):
            raise ValueError("Укажите факультеты и их кафедры.")
        if any(self.staff.get(f.dean.ssn) is not f.dean for f in self.faculties):
            raise ValueError("Декан должен быть сотрудником университета.")
        if any(key != c.id for key, c in self.courses.items()):
            raise ValueError("Ключ курса должен совпадать с его уникальным ID.")
        if any(key != p.name for key, p in self.projects.items()):
            raise ValueError("Название проекта должно быть уникальным.")
        people = list(self.staff.values())
        self.staff = {}
        for person in people:
            self.register(person)

    def headcount(self) -> int:
        return len(self.staff)

    def register(self, person: Employee) -> None:
        if not (person.ssn.strip() and person.name.strip() and "@" in person.email):
            raise ValueError("Проверьте код, имя и электронную почту.")
        if person.ssn in self.staff:
            raise ValueError("Сотрудник с таким кодом уже есть.")
        if isinstance(person, ResearchAssociate):
            known = [i for f in self.faculties for i in f.institutes]
            if any(i not in known for i in person.institutes):
                raise ValueError("Кафедра не входит в университет.")
        self.staff[person.ssn] = person

    def researcher(self, ssn: str) -> ResearchAssociate:
        person = self.staff.get(ssn)
        if not isinstance(person, ResearchAssociate):
            raise ValueError("Научный сотрудник не найден.")
        return person

    def assign_project(self, ssn: str, name: str, hours: int) -> None:
        person = self.researcher(ssn)
        if name not in self.projects:
            raise ValueError("Проект не найден.")
        person.join(self.projects[name], hours)

    def assign_course(self, ssn: str, cid: int) -> None:
        person = self.researcher(ssn)
        if not isinstance(person, Lecturer):
            raise ValueError("Вести курс может только преподаватель.")
        if cid not in self.courses:
            raise ValueError("Курс не найден.")
        person.teach(self.courses[cid])
