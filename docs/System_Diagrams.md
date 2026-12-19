# DermaSense AI – Architecture, ER, DFD & UML Diagrams

## 1. System Architecture Diagram

```mermaid
flowchart LR
    User["Patient / Doctor / Admin Browser or Phone PWA"] <--> Django["Django 4.2 Backend"]
    Django --> Auth["accounts (Email Auth, Verification & Google OAuth)"]
    Django --> CV["OpenCV Quality Gate (Blur & Brightness)"]
    CV --> Model["TensorFlow/Keras DenseNet121 (.keras) + 4-View TTA & Top-5 OOD"]
    Model --> GradCAM["Grad-CAM Engine (relu)"]
    Django --> Booking["Atomic Booking & Slot Locking"]
    Django --> Wellness["En/Te Assistant, Platform Settings & Open-Meteo UV/Weather"]
    Django <--> SQLite[("SQLite Database")]
    Django <--> Media["Protected Media (Scans, Grad-CAM, Credentials)"]
```

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    CustomUser ||--|| UserProfile : "has"
    CustomUser ||--o| DoctorProfile : "registers as"
    CustomUser ||--o{ SkinScan : "uploads"
    CustomUser ||--o{ ScanHistory : "owns"
    CustomUser ||--o{ Reminder : "schedules"
    CustomUser ||--o{ Appointment : "books as patient"
    CustomUser ||--o{ Notification : "receives"
    CustomUser ||--o{ Complaint : "submits"
    CustomUser ||--o{ Feedback : "submits"

    SkinScan ||--|| PredictionResult : "produces"
    SkinScan ||--|| ScanHistory : "logs"
    SkinScan ||--o{ Reminder : "linked to"
    SkinScan ||--o{ Appointment : "attached to"

    DoctorProfile ||--o{ DoctorVerificationDoc : "submits"
    DoctorProfile ||--o{ DoctorAvailability : "defines"
    DoctorProfile ||--o{ AppointmentSlot : "owns"
    DoctorProfile ||--o{ Appointment : "receives"

    DoctorAvailability ||--o{ AppointmentSlot : "generates"
    AppointmentSlot ||--o{ Appointment : "reserved by"
```

---

## 3. Data Flow Diagram (DFD Level 0 – Context Diagram)

```mermaid
flowchart LR
    Patient["Patient"] -- "Skin Image, Symptoms, Booking Request" --> System["DermaSense AI Platform"]
    System -- "Prediction, Grad-CAM, PDF, Booking ID, Alerts" --> Patient
    Doctor["Dermatologist"] -- "Credentials, Availability Slots, Accept/Reject" --> System
    System -- "Appointment Requests, Linked Scans, Notifications" --> Doctor
    Admin["Administrator"] -- "Verify Doctors, Resolve Complaints, Review Feedback" --> System
    System -- "Verification Queue, Platform Reports, Audit Logs" --> Admin
```

---

## 4. Data Flow Diagram (DFD Level 1 – AI Scan & Booking)

```mermaid
flowchart TD
    P["Patient"] --> Upload["1.0 Upload / Live Camera"]
    Upload --> Quality["2.0 OpenCV Blur & Brightness Check"]
    Quality -- "Fail" --> Err["Reject with Guidance"]
    Quality -- "Pass" --> CNN["3.0 .keras CNN Prediction & Grad-CAM"]
    CNN --> Store["4.0 Save SkinScan, PredictionResult & ScanHistory"]
    Store --> Output["5.0 Results, Recommendations & PDF Report"]
    P --> Search["6.0 GPS / City Verified Doctor Search"]
    Search --> Book["7.0 Atomic Slot Lock & Appointment Creation"]
    Book --> DB[("SQLite DB")]
    Book --> Notify["8.0 In-App & Email Notifications"]
```

---

## 5. UML Sequence Diagram – Atomic Appointment Booking

```mermaid
sequenceDiagram
    participant P as Patient Browser
    participant V as Django Booking View
    participant DB as SQLite (transaction.atomic)
    participant N as Notification Service
    participant D as Verified Doctor

    P->>V: POST slot_id, linked_scan, notes
    V->>DB: BEGIN TRANSACTION & SELECT FOR UPDATE slot
    alt Slot already booked or unverified doctor
        V-->>P: Reject booking (No double-booking)
    else Slot is open
        V->>DB: INSERT Appointment (DSA-YYYYMMDD-XXXXXX)
        V->>DB: UPDATE slot SET is_booked = True
        V->>DB: COMMIT
        V->>N: Notify Patient & Doctor (In-App + Email)
        V-->>P: Redirect to Appointment History with Booking ID
    end
    D->>V: POST Accept / Reject / Complete
    V->>DB: Update Appointment Status (+ free slot if rejected)
```

---

## 6. UML Class Diagram (Core Domain Classes)

```mermaid
classDiagram
    class CustomUser {
        +String email
        +String full_name
        +String role
        +Boolean is_email_verified
        +Boolean is_active
    }
    class SkinScan {
        +ImageField image
        +String source
        +Float blur_score
        +Float brightness_score
        +Boolean quality_passed
    }
    class PredictionResult {
        +String predicted_class
        +Float confidence_score
        +Boolean is_uncertain
        +ImageField gradcam_heatmap
        +ImageField gradcam_overlay
    }
    class DoctorProfile {
        +String medical_license_number
        +String clinic_name
        +String city
        +Decimal consultation_fee
        +String verification_status
    }
    class AppointmentSlot {
        +Date date
        +Time start_time
        +Time end_time
        +Boolean is_booked
    }
    class Appointment {
        +String appointment_code
        +String status
        +Text patient_notes
        +Text doctor_notes
    }
    CustomUser "1" --> "*" SkinScan
    SkinScan "1" --> "1" PredictionResult
    CustomUser "1" --> "0..1" DoctorProfile
    DoctorProfile "1" --> "*" AppointmentSlot
    AppointmentSlot "1" --> "0..1" Appointment
```
