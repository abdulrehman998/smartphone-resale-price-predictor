# Smartphone Resale Price Predictor

A machine learning and data engineering system built by our team to estimate used smartphone resale prices in Pakistan (in PKR) along with a practical bargaining range.

**Live Frontend:** https://maaz-b.github.io/smartphone-resale-price-predictor/

---

## Project Overview

Pricing a used phone in Pakistan is notoriously messy. Two listings for the same phone model can differ by tens of thousands of rupees depending on whether the device is PTA-approved, carrier-locked (JV), has had a screen or battery replacement, or shows wear in battery health and cycle count. Classifieds listings also contain noise, placeholder prices, and inconsistent hardware naming.

We built this project end to end—moving from exploratory analysis in a notebook to an automated data collection, cleaning, training, and inference pipeline. When a user submits a phone's specifications and condition, the model predicts a fair asking price in PKR and returns a `±7%` bargaining range to help buyers and sellers negotiate realistically.

---

## Methodology & Data Pipeline

Our pipeline is structured around five stages so raw classifieds data can be refreshed, sanitized, enriched, and retrained reproducibly.

### 1. Data Collection (`src/scrapper/olx_scrapper.py`)

- We collect smartphone listings from OLX Pakistan's search endpoint in batches, filtering out obvious spam or implausible extreme prices during ingestion.
- Along with structured fields (`make`, `model`, `condition`, `pta_approved`, `city`, `latitude`, `longitude`, `created_at_epoch`, and `price_pkr`), we extract domain-specific signals from listing titles and descriptions using regular expressions:
  - **Battery health** (`battery_health`) and **cycle count** (`cycle_count`)
  - **Storage capacity** (`storage_gb`, normalizing `TB` values into GB where applicable)
  - **Market flags** such as JV/Gevey status (`is_jv`) and prior component repairs (`hardware_repaired`)
- If an existing raw CSV is older than 24 hours, the scraper clears it and starts fresh; otherwise, it resumes cleanly from the current row count.

### 2. Data Sanitization & Anonymization (`src/scrapper/data_normalizer.py`)

- We hash listing identifiers (`ad_id`) using a salted SHA-256 digest truncated to 16 characters so listings are de-identified consistently.
- We convert epoch timestamps into UTC date and datetime fields (`listing_date`, `listing_datetime_utc`) and round spatial coordinates (`latitude`, `longitude`) to four decimal places to avoid pinpoint residential exposure while keeping geographic signal.
- We standardize text categories (`make`, `model`, `condition`, `city`), cast numeric and binary columns cleanly, filter out very low or extreme outlier prices, and drop raw free-text fields (`raw_title`, `raw_description`) before downstream processing.

### 3. Hardware Specification Enrichment (`src/scrapper/spec_joiner.py`)

- Classifieds listings often omit full hardware specifications or use inconsistent slugs and model naming.
- We construct normalized lookup keys by combining `make` and `model`, stripping parenthetical notes and connectivity suffixes (`5G`, `4G`, `LTE`), and normalizing punctuation and spacing.
- We match listings against our transformed device specification catalog (`data/phone_specs_data/phone_spec_dict_transformed.csv`) using exact key lookup first, followed by token-sort fuzzy matching (`rapidfuzz`) above a similarity threshold, attaching attributes such as `chipset`, `ram_capacity`, `battery_mah`, display dimensions/resolution, camera megapixels, `release_year`, and `os_family`.

### 4. Cleaning & Feature Engineering (`src/preprocessing/cleaner.py`)

We run a three-step cleaning and feature engineering sequence:

1. **Structural cleaning and rare-category grouping:** We drop `model_name`, require core hardware specifications to be present, parse `ram_capacity` into numeric gigabytes, normalize `os_family` into `ios` or `android`, and group low-frequency categories (`chipset`, `make`, `city`) into `Other` / `other` to reduce sparsity.
2. **Dynamic relative outlier filtering:** Rather than relying on static year cutoffs, we compute continuous `device_age` from listing date and release year, flag placeholder prices (such as `99999` or `12345`), filter out implausible RAM-to-price combinations and low-priced premium Apple listings, and check prices against cohort medians (`make` and age bracket) as well as global bounds.
3. **Feature engineering:** We compute `mah_per_inches` (`battery_mah / display_size_inches`) and refine `device_age` using the time elapsed between a mid-year release anchor and the listing timestamp.

