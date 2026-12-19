# DermaSense AI – Project Presentation (PPT) Slide Outline

## Slide 1: Title Slide
- **Title:** DermaSense AI – An Intelligent, Explainable and Personalized Skin Health Analysis Platform
- **Subtitle:** Final-Year B.Tech Major Project
- **Stack:** Python 3.10 · Django · TensorFlow/Keras (`.keras`) · OpenCV · SQLite · HTML/CSS/JS

## Slide 2: Problem Statement & Motivation
- High prevalence of skin conditions vs. limited early awareness and specialist access.
- Black-box AI predictions lack trust without visual explainability (Grad-CAM) and quality gating.
- Need for genuine, credential-verified appointment booking instead of dummy mock listings.

## Slide 3: Proposed System & Objectives
- Quality-checked skin image upload & live camera capture (OpenCV).
- Deep-learning classification across 10 curated skin conditions.
- Explainable Grad-CAM heatmaps + uncertain prediction safety warnings.
- Real two-sided Patient ↔ Doctor ↔ Admin booking workflow with GPS discovery.

## Slide 4: System Architecture
- Present the System Architecture diagram from `docs/System_Diagrams.md`:
  - Browser / Mobile PWA → Django Views → OpenCV Quality Gate → `.keras` DenseNet121 (4-View TTA + Top-5 OOD) + Grad-CAM → SQLite & Protected Media.

## Slide 5: Dataset & Preprocessing (`dataset/`)
- Raw dataset: `6,584` images across `198` folders (`10–60` images/class).
- Curated balanced subset: **10 classes × 60 images = 600 images** (`420` Train / `90` Val / `90` Test).
- Shared preprocessing contract (`imagenet_std`): `BGR → RGB`, resize `224×224`, pixel normalization `(pixel / 255.0 - imagenet_mean) / imagenet_std`.

## Slide 6: CNN Architecture & Training Results
- Flat Functional **DenseNet121** transfer learning (`relu` last conv layer, `Dense(192)`, `label_smoothing=0.03`) + two-stage fine-tuning (`conv5_*`).
- **Single-View Test Accuracy:** `82.22%` · **4-View TTA Test Accuracy:** `84.44%` (`90` held-out test images) · **Macro F1-Score:** `0.8427`.
- Show `ml_training/outputs/training_history.png` and `ml_training/outputs/confusion_matrix.png`.

## Slide 7: Explainable AI (Grad-CAM) & Safety Guardrails
- Extracts gradients from `relu` to produce Original, Thermal Heatmap, and Blended Overlay views.
- Computes spatial focus zone (e.g., central, lower-left) and coverage %.
- Low confidence (`< 60%`) or Top-5 OOD similarity (`< 0.667`) triggers Uncertain / Out-of-Scope Warning; zero medication prescriptions or medical diagnosis claims.

## Slide 8: Database Design (SQLite)
- 15 normalized models: `CustomUser`, `UserProfile`, `DoctorProfile`, `DoctorVerificationDoc`, `DoctorAvailability`, `AppointmentSlot`, `SkinScan`, `PredictionResult`, `ScanHistory`, `Reminder`, `Appointment`, `Notification`, `Complaint`, `Feedback`, `PlatformSetting`.
- Constraints: partial `UniqueConstraint` preventing double-bookings, `CheckConstraint` on slot times, `post_delete` file cleanup.

## Slide 9: Live Application Portals & Features
- **User Application & Mobile PWA:** Email verification & Google OAuth 2.0 Sign-In, Upload/Live Camera target crop, History & Timeline, Side-by-Side Comparison, PDF Reports, GPS Nearby Doctors + Leaflet Map, English/Telugu Assistant, Open-Meteo UV/Weather alerts.
- **Doctor Portal:** Clinic profile, credential upload, availability slot generator, filtered Requests/Confirmed/History tabs, Accept/Reject/Complete bookings.
- **Admin Application:** Credential verification, doctor profile moderation, user management, appointment filtering/actions, complaints, feedback, CSV/on-screen reports, and Platform Information settings.

## Slide 10: Testing Results & Conclusion
- **29/29 automated tests passing** (`python manage.py test accounts scanner doctors appointments wellness` — `69.032s`), covering Auth & Email Verification, OpenCV quality rejection, real `DenseNet121` `.keras` + TTA + Top-5 OOD + Grad-CAM inference, PDF export, atomic double-booking prevention, GPS sorting, Admin platform/CSV management, Doctor Portal tabs, and bilingual assistant safety.
- **Future Scope:** Larger clinical dataset expansion, MySQL/PostgreSQL migration, live SMS gateway & video tele-dermatology.
