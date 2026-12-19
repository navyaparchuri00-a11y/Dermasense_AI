# DermaSense AI – Final-Year Major Project Report & Abstract

**Project Title:** DermaSense AI – An Intelligent, Explainable and Personalized Skin Health Analysis Platform  
**Technology Stack:** Python 3.10 · Django 4.2.16 · TensorFlow/Keras 2.15.0 (`.keras`) · OpenCV 4.9.0 · SQLite · HTML/CSS/JavaScript (PWA Mobile-Ready UI) · Leaflet/OpenStreetMap · Open-Meteo · ReportLab

---

## 1. Abstract

Skin conditions are among the most widespread health concerns globally, yet early visual awareness and timely access to verified dermatologists remain challenging—especially outside major urban centers. **DermaSense AI** is an end-to-end, full-stack web and mobile-ready (PWA) application built to bridge preliminary educational skin-health analysis and real clinical consultation.

Users can upload skin photos or capture live camera frames (with a guided center-square lesion crop), which first pass through an **OpenCV image-quality gate** checking resolution, sharpness (Laplacian variance), and brightness/lighting. Validated images are preprocessed identically to training (`224×224` RGB converted to `[0, 1]` and standardized using ImageNet mean/std) and evaluated by a fine-tuned **DenseNet121 Convolutional Neural Network** exported in `.keras` format across **10 balanced skin-condition classes** (`600` curated images from `dataset/`, achieving **82.22% single-view** and **84.44% 4-view TTA test accuracy** with **0.8427 macro F1-score**).

To make predictions transparent and safe, **Grad-CAM (Gradient-weighted Class Activation Mapping)** extracts gradients from layer `relu` to render the original image, thermal heatmap, combined overlay, and an automated spatial region explanation. Predictions below `60%` confidence or `< 0.667` Top-5 cosine feature similarity against training embeddings trigger explicit **Uncertain / Out-of-Scope Prediction Warnings**, and every condition maps to non-prescriptive educational care guidance and downloadable PDF reports. Finally, the platform integrates a **two-sided real appointment booking system** featuring email verification, optional Google OAuth 2.0 Sign-In, Admin credential verification, Haversine GPS + interactive Leaflet map search for verified clinics only, atomic double-booking prevention (`transaction.atomic()`, `select_for_update()`, and SQLite partial `UniqueConstraint`), English/Telugu educational chat assistance, and environmental UV/weather alerts.

---

## 2. Problem Statement & Objectives

### Problem Statement
- Many online AI demos show opaque predictions without explaining *why* the model chose a label or warning when image quality is poor.
- Many student projects display hardcoded "fake doctors" and mock slots instead of real credential-verified booking workflows.

### Objectives Achieved
1. **Quality-Gated AI Analysis:** Reject blurry, dark, overexposed, or corrupt uploads before inference.
2. **Explainable AI (Grad-CAM):** Visually highlight influential lesion regions alongside plain-English spatial descriptions.
3. **Medical Safety & Privacy:** Enforce educational-only disclaimers (no prescriptions/diagnoses), confidence uncertainty warnings, and ownership-protected media serving + user scan deletion.
4. **Verified Two-Sided Healthcare Booking:** Require Admin verification of doctor credentials before listing clinics; prevent double-bookings atomically.
5. **Accessible Multilingual & Mobile Experience:** Provide English & Telugu educational assistance, live GPS map discovery, and a responsive PWA mobile tab interface.

---

## 3. Dataset & CNN Model Summary

- **Source Dataset (`dataset/`):** `6,584` `.jpg` images across `198` classes (ranging `10–60` images/class).
- **Curated Balanced Subset (`ml_training/prepare_dataset.py`):** Selected `10` clinically distinct classes with `60` images each (`600` total), split deterministically into **70% Train (`420`) / 15% Validation (`90`) / 15% Test (`90`)**.
- **Architecture (`ml_training/train_cnn.py`):** Flat Functional `DenseNet121` (`include_top=False`, `weights="imagenet"`) + `GlobalAveragePooling2D` (`gap`) + `Dropout(0.35)` + `Dense(192, relu)` + `Dropout(0.25)` + `Dense(10, softmax)` with `CategoricalCrossentropy(label_smoothing=0.03)`.
- **Two-Stage Training:**
  - Stage 1: Head training (`Adam 1e-3`, up to 16 epochs, base frozen)
  - Stage 2: Fine-tuning top `conv5_*` layers with `BatchNormalization` kept frozen (`Adam 6e-5`, up to 22 epochs, `EarlyStopping` + `ReduceLROnPlateau`)
