"""Educational skin-health recommendations for all supported CNN classes.

Strictly educational: never claims definitive diagnosis and never prescribes
medications or dosages.
"""

PRODUCT_DISCLAIMER = (
    "Product & Medical Disclaimer: The skincare product categories listed above are general, "
    "non-prescription over-the-counter (OTC) examples for educational awareness only—not medical "
    "prescriptions or personalized treatment plans. Always patch-test new products on a small area, "
    "avoid applying cosmetics to open/bleeding skin, and consult a qualified dermatologist before starting "
    "any new skincare product."
)

RECOMMENDATIONS_DB: dict[str, dict] = {
    "Acne_Vulgaris": {
        "title": "Acne Vulgaris",
        "overview": (
            "Acne vulgaris is a common inflammatory skin condition involving hair follicles and oil glands, "
            "often appearing on the face, chest, shoulders, or upper back."
        ),
        "common_symptoms": [
            "Blackheads and whiteheads (comedones)",
            "Small red tender bumps (papules) or pus-filled spots (pustules)",
            "Deeper nodules or cysts in more pronounced cases",
        ],
        "general_skincare": [
            "Wash affected areas gently twice daily with a mild, non-comedogenic cleanser.",
            "Choose oil-free, fragrance-free moisturizers and sunscreens labeled non-comedogenic.",
            "Avoid harsh scrubbing, alcohol-heavy toners, or layering too many active products.",
        ],
        "basic_precautions": [
            "Do not squeeze, pop, or pick blemishes—this increases scarring and infection risk.",
            "Keep pillowcases, phone screens, and towels clean.",
        ],
        "suggested_products": [
            "Gentle Non-Comedogenic Gel Cleanser (pH-balanced, sulfate-free, or mild 1–2% salicylic acid wash)",
            "Lightweight Oil-Free Moisturizer (with niacinamide or ceramides, labeled non-comedogenic)",
            "Matte Broad-Spectrum Sunscreen (SPF 30+, oil-free / non-comedogenic)",
        ],
        "when_to_consult_dermatologist": (
            "Consult a dermatologist if acne is painful, cystic, leaving dark marks or scars, "
            "spreading rapidly, or not improving with gentle over-the-counter skincare."
        ),
    },
    "Actinic_solar_Damage(Actinic_Keratosis)": {
        "title": "Actinic Solar Damage (Actinic Keratosis)",
        "overview": (
            "Actinic keratosis is a rough, scaly patch caused by long-term cumulative ultraviolet (UV) sun exposure, "
            "commonly seen on sun-exposed areas like the scalp, face, ears, forearms, and hands."
        ),
        "common_symptoms": [
            "Rough, dry, sandpaper-like patch that may be easier to feel than see",
            "Flat or slightly raised scaly spot in pink, red, tan, or skin tone",
            "Occasional itching, tenderness, or crusting",
        ],
        "general_skincare": [
            "Protect exposed skin daily with broad-spectrum sunscreen (SPF 30+) and gentle moisturizers.",
            "Cleanse gently without abrasive exfoliants over rough patches.",
        ],
        "basic_precautions": [
            "Limit peak midday UV exposure (10 AM – 4 PM) and wear wide-brimmed hats and UPF clothing.",
            "Do not scrape or pick off scaly crusts.",
        ],
        "suggested_products": [
            "Broad-Spectrum Mineral Sunscreen (SPF 30–50+ with zinc oxide or titanium dioxide)",
            "Fragrance-Free Gentle Cream Cleanser (non-abrasive, soap-free)",
            "Plain Ceramide Barrier Moisturizer (to soothe surrounding dry, sun-exposed skin)",
        ],
        "when_to_consult_dermatologist": (
            "Schedule a dermatologist evaluation promptly—actinic keratoses can occasionally progress "
            "to squamous cell skin cancer if untreated, especially if a spot thickens, bleeds, or grows rapidly."
        ),
    },
    "Alopecia_Areata": {
        "title": "Alopecia Areata",
        "overview": (
            "Alopecia areata is an autoimmune hair-loss condition where the immune system targets hair follicles, "
            "typically causing smooth, well-defined round or oval patches of hair shedding."
        ),
        "common_symptoms": [
            "Sudden smooth, coin-sized bald patches on the scalp, beard, or eyebrows",
            "Short 'exclamation-mark' hairs around patch edges",
            "Mild tingling or fingernail pitting in some individuals",
        ],
        "general_skincare": [
            "Use mild, gentle shampoos and protect exposed scalp skin from sunburn.",
            "Keep scalp moisturized and avoid harsh chemical dyes or tight hairstyles.",
        ],
        "basic_precautions": [
            "Avoid pulling, tight braiding, or high-heat styling on fragile hair.",
            "Track patch size over time with consistent photos to share with a doctor.",
        ],
        "suggested_products": [
            "Mild Sulfate-Free, Fragrance-Free Shampoo (gentle scalp cleansing without harsh detergents)",
            "Lightweight Soothing Scalp Moisturizer (non-irritating aloe or panthenol lotion)",
            "Broad-Spectrum SPF 30+ Sunscreen (for exposed scalp areas when outdoors)",
        ],
        "when_to_consult_dermatologist": (
            "Consult a dermatologist early for accurate scalp evaluation, especially if patches are expanding, "
            "multiple areas are affected, or hair loss involves eyebrows or eyelashes."
        ),
    },
    "Basal_Cell_Carcinoma": {
        "title": "Basal Cell Carcinoma (High-Priority Educational Alert)",
        "overview": (
            "Basal cell carcinoma is a common form of skin cancer arising from basal cells in the outer skin layer, "
            "most often linked to chronic sun exposure on the head, neck, or upper trunk."
        ),
        "common_symptoms": [
            "Pearly, waxy, or translucent bump with visible tiny blood vessels",
            "Sore that bleeds, crusts over, heals briefly, and repeatedly returns",
            "Flat, firm scar-like pale or reddish patch with raised rolled borders",
        ],
        "general_skincare": [
            "Keep the area clean and protected from trauma and UV light until examined by a specialist.",
            "Do not apply caustic creams, herbal pastes, or abrasive treatments.",
        ],
        "basic_precautions": [
            "Avoid picking or scratching bleeding or crusted lesions.",
            "Practice strict daily sun protection across all exposed skin.",
        ],
        "suggested_products": [
            "Broad-Spectrum Mineral Sunscreen (SPF 50+ for surrounding healthy, sun-exposed skin)",
            "Ultra-Gentle Fragrance-Free Wash (non-irritating cleansing around intact skin)",
            "Note: Do not use OTC creams or home remedies to treat a suspected lesion—see a dermatologist",
        ],
        "when_to_consult_dermatologist": (
            "Seek prompt in-person dermatologist evaluation for any non-healing sore, pearly bump, or bleeding patch. "
            "Only a clinician performing dermoscopy or biopsy can rule out or confirm skin cancer."
        ),
    },
    "Eczema": {
        "title": "Eczema (Dermatitis)",
        "overview": (
            "Eczema refers to a group of inflammatory skin conditions characterized by a weakened skin barrier, "
            "leading to dry, itchy, red, or scaly patches."
        ),
        "common_symptoms": [
            "Dry, sensitive, itchy skin patches",
            "Redness, mild swelling, scaling, or small fluid bumps during flare-ups",
            "Thickened leathery skin if scratched repeatedly",
        ],
        "general_skincare": [
            "Moisturize generously with fragrance-free barrier creams or ointments right after lukewarm showers.",
            "Use gentle, soap-free, fragrance-free cleansers instead of hot water and harsh soaps.",
        ],
        "basic_precautions": [
            "Identify and avoid personal triggers such as wool fabrics, fragranced detergents, or dry air.",
            "Keep nails trimmed to reduce skin injury from scratching.",
        ],
        "suggested_products": [
            "Soap-Free Creamy Hydrating Cleanser (fragrance-free, pH-balanced for sensitive skin)",
            "Thick Ceramide & Colloidal Oatmeal Barrier Cream or Plain Petrolatum Ointment",
            "Fragrance-Free Mineral Sunscreen (SPF 30+, zinc oxide / titanium dioxide)",
        ],
        "when_to_consult_dermatologist": (
            "See a dermatologist if itching disrupts sleep, home moisturizing does not calm flares, "
            "or you notice yellow crusting, oozing, warmth, or fever (signs of secondary infection)."
        ),
    },
    "Malignant_Melanoma": {
        "title": "Malignant Melanoma (Urgent Specialist Alert)",
        "overview": (
            "Melanoma is a serious skin cancer developing from pigment-producing melanocytes. "
            "Early detection and professional clinical assessment are critical."
        ),
        "common_symptoms": [
            "ABCDE warning signs: Asymmetry, irregular Borders, multiple Colors, Diameter > 6 mm, Evolving size/shape",
            "New dark or multi-toned spot, or an existing mole that changes appearance",
            "Itching, oozing, crusting, or bleeding in a pigmented lesion",
        ],
        "general_skincare": [
            "Leave the spot undisturbed—avoid shaving over, scratching, or applying home remedies.",
            "Shield skin from intense sunlight with protective clothing and broad-spectrum SPF 30+.",
        ],
        "basic_precautions": [
            "Never rely on an AI score to rule out melanoma, even if confidence is low or moderate.",
            "Document any recent changes in size, color, or shape to tell your doctor.",
        ],
        "suggested_products": [
            "Broad-Spectrum SPF 50+ Sunscreen (for daily UV protection on surrounding skin)",
            "UPF 50+ Sun-Protective Clothing & Wide-Brimmed Hat",
            "Note: Never apply OTC bleaching creams or home pastes to a changing dark spot—seek urgent medical exam",
        ],
        "when_to_consult_dermatologist": (
            "Book an urgent appointment with a verified dermatologist for full-body skin examination "
            "and dermoscopy whenever a pigmented lesion shows ABCDE changes or looks different from other moles."
        ),
    },
    "Psoriasis": {
        "title": "Psoriasis",
        "overview": (
            "Psoriasis is a chronic immune-mediated condition causing skin cells to build up faster than normal, "
            "commonly forming raised plaques on elbows, knees, scalp, and lower back."
        ),
        "common_symptoms": [
            "Well-defined raised red or darkened plaques covered with silvery-white scales",
            "Dryness, cracking, itching, or mild soreness",
            "Nail pitting or joint stiffness in some cases",
        ],
        "general_skincare": [
            "Keep skin hydrated with thick, fragrance-free emollients after brief lukewarm baths.",
            "Wash gently without scrubbing scales off forcibly.",
        ],
        "basic_precautions": [
            "Avoid skin trauma (scrapes, sunburns) which can trigger new plaques.",
            "Manage stress and avoid harsh fragranced skin products.",
        ],
        "suggested_products": [
            "Thick Fragrance-Free Emollient Cream (ceramides, glycerin, or petrolatum-based)",
            "Gentle Soap-Free Body Wash (for dry, sensitive skin without fragrances)",
            "Mild Fragrance-Free Scalp Cleanser (to gently soften scalp flakes without harsh scrubbing)",
        ],
        "when_to_consult_dermatologist": (
            "Consult a dermatologist for tailored long-term management, especially if plaques cover large areas, "
            "affect nails or skin folds, or occur alongside joint pain or swelling."
        ),
    },
    "Rosacea": {
        "title": "Rosacea",
        "overview": (
            "Rosacea is a chronic facial skin condition marked by flushing, persistent central facial redness, "
            "visible tiny blood vessels, and sometimes small inflammatory bumps."
        ),
        "common_symptoms": [
            "Frequent blushing or persistent redness across cheeks, nose, chin, or forehead",
            "Small visible blood vessels or acne-like bumps without blackheads",
            "Stinging, burning, or sensitive facial skin; occasionally dry or irritated eyes",
        ],
        "general_skincare": [
            "Use ultra-gentle, fragrance-free cleansers and lukewarm water.",
            "Apply mineral-based broad-spectrum sunscreen daily to protect sensitive skin.",
        ],
        "basic_precautions": [
            "Note and moderate common flushing triggers such as hot beverages, spicy foods, alcohol, and heat.",
            "Avoid harsh scrubs, menthol, camphor, or strong exfoliating acids.",
        ],
        "suggested_products": [
            "Ultra-Gentle Non-Foaming Facial Cleanser (fragrance-free, alcohol-free)",
            "Soothing Barrier Moisturizer (with ceramides or panthenol for redness-prone skin)",
            "Mineral Broad-Spectrum Sunscreen (SPF 30+, zinc oxide / titanium dioxide)",
        ],
        "when_to_consult_dermatologist": (
            "See a dermatologist for personalized care, particularly if flushing worsens, bumps persist, "
            "skin thickens around the nose, or eyes feel gritty, red, or watery."
        ),
    },
    "Seborrheic_Keratosis": {
        "title": "Seborrheic Keratosis",
        "overview": (
            "Seborrheic keratosis is a common, benign (non-cancerous) skin growth that often appears with aging, "
            "frequently described as having a waxy, scaly, or 'stuck-on' surface."
        ),
        "common_symptoms": [
            "Tan, brown, or black raised or flat growth with a waxy or warty texture",
            "Sharp borders with a 'pasted-on' appearance",
            "Occasional mild itching or snagging on clothing",
        ],
        "general_skincare": [
            "Cleanse normally and keep surrounding skin moisturized.",
            "Wear soft, non-rubbing clothing if a growth sits along a belt line or collar.",
        ],
        "basic_precautions": [
            "Do not scratch, pick, or attempt to cut off a growth at home.",
            "Because some pigmented spots can visually resemble melanoma, have new dark growths checked clinically.",
        ],
        "suggested_products": [
            "Mild pH-Balanced Daily Cleanser (non-abrasive, gentle on raised skin)",
            "Simple Fragrance-Free Hydrating Lotion (to prevent dryness/snagging around the area)",
            "Daily Broad-Spectrum Sunscreen (SPF 30+ for general skin protection)",
        ],
        "when_to_consult_dermatologist": (
            "Consult a dermatologist if a growth bleeds, becomes inflamed, grows quickly, changes color, "
            "or if you are unsure whether a dark spot is benign."
        ),
    },
    "Tinea_Corporis": {
        "title": "Tinea Corporis (Fungal Skin Ringworm)",
        "overview": (
            "Tinea corporis is a superficial fungal skin infection—not caused by a worm—that commonly forms "
            "ring-shaped, scaly patches with a more active raised border."
        ),
        "common_symptoms": [
            "Circular or oval red/darkened patch with a scaly, raised outer edge and clearer center",
            "Itching and gradual outward expansion of the ring",
            "Single or multiple patches on trunk, arms, or legs",
        ],
        "general_skincare": [
            "Keep the area clean and thoroughly dry after bathing, as fungi thrive in dampness.",
            "Wear loose, breathable cotton clothing over affected areas.",
        ],
        "basic_precautions": [
            "Avoid sharing towels, clothing, bedsheets, or sports gear to prevent spread.",
            "Wash hands after touching the rash; check pets for patchy fur loss if applicable.",
        ],
        "suggested_products": [
            "Mild Soap-Free Daily Cleanser (wash gently and pat completely dry with a clean towel)",
            "Loose Breathable Cotton Clothing (helps reduce trapped sweat and moisture)",
            "Note: Avoid applying random OTC steroid creams on ring-like rashes—consult a doctor for targeted care",
        ],
        "when_to_consult_dermatologist": (
            "Consult a doctor if the rash spreads, involves the scalp or nails, does not improve, "
            "or becomes swollen, warm, or pus-filled. Avoid using random steroid creams on undiagnosed rashes."
        ),
    },
}

