# IPL first-innings score predictor

Static frontend (`public/`) plus two Python serverless functions (`api/`) that run
your trained network using NumPy only, so the deployment stays tiny.

```
ipl-predictor/
├── public/                 frontend (index.html, style.css, app.js)
├── api/
│   ├── _core.py            loads model, encodes + scales input, forward pass
│   ├── options.py          GET  /api/options  -> teams, venues, players
│   └── predict.py          POST /api/predict  -> predicted score
├── model/
│   ├── preprocessing.json  encoder classes + scaler mean/scale (included)
│   └── weights.npz         created by convert_model.py (step 1)
├── source_artifacts/       your original .keras and .pkl files (not deployed)
├── convert_model.py        one-time converter
├── requirements.txt        numpy
├── vercel.json
└── .vercelignore
```

## 1. Convert the model (once)

TensorFlow is far too large for Vercel, so convert the Keras weights to NumPy:

```bash
pip install tensorflow scikit-learn numpy
python convert_model.py
```

It writes `model/weights.npz` and checks that the NumPy output matches Keras.
You must see `OK - ready to deploy.` before continuing.

## 2. Test locally (optional)

```bash
npm i -g vercel
vercel dev
```

Open http://localhost:3000.

## 3. Deploy

Option A, CLI:

```bash
vercel          # preview
vercel --prod   # production
```

Option B, GitHub: push this folder to a repo, then in Vercel choose
Add New → Project → import the repo → Deploy. No build settings are needed
(Framework Preset: Other, leave Build and Output fields empty).

## API

```
POST /api/predict
{"bat_team":"Chennai Super Kings","bowl_team":"Mumbai Indians",
 "venue":"Wankhede Stadium","batsman":"MS Dhoni","bowler":"JJ Bumrah"}

200 -> {"score": 171, "inputs": {...}}
422 -> {"errors": {"batsman": "Choose a value from the list."}}
```