### 5. Modeling & Target Transformation (`src/training/train.py`)

- Because smartphone prices in PKR are right-skewed, we train on a log-transformed target using $\log(1 + \text{price in PKR})$ and invert predictions back to PKR at inference time using $\exp(\text{pred}) - 1$.
- Our preprocessing pipeline uses a `ColumnTransformer` with:
  - Median imputation and `StandardScaler` for numerical features
  - Most-frequent imputation for binary features
  - Most-frequent imputation and `OneHotEncoder` for categoricals such as `os_family`, `condition`, and `make`
  - Most-frequent imputation and `TargetEncoder` for higher-cardinality features such as `city` and `chipset`
- We train a `RandomForestRegressor` (`n_estimators=500`, `max_depth=16`, `max_features=0.6`, `min_samples_split=5`, `min_samples_leaf=2`, `random_state=42`).
- Before fitting on the full cleaned dataset and saving `models/latest_model.joblib`, we evaluate out-of-fold predictions using 5-fold cross-validation (`KFold` with `n_splits=5`, `shuffle=True`, `random_state=42`) and append each run's metrics and timestamp to `models/model_performance_history.csv`.

---

## Results & Evaluation

Evaluated on held-out / out-of-fold validation with predictions mapped back to raw PKR, our Random Forest model met our accuracy targets for practical resale estimation:

| Metric              | Result    | Notes                                                     |
| :------------------ | :-------- | :-------------------------------------------------------- |
| **Test Set MAPE**   | **18.9%** | Meets our target error margin for used market pricing     |
| **Log-Scale $R^2$** | **0.907** | Strong explanatory fit on $\log(1 + \text{price in PKR})$ |
| **Raw-Scale $R^2$** | **0.892** | High variance explained directly in PKR                   |

In addition to the point estimate (`asking_price` rounded to the nearest hundred PKR), the prediction service returns a `±7%` `bargaining_range` (`min` and `max` rounded to the nearest hundred PKR) so users see a realistic negotiation band rather than a single rigid number.

---

## API, Automation & Deployment

- **Backend Service (FastAPI):** Loads `models/latest_model.joblib` during application startup via a `lifespan` context manager and exposes:
  - `GET /health` to verify service and model readiness
  - `POST /predict` to score incoming device features, apply the target inverse transform, and return `asking_price`, `bargaining_range`, and `currency`
  - Feedback and admin endpoints for recording user satisfaction responses (`POST /feedback/satisfaction`) and serving satisfaction and model performance history for charts (`GET /admin/satisfaction`, `GET /admin/model-performance`)
- **Scheduled Retraining (GitHub Actions):** `.github/workflows/retrain.yml` runs on a weekly cron schedule (and supports manual `workflow_dispatch` runs) to execute the scraper, normalizer, spec joiner, cleaner, and trainer, then commits updated artifacts (`models/latest_model.joblib` and `models/model_performance_history.csv`) back to the repository.
- **Containerization & Hosting:** A `Dockerfile` packages the service with a non-root user and dynamic `$PORT` binding (`${PORT:-10000}`) for cloud container hosting such as Render, paired with the frontend interface hosted at https://maaz-b.github.io/smartphone-resale-price-predictor/.

---

## Repository Structure

```text
├── .github/workflows/       # Automated weekly scrape and retrain workflow
├── data/
│   ├── olx/                 # Raw, anonymized, augmented, and cleaned OLX datasets
│   └── phone_specs_data/    # Device specification catalog
├── models/                  # Serialized model artifact (latest_model.joblib) & metrics log
├── src/
│   ├── scrapper/            # olx_scrapper.py, data_normalizer.py, spec_joiner.py
│   ├── preprocessing/       # cleaner.py
│   ├── training/            # train.py
│   └── api/                 # FastAPI application and schemas
├── Dockerfile               # Container definition for deployment
└── requirements.txt         # Python dependencies
```

---

## Running Locally

1. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

2. **Run the data and training pipeline modules (as needed):**

   ```bash
   python -m src.scrapper.olx_scrapper
   python -m src.scrapper.data_normalizer
   python -m src.scrapper.spec_joiner
   python -m src.preprocessing.cleaner
   python -m src.training.train
   ```

3. **Start the FastAPI server:**
   ```bash
   uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
   ```