- **Observed Test Metrics (`90` held-out test images):**
  - **Single-View Test Accuracy:** `82.22%` (`0.8222`) · **Test Loss:** `0.7380`
  - **4-View TTA Test Accuracy:** `84.44%` (`0.8444`)
  - **Macro Avg Precision / Recall / F1 (4-View TTA):** `0.8625 / 0.8444 / 0.8427`
  - **Out-of-Scope (OOD) Calibration:** Top-5 training embedding similarity check (`threshold = 0.667` in `ml_models/class_labels.json`)
- **Exported Artifacts:** `ml_models/dermasense_model.keras`, `ml_models/class_labels.json`, and `ml_models/ood_centroids.npz`.

---

## 4. System Modules & Folder Architecture

- **`User_Application/`**: User-facing web/PWA templates (`home.html`, `about.html`, `contact.html`, `feedback.html`, `forgot_password.html`, `register.html`, `login.html`, `dashboard.html`, `upload_image.html`, `live_scan.html`, `prediction_result.html`, `gradcam.html`, `recommendations.html`, `scan_history.html`, `compare_images.html`, `nearby_doctors.html`, `doctor_profile.html`, `book_appointment.html`, `my_appointments.html`, `profile.html`), views, URLs, and facades.
- **`Admin_Application/`**: Admin login, dashboard, user activation control, doctor profile & credential verification, appointment monitoring & status actions, complaint resolution, feedback review, CSV/on-screen platform reports, dynamic platform information settings (`PlatformSetting`), and `doctor_portal/` (dedicated doctor registration, login, and sectioned workspace routes).
- **Core Domain Apps (`accounts`, `scanner`, `doctors`, `appointments`, `wellness`, `adminpanel`)**:
  - `accounts`: Email-based `CustomUser` (with `is_email_verified`), `UserProfile`, signed email verification tokens, Google OAuth 2.0 flow, password reset, `@role_required` guards.
  - `scanner`: OpenCV quality checks (`image_quality.py`), singleton `.keras` loader with 4-view TTA & Top-5 OOD check (`model_loader.py`), Grad-CAM (`gradcam.py`), 10-class recommendations (`recommendations.py`), PDF export (`pdf_report.py`), history, timeline, comparison, reminders.
  - `doctors`: `DoctorProfile`, `DoctorVerificationDoc`, `DoctorAvailability`, `AppointmentSlot`, slot generation, Haversine GPS distance search, Doctor Portal appointment tabs (`Requests`, `Confirmed`, `History`).
  - `appointments`: Atomic `Appointment` booking (`DSA-YYYYMMDD-XXXXXX`), double-booking DB constraint, cancel/reschedule, `Notification` inbox & email/SMS logs.
  - `wellness`: English/Telugu educational assistant (`assistant.py`), Open-Meteo UV/weather/humidity service (`environment.py`), `Complaint`, `Feedback`, and `PlatformSetting`.

---

## 5. Testing Summary (`python manage.py test`)

All **29 automated tests** across `accounts`, `scanner`, `doctors`, `appointments`, and `wellness` passed (`Ran 29 tests in 69.032s — OK`), alongside `python manage.py check` reporting zero issues and `ml_training/validate_gradcam.py` generating Grad-CAM panels across all 10 classes:
- Registration, signed email verification tokens, resend verification, Google OAuth 2.0 callback, email login, wrong-password rejection, profile management, password reset email, and logout.
- All public, patient, doctor, admin, `User_Application`, `Admin_Application` (including CSV report export and `PlatformSetting` updates), and `doctor_portal` (`requests`, `confirmed`, `history`) routes and role-guard redirects.
- OpenCV rejection of blurry/dark/corrupt images; real `DenseNet121` `.keras` 4-view TTA inference on uploads and base64 live camera frames; Top-5 OOD rejection on non-lesion synthetic images.
- Grad-CAM heatmap & overlay PNG generation, protected media access control (`404` for unauthorized users), PDF export (`%PDF`), permanent scan deletion, and reminder CRUD.
- Doctor profile creation, credential upload protection, Admin verification workflow, automatic slot generation, verified-only GPS Haversine sorting.
- Atomic booking, double-booking `IntegrityError` / lock rejection, doctor accept/complete, patient reschedule & cancellation slot release, notifications, complaints, feedback, and English/Telugu assistant safety refusals.
