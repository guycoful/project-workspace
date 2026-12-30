"""Scaffold a dedicated project workspace and move approved files into it.

Usage:
    python isolate_project.py <config.json>

See README.md for the config fields. All paths are relative to
`workspace_root` (default: the current directory) unless absolute.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys

DEFAULT_CLAUDE_SECTION = "## Sub-projects with dedicated workspaces"
DEFAULT_MEMORY_SECTION = "## Project workspaces"
EXCLUDE_DIRS = {".git", ".claude", ".agents", ".codex", ".gemini", "node_modules",
                "tmp", "scratch", "projects", "memory", "__pycache__", ".venv", "venv"}
TEXT_EXTS = (".md", ".txt", ".json", ".js", ".ts", ".py", ".html", ".csv", ".yaml", ".yml")
MAX_SCAN_BYTES = 2 * 1024 * 1024

TEMPLATES = {
    "CLAUDE.template.md": "CLAUDE.md",
    "SESSION_BRIEF.template.md": "SESSION_BRIEF.md",
    "TASK.template.md": "TASK.md",
    "AGENTS.template.md": "AGENTS.md",
    "access.template.md": "access.md",
    "sessions-index.template.md": "sessions-index.md",
}

# Windows consoles may not be UTF-8; keep Hebrew output from crashing the run.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_text(path, content):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def scan_files(root_dir, keywords):
    """Return files whose name or (small text) content contains a keyword."""
    keywords = [k for k in keywords if k]
    lowered = [k.lower() for k in keywords]
    matches = []
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for name in files:
            path = os.path.join(root, name)
            rel = os.path.relpath(path, root_dir)
            hit = next((k for k, lk in zip(keywords, lowered) if lk in name.lower()), None)
            if hit:
                matches.append({"path": rel, "reason": f"file name contains '{hit}'", "confidence": "high"})
                continue
            if not name.lower().endswith(TEXT_EXTS):
                continue
            try:
                if os.path.getsize(path) > MAX_SCAN_BYTES:
                    continue
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().lower()
            except OSError:
                continue
            hit = next((k for k, lk in zip(keywords, lowered) if lk in content), None)
            if hit:
                matches.append({"path": rel, "reason": f"content contains '{hit}'", "confidence": "medium"})
    return matches


def insert_under_section(content, header, block):
    """Insert block right after the header line; append header + block if missing."""
    if header in content:
        return content.replace(header, f"{header}\n{block}", 1)
    sep = "" if content.endswith("\n") or not content else "\n"
    return f"{content}{sep}\n{header}\n{block}"


def is_git_repo(path):
    try:
        res = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=path,
                             capture_output=True, text=True)
        return res.returncode == 0 and res.stdout.strip() == "true"
    except OSError:
        return False


def main():
    if len(sys.argv) < 2:
        print("Usage: python isolate_project.py <config.json>")
        sys.exit(1)

    config_path = sys.argv[1]
    if not os.path.exists(config_path):
        print(f"Error: config file {config_path} not found")
        sys.exit(1)

    config = json.loads(read_text(config_path))
    slug = (config.get("slug") or "").strip()
    name = (config.get("name") or slug).strip()
    if not slug or any(c in slug for c in "/\\:*?\"<>|") or slug in (".", ".."):
        print("Error: 'slug' is required and must be a plain folder name")
        sys.exit(1)

    project_type = config.get("type") or "[לברר]"
    description = config.get("description") or "[לברר]"
    stakeholders = config.get("stakeholders") or []
    keywords = config.get("keywords") or [slug, name]
    workspace_root = os.path.abspath(config.get("workspace_root") or ".")
    project_dir = os.path.join(workspace_root, "projects", slug)
    today = datetime.date.today().isoformat()

    if not os.path.isdir(workspace_root):
        print(f"Error: workspace_root {workspace_root} does not exist")
        sys.exit(1)

    # 0. Scan-only mode: report candidates and change nothing.
    if config.get("scan_only", False):
        print(json.dumps(scan_files(workspace_root, keywords), ensure_ascii=False, indent=2))
        return

    # 1. Directories
    os.makedirs(os.path.join(project_dir, "sessions"), exist_ok=True)
    print(f"Project directory: {project_dir}")

    # 2. Templates
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    stakeholders_str = "\n".join(
        f"- **{s.get('name', '[לברר]')}**: {s.get('role', '[לברר]')} ({s.get('channel', '[לברר]')})"
        for s in stakeholders
    ) or "- [לברר]"
    replacements = {
        "{{SLUG}}": slug,
        "{{NAME}}": name,
        "{{TYPE}}": project_type,
        "{{DESCRIPTION}}": description,
        "{{STAKEHOLDERS}}": stakeholders_str,
        "{{DATE}}": today,
    }
    for t_name, dest_name in TEMPLATES.items():
        src = os.path.join(assets_dir, t_name)
        dest = os.path.join(project_dir, dest_name)
        if os.path.exists(dest):
            print(f"Skipped (already exists): {dest_name}")
            continue
        if not os.path.exists(src):
            print(f"Warning: template {t_name} not found")
            continue
        content = read_text(src)
        for k, v in replacements.items():
            content = content.replace(k, v)
        write_text(dest, content)
        print(f"Generated: {dest_name}")

    # 3. Move approved files
    if config.get("execute_move", False):
        use_git = is_git_repo(workspace_root)
        for file_rel in config.get("files_to_move") or []:
            src = os.path.join(workspace_root, file_rel)
            dest = os.path.join(project_dir, os.path.basename(file_rel.rstrip("/\\")))
            shown = f"projects/{slug}/{os.path.basename(dest)}"
            if not os.path.exists(src):
                print(f"Warning: source not found, skipped: {file_rel}")
                continue
            if os.path.exists(dest):
                print(f"Warning: destination exists, skipped: {shown}")
                continue
            if use_git:
                res = subprocess.run(["git", "mv", src, dest], cwd=workspace_root,
                                     capture_output=True, text=True)
                if res.returncode == 0:
                    print(f"Moved (git mv): {file_rel} -> {shown}")
                    continue
            shutil.move(src, dest)
            print(f"Moved: {file_rel} -> {shown}")

    # 4. Register in the main CLAUDE.md
    trigger_words = [name, slug] + [k for k in keywords if k not in (name, slug)] \
        + [s.get("name") for s in stakeholders if s.get("name")]
    triggers_str = ", ".join(dict.fromkeys(w for w in trigger_words if w))
    claude_path = os.path.join(workspace_root, "CLAUDE.md")
    if os.path.exists(claude_path):
        claude_content = read_text(claude_path)
        if f"projects/{slug}/" in claude_content:
            print("CLAUDE.md already references this project, not changed")
        else:
            block = (
                f"\n**{name} ({project_type}):** `projects/{slug}/`\n"
                f"- כל עבודה שקשורה ל-{name}: בתיקייה הייעודית, שיש לה CLAUDE.md משלה\n"
                f"- קבצי ליבה: `SESSION_BRIEF.md`, `TASK.md`, `AGENTS.md`, `access.md`, `sessions-index.md`\n"
                f"- אם המשימה מתייחסת ל-{name}, קרא קודם את `projects/{slug}/CLAUDE.md`\n"
                f"- **טריגרים:** {triggers_str}\n"
            )
            header = config.get("claude_section") or DEFAULT_CLAUDE_SECTION
            write_text(claude_path, insert_under_section(claude_content, header, block))
            print("Registered project in CLAUDE.md")
    else:
        print("No CLAUDE.md in workspace_root, registration skipped")

    # 5. MEMORY.md pointer + memory file
    memory_path = os.path.join(workspace_root, "MEMORY.md")
    if os.path.exists(memory_path):
        mem_file = f"project_{slug}_workspace.md"
        memory_content = read_text(memory_path)
        if mem_file in memory_content:
            print("MEMORY.md already has a pointer, not changed")
        else:
            line = f"\n- [{name} workspace](memory/{mem_file}): תיקיית עבודה ייעודית ל-{name}\n"
            header = config.get("memory_section") or DEFAULT_MEMORY_SECTION
            write_text(memory_path, insert_under_section(memory_content, header, line))
            print("Added pointer in MEMORY.md")

        mem_dir = os.path.join(workspace_root, "memory")
        os.makedirs(mem_dir, exist_ok=True)
        mem_proj_path = os.path.join(mem_dir, mem_file)
        if os.path.exists(mem_proj_path):
            print(f"Memory file already exists, skipped: memory/{mem_file}")
        else:
            people = ", ".join(f"{s.get('name')} ({s.get('role')})" for s in stakeholders) or "[לברר]"
            write_text(mem_proj_path, (
                "---\n"
                f"name: project-{slug}-workspace\n"
                f"description: תיקיית workspace ייעודית ל-{name}\n"
                "metadata:\n"
                "  type: project\n"
                "---\n\n"
                f"**תיקייה:** `projects/{slug}/`\n"
                f"**סוג הקשר:** {project_type}\n"
                f"**אנשי קשר:** {people}\n"
                "**Why:** ריכוז קבצי הפרויקט במקום אחד כדי להפחית עומס בהקשר הראשי.\n"
                f"**How to apply:** קרא את `projects/{slug}/SESSION_BRIEF.md` בכל סשן שנוגע לפרויקט.\n"
            ))
            print(f"Created memory file: memory/{mem_file}")
    else:
        print("No MEMORY.md in workspace_root, memory step skipped")


if __name__ == "__main__":
    main()
