# Smartphone Resale Price Predictor (Pakistan, OLX)

Machine-learning regression project that predicts the **asking price (PKR)** of a used/new smartphone listing on OLX Pakistan from its specs, condition and location.

**Live Frontend:** https://maaz-b.github.io/smartphone-resale-price-predictor/

- **Notebook:** `price_predictor_olx.ipynb`
- **Data:** `data/olx/olx_augmented.csv` (9,560 scraped listings, 27 columns, specs joined from a phone-spec database)
- **Final model:** tuned Random Forest on log-transformed price
- **Test result:** MAPE **18.9%**, R² **0.892**, MAE **PKR 18,327**

---

## 1. Problem

People selling phones in Pakistan have no reliable reference price. Given a listing's make, model specs, storage, PTA status, condition and city, the model estimates a fair asking price. The target is an *asking* price, not a transaction price.

## 2. Workflow

| Step | What was done |
|---|---|
| Load & inspect | 9,560 rows; `battery_health` (72% missing), `cycle_count` (97%), `charging_watts` (73%) dropped |
| Cleaning | Dropped rows missing core specs (9,560 → 6,169); parsed `ram_capacity` ("8GB/12GB" → 8); `os_family` → ios/android |
| Rare grouping | `chipset`, `make`, `city`: categories with fewer than 20 rows → "Other" |
| Feature engineering | `mah_per_inches` (battery / screen size), `device_age` (listing date − release year) |
| Target | `log1p(price_pkr)` because price is right-skewed; predictions converted back with `expm1` |
| Preprocessing | `ColumnTransformer`: median impute + scale (numeric), most-frequent impute (binary), one-hot (`os_family`, `condition`, `make`), target-encode (`city`, `chipset`) |
| Models | Linear, Ridge, Lasso, LassoCV, ElasticNetCV, Decision Tree, Random Forest, LightGBM, CatBoost, XGBoost (5-fold CV) |
| Error analysis | Worst predictions were scam/installment ads (e.g. iPhone listed at PKR 25,000) |
| Bogus-ad filter | `dynamic_relative_cleaning()` removes placeholder prices, impossible RAM/price combos, Apple price floors, and prices outside 0.28x–3.5x of the make/age-cohort median (6,169 → 5,623 rows) |
| Tuning | GridSearchCV optimising MAPE for Random Forest (144 combos) and XGBoost (192 combos) |
| Final test | Fit on train, evaluated once on 20% hold-out |

## 3. Results

**5-fold CV on the training set (MAPE, lower is better)**

| Model | Raw data | After bogus-ad removal |
|---|---|---|
| Linear Regression | 37.6% | 24.7% |
| Ridge | 37.6% | 24.7% |
| Decision Tree | 37.3% | 25.1% |
| Random Forest | 30.5% | 19.9% |
| CatBoost | 29.7% | 20.0% |
| XGBoost | 31.6% | 20.2% |
| **Random Forest (tuned)** | – | **19.5%** |
| XGBoost (tuned) | – | 19.4% |

Lasso with default `alpha=1` collapsed to a constant prediction (R² ≈ 0); `LassoCV` fixed this (MAPE 37.8% on raw data).

**Final hold-out test (tuned Random Forest)**

| MAE | RMSE | MAPE | R² | R² (log) |
|---|---|---|---|---|
| 18,327 | 30,755 | 18.9% | 0.892 | 0.907 |

Random Forest was chosen over XGBoost: practically identical MAPE, simpler and cheaper to run.

## 4. Key Findings

1. **Data quality mattered more than model choice.** Removing scam and installment ads improved MAPE by about 10 percentage points for every model; switching from linear to tree models gained about 5.
2. **Strongest price signals:** `display_height_px` (r = 0.51, a proxy for flagship/iPhone class), `ram_capacity` (0.44), `storage_gb` (0.41), `release_year` (0.35).
3. **Newer is pricier:** `device_age` correlates at -0.35 with price.
4. **Geography has almost no linear signal:** latitude/longitude correlations are about 0.01–0.03.
5. **Engineered `mah_per_inches`** (r = -0.20) is more correlated than either input (battery -0.07, size 0.03), but it mostly acts as a proxy for phone class.
6. **`pta_approved` is negatively correlated (-0.16)**, which is confounded by brand/age, not a causal effect. Interpret with care.

## 6. Limitations

- Predicts **asking** price; OLX sellers usually negotiate down.
- Battery health (the most informative used-phone signal) was too sparse to use.
- Data is a single scrape; prices drift with the PKR exchange rate and new releases, so the model needs periodic retraining.
- Accuracy is roughly ±19% on average and worse for rare models.

## 7. How to Run

```bash
git clone https://github.com/maaz-b/smartphone-resale-price-predictor.git
cd smartphone-resale-price-predictor
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install pandas numpy scikit-learn seaborn matplotlib category_encoders lightgbm catboost xgboost jupyter
jupyter notebook price_predictor_olx.ipynb
```

Notebook was run on Python 3.14 with pandas 3.x; `TargetEncoder` requires scikit-learn >= 1.3. Place the dataset at `data/olx/olx_augmented.csv`.