NON_DISEASE_CLASSES_DB: dict[str, dict] = {
    "Normal_Skin": {
        "title": "Normal / Healthy Skin (No Lesion Detected)",
        "overview": (
            "No prominent lesion pattern was detected among the supported skin conditions. "
            "Maintaining a consistent gentle routine helps protect your skin barrier."
        ),
        "common_symptoms": [
            "Even skin tone without active lesions, scaling, or raised plaques",
            "Minimal redness or irritation",
        ],
        "general_skincare": [
            "Cleanse once or twice daily with a mild, pH-balanced cleanser.",
            "Apply a simple fragrance-free moisturizer and daily broad-spectrum SPF 30+ sunscreen.",
        ],
        "basic_precautions": [
            "Avoid over-exfoliating or layering too many strong active acids unnecessarily.",
            "Reapply sunscreen outdoors and stay hydrated.",
        ],
        "suggested_products": [
            "Gentle pH-Balanced Glycerin Gel Cleanser",
            "Ceramide + Hyaluronic Acid Lightweight Moisturizer",
            "Broad-Spectrum SPF 30–50+ Sunscreen",
        ],
        "when_to_consult_dermatologist": (
            "Consult a dermatologist if you notice any new changing mole, persistent rash, or unexplained itching."
        ),
    },
    "Other_NotSkin": {
        "title": "Non-Skin / Out-of-Scope Image",
        "overview": (
            "The uploaded image appears to be non-skin, background, or out-of-scope for dermatological lesion screening."
        ),
        "common_symptoms": [
            "Background objects, clothing, wide-angle portraits, or blurry frames",
        ],
        "general_skincare": [
            "For accurate skin screening, retake a sharp close-up photo of only the affected skin area.",
        ],
        "basic_precautions": [
            "Use even front lighting and avoid shadows, hair, or background clutter in the frame.",
        ],
        "suggested_products": [
            "Use the public Face Scan or Skin Advisor page for general daily skincare guidance.",
        ],
        "when_to_consult_dermatologist": (
            "If you have a visible skin concern, consult a qualified dermatologist for an in-person exam."
        ),
    },
}


def get_recommendation_for_class(class_name: str | None) -> dict | None:
    """Return educational guidance dict for a supported class, or None if not found."""
    if not class_name:
        return None
    data = RECOMMENDATIONS_DB.get(class_name) or NON_DISEASE_CLASSES_DB.get(class_name)
    if data is None:
        return None
    return {**data, "product_disclaimer": PRODUCT_DISCLAIMER}


def list_all_recommendations() -> list[dict]:
    """Return ordered list of all 10 supported condition cards with raw keys."""
    return [
        {"raw_key": key, **val, "product_disclaimer": PRODUCT_DISCLAIMER}
        for key, val in RECOMMENDATIONS_DB.items()
    ]