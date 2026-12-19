# DermaSense AI

**An Intelligent, Explainable and Personalized Skin Health Analysis Platform**

> **Medical Safety Notice:** DermaSense AI is an educational and research prototype. It does not provide medical diagnoses or prescriptions. Always consult a qualified dermatologist for clinical advice.

## Key Features

- **Lesion Scan & Explainable AI** — Image upload and live camera target-crop scanning powered by **DenseNet121** with **Grad-CAM** heatmap overlays, OpenCV quality checks (sharpness & brightness), and Out-of-Distribution (OOD) similarity verification.
- **Mobile Phone Camera Integration (Android IP Webcam)** — Wireless live camera streaming over Wi-Fi / mobile hotspot with Start, Stop, Capture, Retake, **Front ↔ Back Camera Switch**, and direct routing to Lesion Scan or Face Scan (with automatic timeout/reconnect handling).
- **Face Scan** — Live facial appearance analysis with tailored over-the-counter (OTC) skincare routine suggestions.
- **Multilingual Skin Advisor** — Interactive guidance supporting **12 Indian languages**.
- **Weather & UV Skin Tips** — Live GPS-based weather and UV index insights on the dashboard.
- **Doctors & Appointments** — Nearby dermatologist finder (GPS) with appointment slot booking.
- **Tracking & Reports** — Patient dashboard, scan history, before/after comparison slider, reminders, notifications, downloadable **PDF reports**, and an Admin / Doctor portal.

## AI Model Summary

| Metric | Value |
| --- | --- |
| Architecture | DenseNet121 (3-stage fine-tuning) |
| Dataset | SD-198 (curated 10-class subset: 600 images — 420 train / 90 val / 90 test) |
| Single-View Test Accuracy | 81.11% (73 / 90) |
| 8-View TTA Test Accuracy | 84.44% (76 / 90) |
| Macro Avg (P / R / F1) | 85.96% / 84.44% / 84.16% |
| OOD Index | 420 train embeddings (threshold `0.673`, mean `0.800`) |

## Project Structure

- `User_Application/` — User-facing portal package (`templates/`, `static/{css,js,images}/`, `views.py`, `urls.py`, `models.py`, `forms.py`)
- `Admin_Application/` — Admin-facing portal package (`templates/`, `static/{css,js,images}/`, `views.py`, `urls.py`, `models.py`, `forms.py`)
- `accounts/`, `scanner/`, `doctors/`, `appointments/`, `wellness/`, `adminpanel/` — Core modular Django domain apps
- `scanner/services/ip_webcam.py` — Android IP Webcam streaming, snapshot capture, and front/back camera switching service
- `../ml_training/` — CNN training, evaluation, and Grad-CAM validation scripts
- `../ml_models/` — Exported `.keras` model and `class_labels.json`

## Local Run Commands (Python 3.10 + Django 4.2.16)

```bat
..\.venv\Scripts\activate
python manage.py migrate
python manage.py test
python manage.py runserver