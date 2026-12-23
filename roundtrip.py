"""Round trip for the typed PlantUML subset used in this lab. No dependencies."""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "uml/classes.puml"
CODE = ROOT / "domain.py"
REVERSE = ROOT / "uml/reversed.puml"
HEADER = """from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
"""
LINK = re.compile(r'(\w+) ("[\d.*]+" (?:\*--|o--|-->) "[\d.*]+" \w+) : (\w+)')
CLASS = re.compile(r'(abstract )?class (\w+)(?: extends (\w+))? \{')


def forward(model, previous=""):
    """Generate fields and operations. Keep implemented method bodies by qualified name."""
    bodies = {}
    lines = previous.splitlines()
    for cls in ast.parse(previous).body:
        if isinstance(cls, ast.ClassDef):
            for op in cls.body:
                if isinstance(op, ast.FunctionDef):
                    bodies[cls.name, op.name] = lines[op.body[0].lineno - 1:op.end_lineno]
    links = {(owner, role): edge for owner, edge, role in LINK.findall(model)}
    out = [HEADER.rstrip()]
    for line in model.splitlines():
        if match := CLASS.fullmatch(line):
            abstract, name, parent = match.groups()
            base = "ABC" if abstract else parent
            out += ["", "", "@dataclass", "class " + name + (f"({base})" if base else "") + ":"]
        elif line.startswith("  +"):
            member = line[3:]
            if "(" not in member:
                role, kind = member.split(": ")
                edge = links.get((name, role))
                if edge and not re.search(r"\b" + edge.split()[-1] + r"\b", kind):
                    raise ValueError(f"{name}.{role} does not match {edge}")
                out.append("    " + member + ("  # UML " + edge if edge else ""))
                continue
            out.append("")
            if member.startswith("{abstract} "):
                out.append("    @abstractmethod")
                member = member.removeprefix("{abstract} ")
            method, args, result = re.fullmatch(r'(\w+)\((.*)\): (.+)', member).groups()
            params = "self" + (", " + args if args else "")
            out.append(f"    def {method}({params}) -> {result}:")
            out.extend(bodies.get((name, method), ["        raise NotImplementedError"]))
    return "\n".join(out) + "\n"


def reverse(code):
    """Recover signatures from Python AST and UML multiplicities from field metadata."""
    out = ["@startuml", "hide circle", "skinparam classAttributeIconSize 0"]
    links = []
    lines = code.splitlines()
    for cls in ast.parse(code).body:
        if not isinstance(cls, ast.ClassDef):
            continue
        base = ast.unparse(cls.bases[0]) if cls.bases else None
        label = "abstract " if base == "ABC" else ""
        parent = " extends " + base if base and base != "ABC" else ""
        out.append(f"{label}class {cls.name}{parent} {{")
        for item in cls.body:
            if isinstance(item, ast.AnnAssign):
                out.append("  +" + ast.unparse(item))
                if "  # UML " in lines[item.lineno - 1]:
                    edge = lines[item.lineno - 1].split("  # UML ")[1]
                    links.append(f"{cls.name} {edge} : {item.target.id}")
            elif isinstance(item, ast.FunctionDef):
                tag = "{abstract} " if any(ast.unparse(d) == "abstractmethod"
                                          for d in item.decorator_list) else ""
                args = ", ".join(ast.unparse(a) for a in item.args.args[1:])
                out.append(f"  +{tag}{item.name}({args}): {ast.unparse(item.returns)}")
        out.append("}")
    return "\n".join(out + links + ["@enduml", ""])


def main(action):
    model = MODEL.read_text(encoding="utf-8")
    code = CODE.read_text(encoding="utf-8") if CODE.exists() else ""
    if action == "generate":
        generated = forward(model, code)
        compile(generated, str(CODE), "exec")
        CODE.write_text(generated, encoding="utf-8")
    elif action == "reverse":
        REVERSE.write_text(reverse(code), encoding="utf-8")
    elif action == "check":
        if forward(model, code) != code or reverse(code) != model or (
                REVERSE.read_text(encoding="utf-8") != model):
            raise SystemExit("Model, generated code and reverse model differ")
        print("PlantUML -> Python -> PlantUML: OK")
    else:
        raise SystemExit("Use generate, reverse or check")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "check")
