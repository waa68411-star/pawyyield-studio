"""Check the git index without printing potential sensitive data."""
import base64
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
allowed = re.compile(
    r"(?:\.github/workflows/pages\.yml|\.gitignore|LICENSE|LICENSE-DOCS\.md|README\.md|"
    r"DEMO_SCRIPT\.md|WRITEUP\.md|requirements\.txt|src/(?:ml/)?\w+\.py|"
    r"scripts/[\w-]+\.(?:py|sh)|tests/[\w-]+\.(?:py|mjs|js)|"
    r"figures/(?:model_comparison_cv|calibration_and_error_analysis|pawpularity_cv|state_coverage)\.png|"
    r"notebooks/pawyyield_ml_pipeline\.ipynb|reports/(?:metrics|browser|parity)\.json|"
    r"web/(?:index\.html|style\.css|(?:app|engine|icons)\.mjs|widget\.js|assets/(?:[0-5]\.jpg|paw\.svg)|"
    r"model/pawyyield_models\.json))"
)
forbidden = re.compile(
    rb"[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:https?:)?//(?:[a-z0-9-]+\.)*petfinder\.my\b|"
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-|KGAT_)[\w-]{20,}|"
    rb"(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['\x22][^\s]{8,}|"
    rb"(?:/Users/|/home/)[\w.-]+/|\bGPS(?:Latitude|Longitude|Position)\b|"
    rb"(?<![.\w])(?:\+?60[ -]?)?01[0-9][ -][0-9]{7,8}\b|"
    rb"(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])",re.I
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def check(name, data):
    if forbidden.search(data):
        raise SystemExit("Review possible sensitive content in " + name)


def main():
    files = git("ls-files","-z").decode().strip("\0").split("\0")
    if "LICENSE" not in files or "web/model/pawyyield_models.json" not in files:
        raise SystemExit("Expected the staged public project")
    for name in files:
        if not allowed.fullmatch(name) or (ROOT/name).is_symlink():
            raise SystemExit("Unexpected file in release index")
        data = git("show",":"+name)
        if name.endswith(".ipynb"):
            doc = json.loads(data)
            for cell in doc["cells"]:
                for output in cell.get("outputs",[]):
                    if output["output_type"]=="error" or output.get("name")=="stderr":
                        raise SystemExit("Notebook contains errors or warnings")
                    media = output.get("data",{}).pop("image/png",None)
                    if media:
                        check(name,base64.b64decode("".join(media)))
            data = json.dumps(doc,ensure_ascii=False).encode()
        check(name,data)
    print("Release index checked,",len(files),"allowed files. No credential, contact or ID pattern hits.")


if __name__=="__main__":
    main()
