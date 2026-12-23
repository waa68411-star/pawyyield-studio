# PawYield Studio

A browser-only demo for [AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good). Create a free fundraising card, explore six fictional rescues, simulate a sponsor match and inspect the cost assumptions. The app makes no live listing requests, transfers, analytics calls or paid model calls.

[Live demo](https://waa68411-star.github.io/pawyyield-studio/) · [Executed notebook](notebooks/pawyyield_ml_pipeline.ipynb) · [Writeup](WRITEUP.md) · [Model results](reports/metrics.json) · [Demo script](DEMO_SCRIPT.md)

![Five-fold adoption results](figures/model_comparison_cv.png)

## Try it

Serve `web/` over HTTP. Open [the studio](http://127.0.0.1:8675/) in a modern browser. No training data or build step is needed for the demo.

```sh
python3 -m http.server 8675 --bind 127.0.0.1 --directory web
```

1. Choose a sample or drop a local photo. The bars measure the pixels on-device. The ring starts at the training average. Enter visible details to explore a separate annotation estimate.
2. Download a free 1200 × 1500 share card. Try a $5 simulated tip and follow the receipt to the rescue board.
3. Inspect a profile, rotate the spotlight or try an RM 45 sponsorship. The six profiles combine cohort statistics with invented names, notes, cities and balances. The portraits are generated examples.
4. Pass three PawWalk markers, then launch a test burst. Fixed rules send suspicious attempts to review. No learned fraud scores or real money are involved.
5. Change assumptions in Cost lab. The free-tier scenario excludes production verification and staffing. Refresh to clear state.

## What the data supports

The compact calibrated adoption model had 0.6989 ROC AUC and 0.0193 ECE across 14,993 out-of-fold scores. Boosting ranked better. Visibility errors vary markedly by age and photo coverage. The board supports rotation and manual checks. Never use scores to exclude a pet from care.

The 9,912 Pawpularity records contain twelve binary annotations. Ridge had RMSE 20.5931 versus 20.5910 for the fold mean. The flags offer no demonstrated RMSE improvement. The app shows the baseline explicitly. Local lighting, framing and detail checks are independent heuristics. Weight changes do not establish causal effects.

See the [calibration audit](figures/calibration_and_error_analysis.png), [state coverage](figures/state_coverage.png), [photo comparison](figures/pawpularity_cv.png) and [fold-level metrics](reports/metrics.json). No competition tables, listing text, photos or per-row predictions ship with this source.

## Reproduce

Attach both [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) and [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) to the standalone Kaggle notebook and run all offline. Include adoption train, breed, color and state labels and Pawpularity train. The loader looks under `/kaggle/input` or locally `/tmp/petfinder-real-data`. Set `PAWYIELD_INPUT` to override the directory. Nested CSVs and ZIP members are recognized by schema and row count. Mount one authorized version of each input. Incomplete inputs stop execution. The notebook installs nothing and outputs to `/kaggle/working` on Kaggle. It ignores image directories and unlabeled test tables.

Local reproduction used Python 3.14, Node 26 and Chrome on Apple silicon. Library versions can change split order, solver output and compression. Set `PAWYIELD_OUT` to redirect training artifacts.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m src.ml.pipeline
python scripts/build_notebook.py
python -m nbconvert --execute --to notebook --inplace --ExecutePreprocessor.timeout=900 notebooks/pawyyield_ml_pipeline.ipynb
PAWYIELD_EVIDENCE=1 python -m pytest -q
node --test tests/test_engine.mjs
```

Use `CHROME_BIN` to select an installed browser. The Python suite runs the CLI and standalone notebook, checks disjoint splits and exercises the app at 320–1366 px. The cross-runtime test uses the actual estimator outputs and numeric inputs in memory only. It checks every held-out fold and the separate full-data export in Node and Chrome at absolute tolerance below 1e−12. The [parity report](reports/parity.json) contains only counts and maximum differences. The [timing report](reports/browser.json) measures the 95th percentile of 100 batch means of 100 paired calls, excluding decoding, pixels and rendering.

## Release

The [Pages workflow](.github/workflows/pages.yml) runs the Node tests and deploys only `web/`. The release script targets the specified project on the authenticated owner's GitHub account. It checks the file list and uses the default network route. Public deployment requires GitHub CLI access to create the repository, push workflows and enable Pages.

```sh
bash scripts/publish.sh
```

To regenerate the separate media gallery, start the local server and run `python scripts/record_demo.py` with Playwright’s video tools and FFmpeg installed. The script replaces the five screenshots and captioned walkthrough in `media/`. Publication of the repository does not submit a Kaggle entry or upload the video.

Code uses [MIT](LICENSE). See [asset and documentation credits](LICENSE-DOCS.md). Original datasets and third-party marks remain subject to their respective terms.
