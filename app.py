"""Local, single-user demonstration. Run with python app.py."""
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from domain import (
    AdministrativeEmployee, Course, Faculty, Institute, Lecturer, Project,
    ResearchAssociate, University,
)

ROOT = Path(__file__).resolve().parent


def demo():
    ai = Institute("Интеллектуальные системы", "Университетская пл., 1")
    se = Institute("Программная инженерия", "ул. Научная, 12")
    dean = AdministrativeEmployee("D01", "Мария Соколова", "dean@example.org")
    faculty = Faculty("Компьютерные науки", dean, (ai, se))
    anna = Lecturer("S01", "Анна Белова", "anna@example.org", "Анализ данных", (ai, se), [], [])
    ivan = ResearchAssociate("S02", "Иван Орлов", "ivan@example.org", "Робототехника", (ai,), [])
    olga = Lecturer("S03", "Ольга Громова", "olga@example.org", "Архитектура ПО", (se,), [], [])
    projects = [
        Project("Цифровой кампус", date(2026, 2, 1), date(2026, 12, 31)),
        Project("Лаборатория ИИ", date(2026, 9, 1), date(2027, 6, 30)),
    ]
    courses = [Course(101, "Машинное обучение", 4), Course(102, "UML-моделирование", 2)]
    university = University("Учебный университет", (faculty,),
                            {p.ssn: p for p in (dean, anna, ivan, olga)},
                            {p.name: p for p in projects}, {c.id: c for c in courses})
    university.assign_course("S01", 101)
    university.assign_course("S03", 102)
    university.assign_project("S02", projects[1].name, 48)
    return university


def departments(u):
    return [i for f in u.faculties for i in f.institutes]


def submit(u, path, data):
    def value(key):
        return data[key][0].strip()

    if path == "/register":
        ids = sorted({int(k) for k in data.get("dep", [])})
        items = departments(u)
        if any(k < 0 or k >= len(items) for k in ids):
            raise ValueError("Кафедра не найдена.")
        params = (value("ssn"), value("name"), value("email"), value("field"),
                  tuple(items[k] for k in ids), [])
        person = Lecturer(*params, []) if "lecturer" in data else ResearchAssociate(*params)
        u.register(person)
        return f"{person.name} теперь в штате университета."
    if path == "/project":
        ssn, name, hours = value("ssn"), value("project"), int(value("hours"))
        u.assign_project(ssn, name, hours)
        return f"{u.staff[ssn].name} · проект «{name}» · добавлено {hours} ч"
    if path == "/course":
        ssn, cid = value("ssn"), int(value("course"))
        u.assign_course(ssn, cid)
        return f"{u.staff[ssn].name} ведёт курс «{u.courses[cid].name}»."
    raise ValueError("Неизвестная операция.")


def options(pairs):
    return "".join(f'<option value="{escape(str(k))}">{escape(v)}</option>' for k, v in pairs)


