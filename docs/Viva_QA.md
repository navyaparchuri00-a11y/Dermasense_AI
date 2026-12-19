# DermaSense AI – Final-Year Viva Questions & Answers

**Q1. What is the main objective of DermaSense AI?**  
**A:** DermaSense AI is an educational and research skin-health analysis prototype that validates skin image quality with OpenCV, classifies 10 supported skin conditions using a `.keras` DenseNet121 CNN with 4-view Test-Time Augmentation (TTA), detects out-of-scope photos via Top-5 feature similarity, explains predictions visually with Grad-CAM, and connects users with Admin-verified dermatologists via a real double-booking-free appointment system.

**Q2. Why did you curate 10 balanced classes instead of training on all 198 folders in `dataset/`?**  
**A:** Many of the 198 folders in `dataset/` contain as few as 10–19 images, leaving only 1–3 samples for validation/testing and causing severe overfitting. Selecting 10 distinct clinical classes with the maximum 60 images each (`600` total) enabled a clean 70/15/15 stratified split (`420/90/90`), reliable confusion matrix & F1 metrics (`84.44%` 4-view TTA test accuracy, `0.8427` macro F1), and accurate educational recommendations for every supported class.

**Q3. Why did you use DenseNet121 with a flat Functional model instead of Sequential?**  
**A:** DenseNet121 reuses multi-scale features through dense skip connections, generalizing better on dermatology lesions without excessive parameter bloat (`82.22%` single-view and `84.44%` 4-view TTA test accuracy). Wiring `base_model.input` and `base_model.output` into a single flat Functional `tf.keras.Model` keeps the final convolutional layer (`relu`) directly accessible inside the top-level graph so `tf.GradientTape` computes Grad-CAM and `gap` extracts normalized embeddings for Top-5 OOD detection cleanly.

**Q4. How do you ensure preprocessing in Django matches model training?**  
**A:** Both `ml_training/preprocessing.py` and `scanner/services/image_quality.py` apply the exact same `imagenet_std` pipeline: convert OpenCV `BGR → RGB`, resize to `224×224` using `cv2.INTER_AREA`, scale to `[0, 1]`, and normalize via `(pixel_float32 / 255.0 - imagenet_mean) / imagenet_std`. `ml_models/class_labels.json` stores the exact class ordering, thresholds (`0.60` confidence, `0.667` OOD similarity), `last_conv_layer` (`"relu"`), and `tta_enabled` contract.

**Q5. How does your OpenCV Image Quality Checker work?**  
**A:** Before running CNN inference, `evaluate_image_quality()` decodes uploaded/camera bytes, checks minimum `100×100` resolution, measures sharpness using Laplacian variance (`cv2.Laplacian(gray, cv2.CV_64F).var() >= 30.0`), and checks lighting using mean grayscale brightness (`40.0 <= mean <= 230.0`). Poor-quality images are rejected with specific feedback.

**Q6. Explain Grad-CAM and how it builds trust.**  
**A:** Grad-CAM computes the gradient of the predicted class score with respect to the feature maps of the last convolutional layer (`relu`), global-average-pools those gradients as channel weights, takes a ReLU-filtered weighted sum, normalizes to `[0, 1]`, and overlays a `COLORMAP_JET` heatmap onto the original image. Our system also summarizes which spatial region (e.g., center, lower-left) had the highest activation.

**Q7. How do you prevent double bookings in the Appointment Booking System?**  
**A:** Using three layers of protection:
1. `transaction.atomic()` wraps booking creation.
2. `AppointmentSlot.objects.select_for_update()` locks the row during the transaction and checks `is_booked == False` and `is_blocked == False`.
3. A database-level partial `UniqueConstraint` (`unique_active_booking_per_slot`) ensures SQLite itself rejects duplicate active bookings on the same slot.

**Q8. How do you ensure no fake doctors or unverified profiles appear to patients?**  
**A:** Doctors start with `verification_status = PENDING` and must upload credentials (`DoctorVerificationDoc`). Public doctor search and booking views filter strictly on `verification_status="VERIFIED"`, and only Admin accounts can inspect protected credential documents and approve/reject doctors.

**Q9. How does Nearby Doctor GPS Search work?**  
**A:** The browser's HTML5 Geolocation API captures the user's latitude/longitude with an animated radar indicator, sends coordinates to Django, computes real great-circle distance using the Haversine formula (`haversine_km`), sorts verified doctors nearest-first, and plots clinic pins on an interactive Leaflet/OpenStreetMap map alongside Call (`tel:`) and Google Maps navigation links.

**Q10. How do you protect patient privacy and medical safety?**  
**A:** Uploaded skin images and Grad-CAM visuals are served only through an `@login_required` ownership-checked view (`protected_image_view`), users can permanently delete scans (with `post_delete` signals cleaning disk files), predictions `< 60%` confidence or `< 0.667` Top-5 OOD similarity display an Uncertain / Out-of-Scope Warning, and both the UI and English/Telugu assistant refuse to diagnose or prescribe medication.
