"""Assemble a single Kaggle-ready notebook from the tested package."""
from pathlib import Path
import nbformat as nb

root = Path(__file__).resolve().parents[1]
book = nb.v4.new_notebook(metadata={"kernelspec":{"name":"python3","language":"python","display_name":"Python 3"}})


def cell(body,code=False):
    item = (nb.v4.new_code_cell if code else nb.v4.new_markdown_cell)(body.strip())
    item.id = f"pawyield-{len(book.cells):02d}"
    book.cells.append(item)


def embed(name):
    src = (root/"src/ml"/(name+".py")).read_text().split('if __name__ == "__main__"')[0]
    cell("\n".join(x for x in src.splitlines() if not x.startswith("from .")),True)


cell("""# PawYield Studio | Can a portrait help another pet?
The rescue board uses estimated long stays to suggest outreach. The photo tool tests whether composition flags can predict historical popularity. Sponsorships, fund balances and fees are scenarios. There is no trained traffic model.

**Run all offline.** Attach [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) with breed, color and state labels and [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data). The notebook contains its own source and accepts nested Kaggle inputs and ZIP members. It stops if any full table is missing. Local execution uses `/tmp/petfinder-real-data` when `/kaggle/input` is absent. Override with `PAWYIELD_INPUT`.

## 1 · Data and privacy
Verify row counts, unique IDs, target ranges, codes and lookup coverage. The adoption transform uses description length and missingness. No names, ID features, raw text, row-level predictions, training photos or online requests are needed for the app. The six profiles combine medians and modes of cohorts of at least 100 pets with fictional details. Pixel checks are separate from the photo model, even if an attachment includes images.""")
embed("features")
cell("""## 2 · Evaluation plan
**Adoption.** Class 4 denotes a listing still waiting after 90 days. Assign each rescuer to one of five stratified group folds. Link rescuers who share nonempty descriptions after case and whitespace normalization. Check disjoint IDs, rescuers, descriptions and one test assignment per record. Use three more grouped splits inside each training partition to calibrate logistic scores with a sigmoid. Compare a rule, raw logistic, calibrated logistic, forest and histogram boosting. The small calibrated equation is the browser choice. Report pooled out-of-fold predictions. ECE weights absolute calibration gaps in ten equal-width bins by count.

**Pawpularity.** Stratify five folds by ten-point target bands. Predict from 12 binary flags only. Compare ridge, forest and histogram boosting to the training-fold mean, which also represents ridge with all flags unknown. Repeated flag combinations are common and are not identifiers. Without owner IDs or pixels we cannot rule out related images or duplicate pets under different IDs. The tables do not establish when every field was last edited, so prospective leakage and temporal drift still require investigation.

Refit both browser models on all their rows only after generating each task’s validation predictions. Keep all budgets and review rules outside training.""")
embed("models")
cell("""## 3 · Run and export
Kaggle outputs go to `/kaggle/working`. Local output defaults to the project root when running from `notebooks/`. Override with `PAWYIELD_OUT`. The gzip measurement covers the complete compact JSON including data summaries and example profiles.""")
embed("pipeline")
cell("""from IPython.display import display, Image as ShowImage
import sklearn
print('scikit-learn', sklearn.__version__, 'pandas', pd.__version__, 'numpy', np.__version__)
default = Path('/kaggle/working') if Path('/kaggle/working').is_dir() else Path.cwd()
if default.name == 'notebooks':
    default = default.parent
output = Path(os.getenv('PAWYIELD_OUT', default))
report = run(output)
print('Browser JSON bytes', report['raw_bytes'], 'gzip bytes', report['gzip_bytes'])
def show(name):
    display(ShowImage(filename=str(output/'figures'/(name+'.png')),width=950))
def compare(task, key):
    scores = pd.DataFrame(task['comparison']).T.drop(columns='reliability',errors='ignore')
    display(scores.astype(float).round(5))
    print('Per-fold',key)
    display(pd.DataFrame({k:[fold[i][key] for fold in task['folds']]
                          for i,k in enumerate(task['comparison'])},index=range(1,6)).round(5))
    display(pd.DataFrame(task['split_audit']))
""",True)
cell("""## 4 · Visibility and calibration
Compare AUC, average precision, Brier and expected calibration error. Dashes indicate chance. Permutation drops average three held-out shuffles per feature per fold. Correlated features and interactions complicate attribution.""")
cell("""a = report['A']
print(a['positives'],'long stays, prevalence',round(a['prevalence'],4),'in',a['groups'],'connected groups')
compare(a,'roc_auc')
show('model_comparison_cv')
display(pd.Series(a['permutation_auc_drop']).sort_values(ascending=False).round(4))
display(pd.DataFrame(a['comparison']['Logistic + Platt']['reliability'],
                     columns=['count','mean risk','observed rate']).round(4))
""",True)
cell("""## 5 · Who could be overlooked?
Positive gaps mean overprediction. Compare recall and false alarms at an illustrative 40% review threshold. Age and missing photos show large errors. A small overall calibration gap does not imply fair exposure. Use rotation and manual review, never deny care based on a score.""")
cell("""display(pd.DataFrame(a['subgroups']).T.round(4))
show('calibration_and_error_analysis')
""",True)
cell("""## 6 · State coverage
State labels support the audit only. Counts below 100 are especially unstable. Missing regions have no error estimate.""")
cell("""display(pd.DataFrame(a['states']).T.round(4))
show('state_coverage')
""",True)
cell("""## 7 · Can metadata predict Pawpularity?
A positive RMSE difference means ridge did worse than the fold mean. Differences this small provide no evidence that the score can guide edits. The browser shows a starting average and optional flag estimates. Its light, detail and framing checks use local measurements. No adoption or revenue uplift is inferred.""")
cell("""b = report['B']
compare(b,'rmse')
print('Distinct flag patterns',b['distinct_patterns'])
print('Ridge minus mean RMSE',round(b['comparison']['Ridge']['rmse']-b['comparison']['Mean']['rmse'],5))
show('pawpularity_cv')
""",True)
cell("""## 8 · Budget assumptions per 1,000 users
Assume board conversion at half the tip rate, RM 45 per board gift and 400 verified actions capped at RM 200. Use illustrative RM 4/USD and 3% plus USD 0.30 per personal gift. The platform share is 10% of personal gifts. All sponsor money goes to care. The free-tier scenario assumes zero incremental hosting and provider inference costs. Verification, staff and reconciliation are excluded.""")
cell("""display(pd.DataFrame(report['economics']).T.round(2))
assert report['gzip_bytes'] < 150000
assert (output/'web/model/pawyyield_models.json').is_file()
assert sum(f['n'] for f in a['split_audit']) == 14993
assert sum(f['n'] for f in b['split_audit']) == 9912
print('Both full tables evaluated. Four figures and browser model produced.')
""",True)
nb.write(book,root/"notebooks/pawyyield_ml_pipeline.ipynb")