def dashboard(u, message="", error=False):
    people = [p for p in u.staff.values() if isinstance(p, ResearchAssociate)]
    teachers = [p for p in people if isinstance(p, Lecturer)]
    rows = []
    for p in people:
        work = "<br>".join(f"{escape(x.project.name)} · {x.hours} ч" for x in p.work)
        courses = ""
        if isinstance(p, Lecturer):
            courses = "<br>".join(f"{escape(c.name)} · {c.weekly_hours} ч" for c in p.courses)
        rows.append(f"""<tr><td><strong>{escape(p.name)}</strong><small>{p.role()}</small></td>
          <td>{escape(p.field)}<small>{escape(" / ".join(i.name for i in p.institutes))}</small></td>
          <td>{work or "—"}</td><td>{courses or "—"}</td></tr>""")
    summary = "".join(f"<p>{escape(f.name)} · декан {escape(f.dean.name)}</p>" for f in u.faculties)
    deps = "".join(f'<label class="choice"><input type="checkbox" name="dep" value="{k}">'
                   f'{escape(i.name)} · {escape(i.address)}</label>'
                   for k, i in enumerate(departments(u)))
    notice = ""
    if message:
        notice = f'<div role="status" class="{"error" if error else "ok"}">{escape(message)}</div>'
    style = (ROOT / "style.css").read_text(encoding="utf-8")
    return f"""<!doctype html><html lang="ru"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Университетская информационная система</title><style>{style}</style>
    <body><header><div><b>Университетская информационная система</b>
    <span>{escape(u.name)}</span></div></header>
    <main><h1>Нагрузка сотрудников</h1>{summary}
    <section class="metrics">
      <div>Всего в штате<strong>{u.headcount()}</strong></div>
      <div>Научные сотрудники<strong>{len(people)}</strong></div>
      <div>Часы по проектам<strong>{sum(p.project_hours() for p in people)}</strong></div>
      <div>Занятия в неделю<strong>{sum(p.weekly_hours() for p in teachers)} ч</strong></div>
    </section>{notice}
    <section class="roster"><table><thead><tr><th>Сотрудник</th><th>Область и кафедры</th>
    <th>Проекты · всего</th><th>Курсы · в неделю</th></tr></thead>
    <tbody>{"".join(rows)}</tbody></table></section>
    <div class="forms">
    <form action="/project" method="post"><h2>Участие в проекте</h2>
    <label>Научный сотрудник<select name="ssn">{options((p.ssn,p.name) for p in people)}</select></label>
    <label>Проект<select name="project">
    {options((p.name, f"{p.name} · {p.start:%d.%m.%Y} – {p.end:%d.%m.%Y}") for p in u.projects.values())}
    </select></label><label>Часы за весь проект<input name="hours" type="number" min="1" required></label>
    <button>Назначить на проект</button></form>
    <form action="/course" method="post"><h2>Учебная нагрузка</h2>
    <label>Преподаватель<select name="ssn">{options((p.ssn,p.name) for p in teachers)}</select></label>
    <label>Курс<select name="course">{options((c.id, f"{c.id} · {c.name} · {c.weekly_hours} ч/нед.") for c in u.courses.values())}</select></label>
    <button>Закрепить курс</button></form></div>
    <details><summary>Зарегистрировать научного сотрудника</summary><form action="/register" method="post">
    <label>Социальный код<input name="ssn" required></label><label>Имя<input name="name" required></label>
    <label>Электронная почта<input type="email" name="email" required></label>
    <label>Область исследований<input name="field" required></label>
    <fieldset><legend>Кафедры</legend>{deps}</fieldset>
    <label class="choice"><input type="checkbox" name="lecturer">Преподаватель</label>
    <button>Зарегистрировать</button></form></details>
    </main></body></html>"""


def application(u):
    # Store only the latest operation result. Never trust a status message from the URL.
    status = {}

    def handle(env, respond):
        path = env["PATH_INFO"]
        if env["REQUEST_METHOD"] == "POST" and path in ("/register", "/course", "/project"):
            try:
                size = int(env.get("CONTENT_LENGTH") or "0")
                if not 0 < size <= 8192:
                    raise ValueError("Проверьте размер формы.")
                data = parse_qs(env["wsgi.input"].read(size).decode("utf-8"))
                message, error = submit(u, path, data), False
            except (KeyError, UnicodeError):
                message, error = "Заполните все обязательные поля.", True
            except ValueError as exc:
                message, error = str(exc), True
            status.update(message=message, error=error)
            respond("303 See Other", [("Location", "/")])
            return [b""]
        if path != "/" or env["REQUEST_METHOD"] != "GET":
            respond("404 Not Found", [("Content-Type", "text/plain")])
            return [b"Not found"]
        page = dashboard(u, **status)
        status.clear()
        respond("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store")])
        return [page.encode("utf-8")]
    return handle


if __name__ == "__main__":
    with make_server("127.0.0.1", 8080, application(demo())) as server:
        print("Откройте http://127.0.0.1:8080/  •  Ctrl+C для остановки", flush=True)
        server.serve_forever()
