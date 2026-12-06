# ResaleIQ frontend

Web interface for the smartphone resale price predictor. Users enter a phone's details and get a predicted asking price and a bargaining range from the FastAPI backend (`POST /predict`).

Built with React and Vite. Deployed to GitHub Pages by `.github/workflows/deploy-frontend.yml` whenever files in `frontend/` change on `main`.

## Run locally

Requires Node 20.19+ or 22.12+.

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Then open http://localhost:5173.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `https://smartphone-resale-price-predictor.onrender.com` | Backend base URL |

Locally, set this in `frontend/.env`. For the GitHub Pages build, set it as a repository variable under **Settings → Secrets and variables → Actions → Variables**.

## Structure

| Path | Contents |
|---|---|
| `src/components/Intro.jsx` | Animated intro that opens the app automatically |
| `src/components/Predictor.jsx` | Input form, loading state and result |
| `src/components/ChipsetSelect.jsx` | Searchable chipset dropdown |
| `src/api.js` | Calls to `/health` and `/predict` |
| `src/options.json` | Brands, cities, conditions and chipsets taken from `data/olx/olx_augmented.csv` |
