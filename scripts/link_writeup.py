"""Build a public-link copy only after all destinations are supplied."""
import argparse
from pathlib import Path
import re
from urllib.parse import urlparse

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
for key in ("demo","repo","notebook","video"):
    parser.add_argument("--"+key,required=True)
parser.add_argument("--branch",default="main")
args=parser.parse_args()
for url,hosts in [(args.demo,(".github.io",)),(args.repo,("github.com",)),
                  (args.notebook,("www.kaggle.com","kaggle.com")),(args.video,("youtu.be","www.youtube.com","youtube.com"))]:
    parsed=urlparse(url)
    if (parsed.scheme!="https" or parsed.username or parsed.password or
        not any(parsed.hostname==s or (s.startswith(".") and (parsed.hostname or "").endswith(s)) for s in hosts)):
        parser.error("Expected public HTTPS destinations on GitHub Pages, GitHub, Kaggle and YouTube.")
repo=args.repo.rstrip("/")
src=(root/"WRITEUP.md").read_text()
src=src.replace("[Local demo](http://127.0.0.1:8675/)",f"[Live demo]({args.demo})")
src=src.replace("[Project source](./README.md)",f"[Public GitHub repository]({repo})")
src=src.replace("notebooks/pawyyield_ml_pipeline.ipynb",args.notebook)
src=src.replace("media/PawYield-walkthrough.mp4",args.video)
src=src.replace("**Preview build.** The local links above await public deployment. ","")
def resolve(match):
    path=match.group(1)
    kind="tree" if path.endswith("/") else "blob"
    return f"]({repo}/{kind}/{args.branch}/{path})"

src=re.sub(r"\]\((?!https://)([^)]+)\)",resolve,src)
assert len(src.split())<1500
(root/"build").mkdir(exist_ok=True)
(root/"build/WRITEUP.md").write_text(src)
print("Public copy in build/WRITEUP.md,",len(src.split()),"words. Verify the links in a signed-out browser.")
