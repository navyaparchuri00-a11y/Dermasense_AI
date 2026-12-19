# DermaSense AI – Intelligent, Explainable & Personalized Skin Health Analysis Platform

> **Medical Safety Notice:** DermaSense AI is an educational and research prototype. It does not claim clinical certainty, provide medical diagnoses, or prescribe medications. Always consult a qualified dermatologist.

## Repository Structure

- `dermasense_project/` — Django 4.2.16 full-stack application (`User_Application/`, `Admin_Application/`, `accounts/`, `scanner/`, `doctors/`, `appointments/`, `wellness/`, `adminpanel/`)
- `ml_training/` — CNN preprocessing, training, evaluation, and Grad-CAM validation scripts + evaluation charts (`ml_training/outputs/`)
- `ml_models/` — Exported DenseNet121 `.keras` model (`dermasense_model.keras`), inference contract (`class_labels.json`), and OOD similarity index (`ood_centroids.npz`)
- `docs/` — Project report, system diagrams, presentation outline, and viva Q&A

## Model Snapshot (from `ml_training/outputs/metrics_summary.json` & `ml_models/class_labels.json`)

- **Architecture:** `DermaSense_DenseNet121` (`.keras`, `224×224` RGB, `imagenet_std` preprocessing, Grad-CAM layer `relu`)
- **Single-View Test Accuracy:** `81.11%` · **TTA Test Accuracy:** `84.44%`
- **Macro Avg (Precision / Recall / F1):** `0.8596 / 0.8444 / 0.8416` (`90` test samples)
- **Confidence / OOD Guard:** Confidence threshold `0.60`, Top-5 OOD similarity threshold `0.673`

## Local Setup (Python 3.10)

```bat
py -3.10 -m venv .venv
.venv\Scripts\activate
python -m pip install -r ml_training\requirements_ml.txt
python -m pip install -r dermasense_project\requirements.txt
copy dermasense_project\.env.example dermasense_project\.env
cd dermasense_project
python manage.py migrate
python manage.py runserver
```

Configure optional SMTP (`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`) and Google OAuth (`GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`) in `dermasense_project/.env`.
