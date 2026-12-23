"""Повторяемый пример UC-03 с тем же обработчиком, что и у формы."""
from app import demo, submit
from domain import ResearchAssociate, Lecturer


def show(u):
    researchers = [p for p in u.staff.values() if isinstance(p, ResearchAssociate)]
    project = sum(p.project_hours() for p in researchers)
    weekly = sum(p.weekly_hours() for p in researchers if isinstance(p, Lecturer))
    print(f"Проекты за весь период: {project} ч    Занятия: {weekly} ч/нед.")


def main():
    u = demo()
    print(f"{u.name}  /  {u.faculties[0].name}  /  В штате: {u.headcount()}")
    show(u)
    data = {"ssn": ["S01"], "project": ["Цифровой кампус"], "hours": ["36"]}
    print()
    print("UC-03  Назначить сотрудника на проект")
    print(submit(u, "/project", data))
    show(u)
    print()
    try:
        submit(u, "/project", data)
    except ValueError as exc:
        print(f"Повторный ввод: {exc}")
    show(u)


if __name__ == "__main__":
    main()
