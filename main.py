"""Лабораторная № 10. Учет научно-педагогической нагрузки ФКН ВГУ."""
from datetime import date

from domain import (
    AdministrativeEmployee, Course, Faculty, Institute, Lecturer, Project,
    ResearchAssociate, University,
)


def demo():
    """Кафедры и преподаватели ФКН ВГУ. Петров и нагрузка вымышлены."""
    address = "Воронеж, Университетская пл., 1"
    piit = Institute("ПиИТ — программирование и информационные технологии", address)
    systems = Institute("ИС — информационные системы", address)
    digital = Institute("ЦТ — цифровые технологии", address)
    security = Institute("ТОиЗИ — технологии обработки и защиты информации", address)
    control = Institute("ИТУ — информационные технологии управления", address)
    dean = AdministrativeEmployee("D01", "Крыловецкий Александр Абрамович", "d01@example.org")
    faculty = Faculty("Факультет компьютерных наук", dean,
                      (piit, systems, digital, security, control))
    staff = [
        dean,
        Lecturer("S01", "Соломатин Дмитрий Иванович", "s01@example.org",
                 "Программирование", (piit,), [], []),
        Lecturer("S03", "Нужных Алексей Васильевич", "s03@example.org",
                 "Алгоритмы", (piit,), [], []),
        Lecturer("S04", "Чекмарев Андрей Игоревич", "s04@example.org",
                 "Проектирование ПО", (piit,), [], []),
        ResearchAssociate("S02", "Петров Максим Олегович", "s02@example.org",
                          "Анализ данных", (systems, digital), []),
    ]
    projects = [
        Project("Цифровой кампус", date(2026, 2, 1), date(2026, 12, 31)),
        Project("Лаборатория ИИ", date(2026, 9, 1), date(2027, 6, 30)),
    ]
    courses = [Course(101, "Программирование", 4), Course(102, "UML-моделирование", 2)]
    u = University("Воронежский государственный университет", (faculty,),
                   {x.ssn: x for x in staff}, {x.name: x for x in projects},
                   {x.id: x for x in courses})
    u.assign_course("S01", 101)
    u.assign_course("S03", 102)
    u.assign_project("S02", "Лаборатория ИИ", 48)
    return u


def people(u, kind=ResearchAssociate):
    return [person for person in u.staff.values() if isinstance(person, kind)]


def totals(u):
    hours = sum(x.project_hours() for x in people(u))
    weekly = sum(x.weekly_hours() for x in people(u, Lecturer))
    print(f"Проекты за весь период: {hours} ч   |   Занятия: {weekly} ч/нед.")


def report(u):
    print(f"В учебном примере сотрудников: {u.headcount()}, научных: {len(people(u))}")
    for faculty in u.faculties:
        print(f"{faculty.name}   |   Декан: {faculty.dean.name}")
        print("Кафедры:")
        for dep in faculty.institutes:
            print(f"  {dep.name}")
    for x in people(u):
        deps = ", ".join(d.name.split(" — ")[0] for d in x.institutes)
        print(f"\n{x.name}   |   {x.role()}   |   {deps}")
        print(f"  Область исследований: {x.field}")
        for item in x.work:
            print(f"  Проект: {item.project.name} — {item.hours} ч")
        if isinstance(x, Lecturer):
            for course in x.courses:
                print(f"  Курс: {course.name} — {course.weekly_hours} ч/нед.")
        if not x.work and not (isinstance(x, Lecturer) and x.courses):
            print("  Назначений нет")
    totals(u)


def number(value):
    try:
        return int(value)
    except ValueError:
        raise ValueError("Введите целое число.") from None


def choose(title, items, label, multiple=False):
    print(title)
    for i, item in enumerate(items, 1):
        print(f"  {i}. {label(item)}")
    raw = input("Номера через пробел: " if multiple else "Номер: ")
    indices = [number(n) for n in raw.split()]
    if not indices or (not multiple and len(indices) != 1):
        raise ValueError("Проверьте количество выбранных пунктов.")
    if any(n < 1 or n > len(items) for n in indices):
        raise ValueError("Такого номера нет.")
    selected = tuple(items[i - 1] for i in dict.fromkeys(indices))
    return selected if multiple else selected[0]


def register(u):
    code = input("Учебный код сотрудника: ").strip()
    name = input("ФИО: ").strip()
    email = input("Учебная почта: ").strip()
    field = input("Область исследований: ").strip()
    deps = [dep for faculty in u.faculties for dep in faculty.institutes]
    selected = choose("Кафедры", deps, lambda x: x.name, multiple=True)
    answer = input("Ведёт занятия (да/нет)? ").strip().lower()
    if answer not in ("да", "нет"):
        raise ValueError("Ответьте «да» или «нет».")
    args = (code, name, email, field, selected, [])
    u.register(Lecturer(*args, []) if answer == "да" else ResearchAssociate(*args))
    print(f"Сотрудник зарегистрирован: {name}")


def assign_project(u):
    person = choose("Научные сотрудники", people(u), lambda x: x.name)
    project = choose("Проекты", list(u.projects.values()), lambda x: x.name)
    hours = number(input("Часы за весь проект: "))
    u.assign_project(person.ssn, project.name, hours)
    print(f"{person.name} — «{project.name}», добавлено {hours} ч")
    totals(u)


def assign_course(u):
    person = choose("Преподаватели", people(u, Lecturer), lambda x: x.name)
    course = choose("Курсы", list(u.courses.values()),
                    lambda c: f"{c.name} ({c.weekly_hours} ч/нед.)")
    u.assign_course(person.ssn, course.id)
    print(f"{person.name} ведёт курс «{course.name}»")
    totals(u)


def main():
    u = demo()
    print("Университетская информационная система")
    print(u.name, "•", u.faculties[0].name)
    print("Учебный пример. Коды, проекты и нагрузка условные.")
    totals(u)
    actions = {"1": report, "2": register, "3": assign_project, "4": assign_course}
    while True:
        print("\n1. Просмотреть нагрузку сотрудников\n2. Зарегистрировать научного сотрудника"
              "\n3. Назначить сотрудника на проект\n4. Закрепить курс за преподавателем\n0. Выход")
        try:
            choice = input("Выберите действие: ").strip()
            if choice == "0":
                return
            if choice not in actions:
                print("Введите номер от 0 до 4.")
                continue
            actions[choice](u)
        except ValueError as exc:
            print(f"Ошибка: {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\nРабота завершена.")
            return


if __name__ == "__main__":
    main()
