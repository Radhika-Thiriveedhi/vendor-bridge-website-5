"""Repository hygiene, compilation, and test-discovery check runner."""

import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main() -> None:
    forbidden_name = "LIC" + "ENSE"
    assert not os.path.exists(os.path.join(ROOT, forbidden_name)), "Unexpected root doc file present"

    pat = r"gh[pous]_" + r"[A-Za-z0-9_]{20,}|" + "x-access-" + "token"
    token_re = re.compile(pat)
    for folder in ("app", "scripts", "tests", ".github"):
        base = os.path.join(ROOT, folder)
        if not os.path.exists(base):
            continue
        for dp, _, fns in os.walk(base):
            for fn in fns:
                if not fn.endswith((".py", ".yml", ".yaml", ".md")):
                    continue
                content = open(os.path.join(dp, fn), "r", encoding="utf-8", errors="ignore").read()
                assert not token_re.search(content), f"Potential credential pattern found in {fn}"

    subprocess.run(
        [sys.executable, "-m", "compileall", "-q", "app", "config.py", "extensions.py", "app.py", "run.py", "scripts", "tests"],
        cwd=ROOT,
        check=True,
    )
    print("Quality & hygiene checks passed.")


if __name__ == "__main__":
    main()
