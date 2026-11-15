# project-workspace 📁

**סקיל ל-Claude Code ו-Codex שמחלץ פרויקטים מפוזרים לתיקיות עבודה (workspaces) ייעודיות, מייצר שלד ניהול מלא (CLAUDE.md, SESSION_BRIEF.md ועוד), מנייד את הקבצים בבטחה ורושם טריגרים לטעינה אוטומטית.**

כשעובדים על כמה פרויקטים בתיקייה אחת, ההקשר (Context Window) של הסוכן מתמלא ברעש ובהיסטוריה לא רלוונטית. הסקיל נותן לכל פרויקט תיקייה משלו, כך שהסוכן עובד ממוקד על פרויקט אחד בכל פעם.

---

## התקנה

**Claude Code:**
```bash
git clone https://github.com/guycoful/project-workspace ~/.claude/skills/project-workspace
```

**Codex:** שכפל את הריפו לתיקיית הסקילים של Codex, או הפנה את הסוכן לקובץ `AGENTS.md` שבריפו.

נדרש Python 3.8 ומעלה כדי להריץ את סקריפט האוטומציה.

---

## תהליך החילוץ 🚀

הסקיל מאתר את הקבצים ששייכים לפרויקט, מציג אותם לאישור, ורק אחרי האישור מריץ סקריפט שבונה את ה-workspace.

```mermaid
flowchart TD
    A["🔍 שלב 1: אפיון<br/>slug, שם, אנשי קשר, סוג קשר"] --> B
    B["📂 שלב 2: סריקה ומיפוי<br/>איתור קבצי הפרויקט המפוזרים"] --> C
    C{"🛑 שלב 3: הצגה ואישור<br/>ממתינים לאישור מפורש מהמשתמש"}
    C -- אישור --> D
    C -- ביטול --> End["עצירה"]
    D["⚙️ שלב 4: הרצת isolate_project.py"] --> E
    E["📄 שלב 5: יצירת השלד<br/>5 קבצי ניהול מתבניות"] --> F
    F["📦 שלב 6: ניוד קבצים<br/>git mv לשמירה על ההיסטוריה"] --> G
    G["🧠 שלב 7: עדכון זיכרון<br/>טריגרים ב-CLAUDE.md וב-MEMORY.md"]
```

---

## עקרונות 🔑

| עיקרון | מה זה אומר בפועל |
|---|---|
| 🛑 **אישור חוסם** | שום קובץ לא זז ושום קובץ מפתח לא משתנה לפני הצגת הטבלה ואישור מפורש. |
| 📦 **היסטוריית Git** | אם התיקייה מנוהלת ב-Git, הניוד נעשה עם `git mv`. |
| 🚫 **בלי דריסה** | קובץ יעד שכבר קיים לא נדרס. הסקריפט מדלג עליו ומדווח. |
| 📝 **בלי המצאות** | פרטים לא ידועים נכתבים כ-`[לברר]`. |
| 🔒 **בלי סודות** | `access.md` מכיל מצביעים למיקום הסודות, לא את הסודות עצמם. |

---

## מבנה ה-workspace שנוצר 📂

```
projects/<slug>/
├── CLAUDE.md          # הנחיות עבודה מקומיות לפרויקט
├── SESSION_BRIEF.md   # מצב נוכחי וצעד הבא
├── AGENTS.md          # אנשי קשר ותפקידים
├── access.md          # מערכות ומצביעים לגישות
├── sessions-index.md  # אינדקס פגישות
└── sessions/          # סיכומי פגישות
```

---

## סוגי התקשרות

כל קובץ ניהול מותאם לסוג ההתקשרות שנקבע בשלב האפיון:
* **שותפות:** עבודה משותפת וחלוקת רווחים.
* **שכיר:** שעות עבודה מוגדרות והפרדת IP מלאה.
* **לקוח:** פרויקט הטמעה מוגדר.
* **פרויקט אישי:** פיתוח פנימי.

הטריגרים שנרשמים ב-`CLAUDE.md` הראשי מאפשרים לסוכן בסשנים הבאים לזהות מתי מדברים על הפרויקט ולטעון את ה-conventions שלו.

---

## מבנה הריפו 🛠️

```
project-workspace/
├── SKILL.md                      # הסקיל ל-Claude Code
├── AGENTS.md                     # הסקיל ל-Codex
├── README.md                     # הקובץ הזה
├── scripts/
│   └── isolate_project.py        # סקריפט האוטומציה
└── assets/                       # תבניות השלד
    ├── CLAUDE.template.md
    ├── SESSION_BRIEF.template.md
    ├── AGENTS.template.md
    ├── access.template.md
    └── sessions-index.template.md
```

---

## הרצה ידנית 💻

1. צור קובץ קונפיגורציה, למשל `scratch/workspace_config.json` בתוך תיקיית העבודה הראשית:
```json
{
  "slug": "acme-crm",
  "name": "Acme CRM",
  "description": "מערכת CRM ללקוח Acme",
  "type": "לקוח",
  "stakeholders": [
    { "name": "דנה", "role": "מנהלת פרויקט בלקוח", "channel": "Email" }
  ],
  "keywords": ["acme", "דנה"],
  "workspace_root": ".",
  "scan_only": false,
  "execute_move": true,
  "files_to_move": [
    "outputs/acme_brief.md",
    "notes/call_dana.md"
  ]
}
```

2. הרץ מתוך תיקיית העבודה הראשית:
```bash
python ~/.claude/skills/project-workspace/scripts/isolate_project.py scratch/workspace_config.json
```

| שדה | חובה | תיאור |
|---|---|---|
| `slug` | כן | שם התיקייה באנגלית |
| `name` | כן | שם התצוגה |
| `description` | לא | משפט על הפרויקט |
| `type` | לא | סוג ההתקשרות |
| `stakeholders` | לא | רשימת `{name, role, channel}` |
| `keywords` | לא | מילות מפתח לסריקה ולטריגרים |
| `workspace_root` | לא | ברירת מחדל: התיקייה הנוכחית |
| `scan_only` | לא | `true` מדפיס התאמות ב-JSON ולא משנה כלום |
| `execute_move` | לא | `true` מנייד את `files_to_move` |
| `files_to_move` | לא | נתיבים יחסיים ל-`workspace_root` |
| `claude_section` | לא | כותרת הסעיף ב-CLAUDE.md הראשי |
| `memory_section` | לא | כותרת הסעיף ב-MEMORY.md |

---

## רישיון

MIT
