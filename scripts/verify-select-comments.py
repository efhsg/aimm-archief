"""Exit 0 als een pad sinds <commit> alleen lege regels of commentaarregels wijzigde.

Gebruik (door scripts/verify-select.sh): python3 -I scripts/verify-select-comments.py <commit> <pad>

Vergelijkt de versie in <commit> met de werkboom, beide zonder lege regels en zonder
regels die volledig commentaar zijn. Alleen shell, Python, Dockerfile en YAML; een nieuw,
verwijderd of onleesbaar bestand, een shebang of elke twijfel geeft exit 1 (selecteer
zoals voorheen). Een `#`-regel in een heredoc, een meerregelige string of een YAML-
bloktekst is data en telt dus mee.
"""

import io
import itertools
import re
import subprocess
import sys
import tokenize

DIRECTIVE = re.compile(r"#\s*[A-Za-z]+\s*=")
HEREDOC = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
BLOCK = re.compile(r"(:|^\s*-)\s*[|>][-+0-9]*\s*(#.*)?$")


def kind(path: str) -> str | None:
    if path.endswith((".sh", "Dockerfile")):
        return "sh"
    if path.endswith(".py"):
        return "py"
    if path.endswith((".yaml", ".yml")):
        return "yaml"
    return None


def directives(text: str) -> list[str]:
    """Parserdirectives bovenaan een Dockerfile (`# syntax=…`): geen commentaar."""
    lines = text.split("\n")
    return list(itertools.takewhile(DIRECTIVE.match, lines))


def comment(line: str) -> bool:
    s = line.strip()
    return s == "" or (s.startswith("#") and not s.startswith("#!"))


def code_py(text: str) -> list[str]:
    rows: set[int] = set()
    skip = {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
    }
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type not in skip:
            rows.update(range(tok.start[0], tok.end[0] + 1))
    lines = text.split("\n")
    return [
        line for n, line in enumerate(lines, 1) if n in rows or line.startswith("#!")
    ]


def code_sh(text: str) -> list[str]:
    keep: list[str] = []
    heredocs: list[tuple[str, str]] = []  # (dash, delimiter), in volgorde
    quote = ""  # open ' of " aan het begin van de regel
    for line in text.split("\n"):
        if heredocs:
            keep.append(line)
            dash, delim = heredocs[0]
            if (line.lstrip("\t") if dash else line) == delim:
                heredocs.pop(0)
            continue
        if not quote and comment(line):
            continue
        keep.append(line)
        quote = scan_quotes(line, quote)
        heredocs.extend((m.group(1), m.group(3)) for m in HEREDOC.finditer(line))
    return keep


def scan_quotes(line: str, quote: str) -> str:
    """Quote-status aan het einde van de regel; stopt bij commentaar buiten quotes."""
    i = 0
    while i < len(line):
        c = line[i]
        if quote == "'":
            if c == "'":
                quote = ""
        elif quote == '"':
            if c == "\\":
                i += 1
            elif c == '"':
                quote = ""
        elif c == "\\":
            i += 1
        elif c in "'\"":
            quote = c
        elif c == "#" and (i == 0 or line[i - 1] in " \t;|&("):
            break
        i += 1
    return quote


def code_yaml(text: str) -> list[str]:
    keep: list[str] = []
    block = -1  # inspringing van de sleutel van een open bloktekst
    for line in text.split("\n"):
        indent = len(line) - len(line.lstrip(" "))
        if block >= 0 and (line.strip() == "" or indent > block):
            keep.append(line)
            continue
        block = -1
        if comment(line):
            continue
        keep.append(line)
        if BLOCK.search(line):
            block = indent
    return keep


def main() -> int:
    commit, path = sys.argv[1], sys.argv[2]
    lang = kind(path)
    if lang is None:
        return 1
    try:
        old = subprocess.run(
            ["git", "show", f"{commit}:{path}"],
            check=False,
            capture_output=True,
            text=True,
        )
        if old.returncode != 0:
            return 1
        with open(path, encoding="utf-8") as handle:
            new = handle.read()
        if path.endswith("Dockerfile") and directives(old.stdout) != directives(new):
            return 1
        code = {"py": code_py, "sh": code_sh, "yaml": code_yaml}[lang]
        return 0 if code(old.stdout) == code(new) else 1
    except (OSError, UnicodeDecodeError, SyntaxError, tokenize.TokenError):
        return 1


if __name__ == "__main__":
    sys.exit(main())
