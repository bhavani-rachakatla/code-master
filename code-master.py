import anthropic
import ast
import os
from pathlib import Path

client = anthropic.Anthropic()

# ─── 1. FILE READER ──────────────────────────────────────────
# Crawls a folder and reads all .py files

def read_python_files(folder: str) -> dict[str, str]:
    files = {}
    for path in Path(folder).rglob("*.py"):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            files[str(path)] = f.read()
    return files

# ─── 2. FUNCTION EXTRACTOR ───────────────────────────────────
# Uses Python's built-in AST to pull out individual functions

def extract_functions(code: str) -> list[dict]:
    functions = []
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Get just the lines for this function
                start = node.lineno - 1
                end = node.end_lineno
                lines = code.split("\n")[start:end]
                functions.append({
                    "name": node.name,
                    "code": "\n".join(lines)
                })
    except SyntaxError:
        pass
    return functions

# ─── 3. CLAUDE ANALYZER ──────────────────────────────────────
# Sends each function to Claude and gets structured feedback

def analyze_function(func_name: str, func_code: str) -> dict:
    prompt = f"""Analyze this Python function and respond with ONLY a JSON object, no other text:

Function name: {func_name}
Code:
{func_code}

Respond with exactly this JSON structure:
{{
  "issues": ["list any bugs, security problems, or bad practices"],
  "suggestions": ["list specific improvements"],
  "severity": "low/medium/high",
  "upgraded_code": "rewrite the function with improvements applied"
}}"""

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()

    # Clean up markdown code blocks if Claude adds them
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    import json
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "issues": ["Could not parse response"],
            "suggestions": [],
            "severity": "low",
            "upgraded_code": func_code
        }

# ─── 4. REPORT GENERATOR ─────────────────────────────────────
# Builds a readable markdown report from all results

def generate_report(results: list[dict]) -> str:
    high   = [r for r in results if r["severity"] == "high"]
    medium = [r for r in results if r["severity"] == "medium"]
    low    = [r for r in results if r["severity"] == "low"]

    report = []
    report.append("# Code Master Report\n")
    report.append(f"**Functions analyzed:** {len(results)}")
    report.append(f"**High severity:** {len(high)}")
    report.append(f"**Medium severity:** {len(medium)}")
    report.append(f"**Low severity:** {len(low)}\n")
    report.append("---\n")

    for r in results:
        report.append(f"## {r['file']} → `{r['function']}`")
        report.append(f"**Severity:** {r['severity'].upper()}\n")

        if r["issues"]:
            report.append("**Issues found:**")
            for issue in r["issues"]:
                report.append(f"- {issue}")

        if r["suggestions"]:
            report.append("\n**Suggestions:**")
            for s in r["suggestions"]:
                report.append(f"- {s}")

        report.append("\n**Upgraded code:**")
        report.append(f"```python\n{r['upgraded_code']}\n```")
        report.append("\n---\n")

    return "\n".join(report)

# ─── 5. SAMPLE REPO ──────────────────────────────────────────
# Creates a small test repo so we can demo immediately

def create_sample_repo():
    os.makedirs("sample_repo", exist_ok=True)
    with open("sample_repo/auth.py", "w") as f:
        f.write('''import hashlib

def login(username, password):
    # BAD: no input validation, plain string comparison
    if username == "admin" and password == "password123":
        return True
    return False

def hash_password(password):
    # BAD: MD5 is insecure
    return hashlib.md5(password.encode()).hexdigest()
''')
    with open("sample_repo/utils.py", "w") as f:
        f.write('''def divide(a, b):
    # BAD: no zero division check
    return a / b

def get_user(users, id):
    # BAD: no check if id exists
    return users[id]
''')
    print("Sample repo created at ./sample_repo\n")

# ─── 6. MAIN RUN ─────────────────────────────────────────────

def run(folder: str):
    print(f"Scanning {folder}...\n")
    files = read_python_files(folder)
    print(f"Found {len(files)} file(s)\n")

    all_results = []

    for filepath, code in files.items():
        functions = extract_functions(code)
        print(f"Analyzing {filepath} — {len(functions)} function(s)")

        for func in functions:
            print(f"  Checking {func['name']}...")
            analysis = analyze_function(func["name"], func["code"])
            all_results.append({
                "file": filepath,
                "function": func["name"],
                **analysis
            })

    report = generate_report(all_results)

    with open("report.md", "w") as f:
        f.write(report)

    print("\nDone! Report saved to report.md\n")
    print(report)

if __name__ == "__main__":
    run("python-basics-exercises")
