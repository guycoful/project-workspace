"""Check the 7 stages of a task workspace and print one line per stage.

Usage:
    python check_stages.py <project_dir> [--before-work]

--before-work: run it before producing anything. Stages 1-5 must be complete and
               the checks of stage 6 must be written; they may still be unmet.
Without it:    all 7 stages must be complete.

Exit code 0 when everything required is complete, 1 otherwise. The script reads
TASK.md only: it cannot tell whether an approval written there was really given.
"""
import os
import re
import sys

SKELETON = {"CLAUDE.md", "SESSION_BRIEF.md", "AGENTS.md", "access.md", "sessions-index.md", "TASK.md"}
SKIP_DIRS = {"sessions", "tasks", ".git", "node_modules", "__pycache__"}
PLACEHOLDER = re.compile(r"<[^<>\n]{2,}>")

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def filled(value):
    value = value.strip().strip("*").strip()
    return bool(value) and not PLACEHOLDER.search(value)


def section(text, number):
    m = re.search(rf"^##\s*{number}\..*?$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def rows(body):
    """Data rows of the first table in a section, without header and divider."""
    lines = [ln.strip() for ln in body.splitlines() if ln.strip().startswith("|")]
    cells = [[c.strip() for c in re.split(r"(?<!\\)\|", ln.strip("|"))] for ln in lines[2:]]
    return [r for r in cells if any(r)]


def field(body, label):
    m = re.search(rf"^\s*-\s*\*\*{re.escape(label)}:?\*\*:?[ \t]*(.*)$", body, re.M)
    return m.group(1) if m else ""


def is_yes(value):
    return filled(value) and value.strip().strip("*✅ ").startswith("כן")


def uncovered_files(text, project_dir):
    """Project files that TASK.md names neither directly nor through a parent folder ("src/")."""
    missing = []
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in files:
            if name.startswith(".") or (root == project_dir and name in SKELETON):
                continue
            rel = os.path.relpath(os.path.join(root, name), project_dir).replace(os.sep, "/")
            parents = ["/".join(rel.split("/")[:i]) + "/" for i in range(1, rel.count("/") + 1)]
            if name not in text and not any(p in text for p in parents):
                missing.append(rel)
    return sorted(missing)


def check_material(body, context):
    text, project_dir = context
    table = [r for r in rows(body) if filled(r[0])]
    if any(len(r) < 3 or not all(filled(c) for c in r[:3]) for r in table):
        return "יש שורות לא מלאות בטבלת החומר"
    missing = uncovered_files(text, project_dir)
    if missing:
        more = f" ועוד {len(missing) - 8}" if len(missing) > 8 else ""
        return "קבצים שלא מוזכרים ב-TASK.md: " + ", ".join(missing[:8]) + more
    if not table and "אין חומר" not in body:
        return "הטבלה ריקה. בפרויקט בלי קבצים כתוב: אין חומר"
    return ""


def check_goal(body, _):
    for label in ("מה המשתמש רוצה להשיג", "בשביל מי", "מה לא בהיקף"):
        if not filled(field(body, label)):
            return f"חסר: {label}"
    return "" if is_yes(field(body, "אישור המשתמש")) else "המשתמש עוד לא אישר את המטרה"


def check_interview(body, _):
    table = rows(body)
    if not [r for r in table if filled(r[0])]:
        return "" if "אין שאלות פתוחות" in body else "אין שאלות. אם החומר ענה על הכול כתוב: אין שאלות פתוחות"
    if any(len(r) < 2 or not filled(r[1]) for r in table):
        return "יש שאלה בלי תשובה"
    return ""


def check_directions(body, _):
    table = [r for r in rows(body) if filled(r[0])]
    if len(table) < 2:
        return "צריך לפחות 2 כיוונים"
    if any(len(r) < 4 or not all(filled(c) for c in r[:3]) for r in table):
        return "יש כיוון בלי יתרון או בלי מחיר"
    if not any(is_yes(r[3]) for r in table):
        return "לא סומן איזה כיוון נבחר"
    return "" if filled(field(body, "למה נבחר")) else "חסרה הסיבה לבחירה"


def check_checks(body, before_work):
    table = [r for r in rows(body) if filled(r[0])]
    if len(table) < 2:
        return "צריך לפחות 2 בדיקות כתובות"
    if any(len(r) < 4 or not filled(r[1]) for r in table):
        return "יש בדיקה בלי הסבר איך בודקים"
    if before_work:
        return ""
    open_ones = [r[0] for r in table if "✅" not in r[2]]
    if open_ones:
        return "בדיקות פתוחות: " + "; ".join(open_ones)
    if any(not filled(r[3]) for r in table):
        return "יש בדיקה מסומנת ✅ בלי ראיה"
    return ""


def check_environment(body, _):
    table = [r for r in rows(body) if filled(r[0])]
    if not table:
        return "" if "לא היה חסר" in body else "ריק. אם לא היה פער כתוב: לא היה חסר כלום"
    if any(len(r) < 3 or not filled(r[1]) or not filled(r[2]) for r in table):
        return "יש פער בלי יעד או בלי מצב אישור"
    return ""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    before_work = "--before-work" in sys.argv[1:]
    if len(args) != 1 or not os.path.isdir(args[0]):
        print("Usage: python check_stages.py <project_dir> [--before-work]")
        sys.exit(2)
    project_dir = os.path.abspath(args[0])
    task_path = os.path.join(project_dir, "TASK.md")
    if not os.path.exists(task_path):
        print("❌ 1. תיקייה: אין TASK.md")
        sys.exit(1)
    with open(task_path, "r", encoding="utf-8") as f:
        text = f.read()

    print("✅ 1. תיקייה")
    stages = [
        (2, "חומר", check_material, (text, project_dir)),
        (3, "מטרה", check_goal, None),
        (4, "ראיון", check_interview, None),
        (5, "כיוונים", check_directions, None),
        (6, "בדיקות", check_checks, before_work),
        (7, "סביבה", check_environment, None),
    ]
    failed = 0
    for number, title, check, arg in stages:
        if before_work and number == 7:
            print("➖ 7. סביבה: בסוף המשימה")
            continue
        body = section(text, number)
        problem = f"חסרה הכותרת '## {number}. {title}'" if body is None else check(body, arg)
        print(f"{'❌' if problem else '✅'} {number}. {title}" + (f": {problem}" if problem else ""))
        failed += bool(problem)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
