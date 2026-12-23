# PawYield Studio | A portrait that helps another pet

[Live demo](https://waa68411-star.github.io/pawyyield-studio/) · [Project source](./README.md) · [Kaggle-ready notebook](notebooks/pawyyield_ml_pipeline.ipynb) · [Demo script](DEMO_SCRIPT.md)

The models use historical PetFinder data. Profiles, payments and sponsor activity are fictional.

## A reason to give

A visitor uploads a portrait, checks its lighting and framing, adds a name and campaign tag and downloads a free 1200 × 1500 card. The owner can leave with the card or tip $2, $5 or $10 toward a waiting pet’s care. The photo stays in the tab.

Meet Kopi, a fictional dog whose traits combine medians and modes from 489 older dogs. His estimated long-stay risk puts him near the top of the rescue board. Staff can rotate profiles, sort by funding gap and explore what the estimate would do under different listing details. The six examples use generated portraits, invented stories and cohorts of 102 to 5,011 listings. We never request live listings.

A $5 tip allocates $4.50 to care and $0.50 to platform support. Visitors can also sponsor a RM 25, RM 45 or RM 120 package with the same split. On PawWalk, three markers prompt a sponsor match of RM 0.50, capped at RM 200 per campaign. All match funds go to food. Fixed rules hold duplicates, unusually uniform rapid taps or paired device inconsistencies for review. A simulated burst of twenty attempts holds RM 10. Neither dataset contains fraud labels, so we claim no detection rate.

All receipts and balances reset on refresh. A real pilot would require beneficiary checks, payment settlement, duplicate-resistant accounting, independent event verification, appeals and published care receipts.

## Which pets need more visibility?

Of **14,993 Adoption Prediction listings**, 4,197 (27.99%) were class 4, still waiting after 90 days. We checked 307 breed, seven color and 15 state labels. The model uses age, species, mixed breed, primary coat, vaccination, fee, text length, missing notes, photo count, health and an older mixed-breed interaction. State is for auditing.

Five stratified group folds kept 5,595 rescuers in 5,487 connected groups. We linked rescuers sharing nonempty descriptions after normalizing case and whitespace. Each fold had zero overlapping rescuer IDs, pet IDs or normalized nonempty descriptions. Three inner group splits trained the sigmoid calibrator on held-out scores within each training fold. IDs and outcomes never enter predictors.

These pooled out-of-fold results use average precision (AP) and ten equal-width bins for expected calibration error (ECE). Lower Brier and ECE are better.

| Approach | ROC AUC | AP | Brier | ECE |
| --- | ---: | ---: | ---: | ---: |
| Shelter rule | .5741 | .3640 | .1992 | .0515 |
| Logistic | .6989 | .4644 | .1820 | .0205 |
| Logistic + Platt | .6989 | .4655 | .1819 | .0193 |
| Random forest | .7031 | .4717 | .1796 | .0158 |
| Histogram boosting | .7079 | .4844 | .1786 | .0083 |

Boosting performed best. We chose calibrated logistic for its small, inspectable browser equation, accepting a .0091 AUC gap. Its fold AUCs ranged from .6823 to .7209.

## Who could the board overlook?

At an illustrative 40% threshold, 1,304 of 2,401 flagged listings were long stays (54.31%). This catches only 31.07% of all long stays. Among 8,132 dogs and 6,861 cats, mean prediction errors were small (−0.03 and −0.26 percentage points), yet recall differed markedly (36.50% and 23.72%).

Signed gaps below are predicted minus observed long-stay rates, in percentage points.

| Slice | Gaps in listed order |
| --- | --- |
| Age 0–5, 6–11, 12–59, 60+ months | +1.31, −9.95, −1.85, +11.64 |
| Free, fee requested | −0.09, −0.42 |
| Photos 0, 1–2, 3–5, 6+ | −23.63, +2.14, −1.07, +0.39 |
| Primary black coat, other | −0.12, −0.16 |
| Predicted risk below 20%, 20% to below 40%, 40%+ | +1.36, −0.72, −1.23 |

For 341 listings without photos, the model predicted 38.83% against 62.46% observed. Selangor and Kuala Lumpur account for 83.77% of records, with gaps of +2.74 and −3.14 points. Only 14 state labels appear. Perlis has no observations and Labuan has three. Prioritize manual checks for sparse profiles, rotate visibility and never use the score to deny care. Historical listings may include later edits. Timing, unlinked duplicate pets and drift still need prospective testing.

## What does a photo tell us?

On **9,912 Pawpularity records**, five folds stratified by ten-point score bands kept photo IDs disjoint. Only 12 binary annotations were available, with 272 distinct combinations. We could not check shared owners or visually duplicate photos.

| Approach | RMSE | MAE |
| --- | ---: | ---: |
| Training-fold mean | 20.5910 | 15.4259 |
| Ridge | 20.5931 | 15.4224 |
| Random forest | 20.5937 | 15.3999 |
| Histogram boosting | 20.6100 | 15.4156 |

**No annotation model beat the mean on RMSE.** The studio opens at the training average of 38.04. Entering details changes a ridge estimate, with unknown flags set to training frequencies. Independent pixel measurements guide practical photo checks. We have no evidence that editing improves attention, adoption or donations.

## Budget deployment per 1,000 monthly users

Both models were refit on all rows. The complete [JSON](web/model/pawyyield_models.json) is 2,536 bytes, **1,265 bytes gzipped**, including defaults and examples. Chrome and Node matched Python across all 24,905 held-out scores within 7.11 × 10⁻¹⁵. A cold download of all static files per visitor would transfer about 624 MB per 1,000 visitors before compression. The sandbox assumes **about $0 incremental hosting** within a free static allowance and **$0 provider inference**. Staff and production controls are excluded.

Assume RM 4 per dollar, 30 tips averaging $5, 15 board gifts of RM 45 and 400 approved actions. That yields $150 + $168.75 + $50 = **$368.75 gross**. Care receives $336.88. After assumed fees of 3% plus $0.30 per personal gift, the platform retains $8.81. Alternative scenarios yield $101.25 and $807.50 gross. These are projections. A randomized pilot could measure net care funds per visitor, abandonment, exposure disparities and false holds.

[Validation details](reports/metrics.json) · [MIT](LICENSE) · [Documentation](LICENSE-DOCS.md)
