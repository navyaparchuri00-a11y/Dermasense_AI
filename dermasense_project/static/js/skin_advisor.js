/* DermaSense Skin Advisor
   - Runs fully in the browser: no login, nothing is stored or sent to the server.
   - Rule-based keyword matching across Indian languages (English, Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi, Gujarati).
   - Educational & non-sponsored OTC examples only. */
(function () {
  'use strict';

  const root = document.getElementById('sa-root');
  if (!root) return;

  const input = document.getElementById('sa-input');
  const out = document.getElementById('sa-result');
  const goBtn = document.getElementById('sa-go');
  const clearBtn = document.getElementById('sa-clear');
  const DOCTORS_URL = root.dataset.doctorsUrl || '/doctors/';
  const FACESCAN_URL = root.dataset.facescanUrl || '/scanner/face-scan/';

  let activeStyle = 'pharmacy';
  let activeBudget = 'all';
  let activeLang = 'en';
  let lastAnalysis = null;

  // ---------- UI Translations (7 Indian Languages) ----------
  const LANGS = {
    en: {
      name: 'English',
      estTitle: 'Your estimated skin type',
      estNote: 'This is an estimate from your description, not a medical test.',
      productsTitle: 'Suggested products & brands',
      routineTitle: 'Personalized AM / PM Routine',
      morning: 'Morning (AM)',
      night: 'Night (PM)',
      conflictTitle: 'Active-Ingredient Conflict Checker',
      conflictDesc: 'Already own serums or creams? Tick the active ingredients you want to combine to check if they are safe together:',
      budgetLabel: 'Budget:',
      types: { oily: 'Oily', dry: 'Dry', combination: 'Combination', normal: 'Normal / balanced', sensitive: 'Sensitive' },
      redFlagHead: 'See a doctor before using any creams:',
      pregHead: 'Pregnancy / breastfeeding note:',
    },
    te: {
      name: 'తెలుగు',
      estTitle: 'మీ అంచనా స్కిన్ టైప్',
      estNote: 'ఇది మీ వివరణ ఆధారంగా చేసిన అంచనా మాత్రమే, వైద్య పరీక్ష కాదు.',
      productsTitle: 'సూచించిన ప్రొడక్ట్స్ & బ్రాండ్లు',
      routineTitle: 'మీ కోసం AM / PM రొటీన్',
      morning: 'ఉదయం (AM)',
      night: 'రాత్రి (PM)',
      conflictTitle: 'యాక్టివ్ ఇంగ్రీడియంట్ కాన్ఫ్లిక్ట్ చెకర్',
      conflictDesc: 'మీ దగ్గర ఉన్న సీరమ్స్/క్రీమ్స్ కలిపి వాడొచ్చో లేదో ఇక్కడ టిక్ చేసి చెక్ చేయండి:',
      budgetLabel: 'బడ్జెట్:',
      types: { oily: 'జిడ్డు చర్మం (Oily)', dry: 'పొడి చర్మం (Dry)', combination: 'కాంబినేషన్ (Combination)', normal: 'నార్మల్ (Normal)', sensitive: 'సెన్సిటివ్ (Sensitive)' },
      redFlagHead: 'క్రీమ్స్ వాడే ముందు డాక్టర్‌ను కలవండి:',
      pregHead: 'గర్భధారణ / పాలిచ్చే తల్లులకు సూచన:',
    },
    hi: {
      name: 'हिन्दी',
      estTitle: 'आपकी अनुमानित स्किन टाइप',
      estNote: 'यह आपके विवरण के आधार पर एक अनुमान है, कोई मेडिकल टेस्ट नहीं।',
      productsTitle: 'सुझाए गए प्रोडक्ट्स और ब्रांड्स',
      routineTitle: 'आपका AM / PM रूटीन',
      morning: 'सुबह (AM)',
      night: 'रात (PM)',
      conflictTitle: 'इंग्रीडिएंट कॉन्फ्लिक्ट चेकर',
      conflictDesc: 'चेक करें कि आप जिन सीरम या क्रीम को साथ में इस्तेमाल करना चाहते हैं, वे सुरक्षित हैं या नहीं:',
      budgetLabel: 'बजट:',
      types: { oily: 'ऑयली / तैलीय', dry: 'ड्राई / रूखी', combination: 'कॉम्बिनेशन', normal: 'नॉर्मल', sensitive: 'सेंसिटिव' },
      redFlagHead: 'कोई भी क्रीम लगाने से पहले डॉक्टर को दिखाएं:',
      pregHead: 'गर्भावस्था / स्तनपान संबंधी सावधानी:',
    },
    ta: {
      name: 'தமிழ்',
      estTitle: 'உங்கள் கணிக்கப்பட்ட சரும வகை',
      estNote: 'இது உங்கள் விளக்கத்தின் அடிப்படையிலான கணிப்பு மட்டுமே, மருத்துவப் பரிசோதனை அல்ல.',
      productsTitle: 'பரிந்துரைக்கப்பட்ட தயாரிப்புகள் & பிராண்டுகள்',
      routineTitle: 'உங்களுக்கான AM / PM பராமரிப்பு',
      morning: 'காலை (AM)',
      night: 'இரவு (PM)',
      conflictTitle: 'பொருட்கள் பொருந்தும் தன்மை சரிபார்ப்பு',
      conflictDesc: 'நீங்கள் பயன்படுத்தும் சீரம்/கிரீம்களை ஒன்றாகப் பயன்படுத்தலாமா எனச் சரிபார்க்கவும்:',
      budgetLabel: 'பட்ஜெட்:',
      types: { oily: 'எண்ணெய் பசை (Oily)', dry: 'வறண்ட சருமம் (Dry)', combination: 'கலப்பு (Combination)', normal: 'சாதாரணம் (Normal)', sensitive: 'உணர்திறன் (Sensitive)' },
      redFlagHead: 'கிரீம்கள் பயன்படுத்தும் முன் மருத்துவரை அணுகவும்:',
      pregHead: 'கர்ப்பம் / தாய்ப்பால் குறிப்பு:',
    },
    kn: {
      name: 'ಕನ್ನಡ',
      estTitle: 'ನಿಮ್ಮ ಅಂದಾಜು ಚರ್ಮದ ಪ್ರಕಾರ',
      estNote: 'ಇದು ನಿಮ್ಮ ವಿವರಣೆಯ ಆಧಾರದ ಮೇಲಿನ ಅಂದಾಜು ಮಾತ್ರ, ವೈದ್ಯಕೀಯ ಪರೀಕ್ಷೆಯಲ್ಲ.',
      productsTitle: 'ಸೂಚಿಸಲಾದ ಉತ್ಪನ್ನಗಳು & ಬ್ರ್ಯಾಂಡ್‌ಗಳು',
      routineTitle: 'ನಿಮ್ಮ AM / PM ದಿನಚರಿ',
      morning: 'ಬೆಳಿಗ್ಗೆ (AM)',
      night: 'ರಾತ್ರಿ (PM)',
      conflictTitle: 'ಇಂಗ್ರಿಡಿಯಂಟ್ ಕಾನ್ಫ್ಲಿಕ್ಟ್ ಚೆಕರ್',
      conflictDesc: 'ನೀವು ಬಳಸುವ ಸೀರಮ್/ಕ್ರೀಮ್‌ಗಳನ್ನು ಒಟ್ಟಿಗೆ ಬಳಸಬಹುದೇ ಎಂದು ಪರಿಶೀಲಿಸಿ:',
      budgetLabel: 'ಬಜೆಟ್:',
      types: { oily: 'ಎಣ್ಣೆ ಚರ್ಮ (Oily)', dry: 'ಒಣ ಚರ್ಮ (Dry)', combination: 'ಕಾಂಬಿನೇಷನ್', normal: 'ಸಾಮಾನ್ಯ (Normal)', sensitive: 'ಸೆನ್ಸಿಟಿವ್' },
      redFlagHead: 'ಯಾವುದೇ ಕ್ರೀಮ್ ಬಳಸುವ ಮೊದಲು ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ:',
      pregHead: 'ಗರ್ಭಾವಸ್ಥೆ / ಹಾಲುಣಿಸುವ ಸೂಚನೆ:',
    },
    bn: {
      name: 'বাংলা',
      estTitle: 'আপনার আনুমানিক ত্বকের ধরন',
      estNote: 'এটি আপনার বর্ণনার ওপর ভিত্তি করে একটি অনুমান মাত্র, কোনো মেডিকেল পরীক্ষা নয়।',
      productsTitle: 'প্রস্তাবিত প্রোডাক্ট ও ব্র্যান্ড',
      routineTitle: 'আপনার AM / PM রুটিন',
      morning: 'সকাল (AM)',
      night: 'রাত (PM)',
      conflictTitle: 'ইনগ্রেডিয়েন্ট কনফ্লিক্ট চেকার',
      conflictDesc: 'আপনি যে সিরাম বা ক্রিম একসাথে ব্যবহার করতে চান তা নিরাপদ কিনা পরীক্ষা করুন:',
      budgetLabel: 'বাজেট:',
      types: { oily: 'তৈলাক্ত (Oily)', dry: 'শুষ্ক (Dry)', combination: 'কম্বিনেশন', normal: 'স্বাভাবিক (Normal)', sensitive: 'সংবেদনশীল (Sensitive)' },
      redFlagHead: 'কোনো ক্রিম ব্যবহারের আগে ডাক্তার দেখান:',
      pregHead: 'গর্ভাবস্থা / স্তন্যপান সতর্কতা:',
    },
    mr: {
      name: 'मराठी',
      estTitle: 'तुमचा अंदाजे त्वचेचा प्रकार',
      estNote: 'हा तुमच्या वर्णनावर आधारित अंदाज आहे, वैद्यकीय चाचणी नाही.',
      productsTitle: 'सुचवलेली उत्पादने व ब्रँड्स',
      routineTitle: 'तुमचे AM / PM रूटीन',
      morning: 'सकाळ (AM)',
      night: 'रात्र (PM)',
      conflictTitle: 'इन्ग्रेडियंट कॉन्फ्लिक्ट चेकर',
      conflictDesc: 'तुम्ही वापरत असलेले सिरम किंवा क्रीम एकत्र वापरणे सुरक्षित आहे का ते तपासा:',
      budgetLabel: 'बजेट:',
      types: { oily: 'तेलकट (Oily)', dry: 'कोरडी (Dry)', combination: 'कॉम्बिनेशन', normal: 'सामान्य (Normal)', sensitive: 'संवेदनशील (Sensitive)' },
      redFlagHead: 'कोणतीही क्रीम वापरण्यापूर्वी डॉक्टरांचा सल्ला घ्या:',
      pregHead: 'गर्भधारणा / स्तनपान सूचना:',
    },
  };

  // ---------- Pan-India Multi-Language Keyword Rules ----------
  const NEG = /\b(?:not|no|never|without|dont|don't|doesnt|doesn't|nahi|ledu|illai|illa)\s+(?:\w+\s+)?\w+/g;
  const count = (re, s) => (s.match(re) || []).length;

  const TYPE = {
    oily: /oily|greasy|shiny|sebum|jidd?u|జిడ్డు|teliy|chipchip|तैलीय|चिपचिपा|ennai|எண்ணெய்|enne|ಎಣ್ಣೆ|enna|എണ്ണ|teltele|তৈলাক্ত|telkat|तेलकट|તેલી/g,
    dry: /\bdry|flaky|flaking|tight|rough|peeling|scaly|podi|పొడి|rukha|sukha|रूखा|सूखा|varatchi|வறட்சி|ona\b|ಒಣ|varanda|വരണ്ട|shukno|শুষ্ক|koradi|कोरडी|સૂકી/g,
    combination: /combination|combo|t[- ]?zone|mixed skin/g,
  };
  const SENSITIVE = /sensitive|burning|stinging|allerg|irritat|reacts? easily|rash|jalan|जलन|manduta|మంట|erichal|எரிச்சல்/;
  const PREGNANCY = /pregnan|breastfeed|nursing|garbh|गर्भ/;
  const RED_FLAG = /bleed|not healing|non[- ]?healing|\bmole\b|growing|getting bigger|lump|\bpus\b|fever|swell|blister|spreading|cancer|melanoma|ulcer|khoon|रक्त|रसी|చీము/;

  const CONCERNS = {
    acne: {
      label: 'Acne / pimples',
      re: /acne|pimple|zit|breakout|break out|motimalu|మొటిమ|muhan?se|मुंहासे|दाने|paru\b|பரு|modave|ಮೊಡವೆ|mukhakkuru|മുഖക്കുരു|brono|ব্রণ|murum|मुरूम|khil|ખીલ/,
      card: {
        title: 'Acne gel / cream',
        actives: ['Salicylic acid 0.5–2%', 'Niacinamide 5%', 'Zinc PCA', 'Azelaic acid 10% (gentler option)'],
        tip: 'Thin layer on pimple-prone areas at night. Do not pick or squeeze. Deep, painful or scarring acne needs a dermatologist.',
        styles: {
          pharmacy: {
            brands: ['Aziderm 10% Gel', 'Sebogel (Salicylic + Nicotinamide)', 'Cipla Saslic DS', 'AcneStar Gel', 'Bioderma Sébium Global', 'La Roche-Posay Effaclar Duo+', 'Sebamed Clear Face Gel'],
            price: '₹180 – ₹1,450',
            timing: 'PM (alternate nights first)',
            usage: 'Apply a pea-sized thin layer on clean, dry pimple-prone zones at night. Follow with a light moisturizer.',
            caution: 'Do not layer with strong scrubs or other exfoliating acids on the same night.',
            q: 'Salicylic acid acne gel pharmacy India',
          },
          actives: {
            brands: ['Minimalist Salicylic Acid 2% Serum', 'The Ordinary Niacinamide 10% + Zinc 1%', 'The Derma Co 2% Salicylic Acid', 'Plum 2% Salicylic Acid', 'Deconstruct Clearing Serum', 'Paula’s Choice 2% BHA Liquid', 'Foxtale Acne Spot Corrector'],
            price: '₹399 – ₹1,150',
            timing: 'PM (2–4 nights/week)',
            usage: 'Use 2–3 drops after cleansing on dry skin. Follow with a non-comedogenic moisturizer.',
            caution: 'Start twice a week to avoid dryness or purging.',
            q: 'Salicylic acid 2% serum India',
          },
          kbeauty: {
            brands: ['COSRX BHA Blackhead Power Liquid', 'COSRX Acne Pimple Master Patch', 'Some By Mi AHA BHA PHA 30 Days Miracle Cream', 'Anua Heartleaf 77% Soothing Toner', 'SKIN1004 Tea-Trica Relief Ampoule', 'Axis-Y Spot The Difference Blemish Treatment'],
            price: '₹350 – ₹1,550',
            timing: 'PM + hydrocolloid patches anytime',
            usage: 'Stick hydrocolloid patches on active whiteheads; use BHA liquid 2–3 nights a week.',
            caution: 'Avoid over-exfoliating if skin feels tight or stings.',
            q: 'COSRX BHA acne care India',
          },
        },
      },
    },
    spots: {
      label: 'Dark spots / marks',
      re: /dark spot|pigment|marks|machalu|మచ్చ|melasma|uneven tone|scar|daag|dhabb?e|दाग|धब्बे|karumpulli|கரும்புள்ளி|kale\b|ಕಲೆ|karutha|দাগ|dagha|ડાઘા/,
      card: {
        title: 'Dark-spot serum / cream',
        actives: ['Niacinamide 5%', 'Vitamin C 10–15% (morning)', 'Alpha arbutin 2%', 'Azelaic acid 10%'],
        tip: 'Sunscreen every morning is essential, otherwise spots come back. Avoid unprescribed steroid or fairness creams.',
        styles: {
          pharmacy: {
            brands: ['Aziderm 10% / 20% Cream', 'Melaglow Rich Cream', 'Kozicare Skin Cream', 'Demelan Cream', 'Fixderma Skarfix-TX', 'Sesderma Azelac RU', 'Kojivit Ultra Gel'],
            price: '₹220 – ₹1,650',
            timing: 'PM (Azelaic/Kojic) or AM (Niacinamide)',
            usage: 'Apply a thin layer on dark marks after moisturizer or on dry skin. Always pair with SPF 50 in the morning.',
            caution: 'Avoid any OTC cream containing mometasone/hydroquinone unless prescribed by a dermatologist.',
            q: 'Aziderm dark spots cream India',
          },
          actives: {
            brands: ['Minimalist Alpha Arbutin 2%', 'The Ordinary Niacinamide 10% + Zinc 1%', 'Minimalist Tranexamic 3% Serum', 'The Derma Co 2% Kojic Acid', 'Deconstruct 10% Niacinamide + 2% Alpha Arbutin', 'Plum 10% Niacinamide', 'Dr. Sheth’s Kojic & Vitamin C'],
            price: '₹499 – ₹899',
            timing: 'AM (Vitamin C/Niacinamide) / PM (Alpha Arbutin)',
            usage: 'Apply 2–3 drops on damp or clean skin, then moisturize and wear SPF 50 every morning.',
            caution: 'Introduce one active at a time and patch-test first.',
            q: 'Alpha arbutin dark spots serum India',
          },
          kbeauty: {
            brands: ['Beauty of Joseon Glow Deep Serum (Rice + Alpha Arbutin)', 'Axis-Y Dark Spot Correcting Glow Serum', 'Klairs Freshly Juiced Vitamin Drop', 'Numbuzin No.5 Vitamin Concentrated Serum', 'COSRX Vitamin C 23 Serum', 'Goodal Green Tangerine Vita C Serum'],
            price: '₹950 – ₹1,750',
            timing: 'AM or PM',
            usage: 'Pat 2–3 drops onto pigmented areas before moisturizer. Follow with broad-spectrum sunscreen in daytime.',
            caution: 'Store Vitamin C serums away from direct sunlight.',
            q: 'Korean dark spot serum India',
          },
        },
      },
    },
    dull: {
      label: 'Dullness / tan',
      re: /dull|\btan\b|tanning|sunburn|sun burn|uneven|no glow|chamki|बेजान|kanti/,
      card: {
        title: 'Brightening serum / gel',
        actives: ['Vitamin C', 'Lactic acid 5% or glycolic acid 5–7% (2 nights/week)', 'Niacinamide'],
        tip: 'Start slowly, one new product at a time. Sunscreen is a must with exfoliating acids.',
        styles: {
          pharmacy: {
            brands: ['Glyco-6 Cream (6% Glycolic)', 'Cipla VC-15 Vitamin C', 'Ethiglo Face Wash', 'Glutone Face Wash', 'Fixderma C Enhance-25', 'Lacsoft 12% Lotion', 'Bioderma Pigmentbio C-Concentrate'],
            price: '₹210 – ₹1,450',
            timing: 'AM (Vitamin C) / PM 2x week (Glyco-6)',
            usage: 'Use Glyco-6 only 1–2 nights a week for tan/dullness, and wear SPF 50 every morning.',
            caution: 'Skip glycolic acid if your skin is sensitive, peeling, or sunburned.',
            q: 'Vitamin C glycolic cream tan removal India',
          },
          actives: {
            brands: ['Minimalist Vitamin C 10% + E + Ferulic', 'The Ordinary Glycolic Acid 7% Toning Solution', 'Plum 15% Vitamin C Glow Serum', 'Foxtale C For Yourself Vitamin C', 'The Derma Co 10% Vitamin C', 'Deconstruct 10% Vitamin C + Ferulic', 'Dot & Key 10% Vitamin C + E'],
            price: '₹499 – ₹1,250',
            timing: 'AM (Vitamin C) / PM 2x week (AHA)',
            usage: 'Apply Vitamin C every morning before sunscreen. Use AHA exfoliant at night only twice a week.',
            caution: 'Do not use AHAs and retinoids on the same night.',
            q: 'Vitamin C serum dullness tan India',
          },
          kbeauty: {
            brands: ['COSRX Galactomyces 95 Tone Balancing Essence', 'Beauty of Joseon Glow Serum (Propolis + Niacinamide)', 'Some By Mi Yuja Niacin Serum', 'Klairs Freshly Juiced Vitamin Drop', 'Isntree Chestnut AHA 8% Clear Essence', 'Tirtir Milk Skin Toner'],
            price: '₹950 – ₹1,650',
            timing: 'AM & PM',
            usage: 'Apply 2–3 drops after cleansing for gentle hydration and natural glow.',
            caution: 'Always pair brightening routines with daily sunscreen.',
            q: 'Korean brightening glow serum India',
          },
        },
      },
    },
    redness: {
      label: 'Redness',
      re: /redness|\bred\b|flushing|rosacea|ఎర్ర|laal|लाल|sivappu|சிவப்பு|kempu|ಕೆಂಪು/,
      card: {
        title: 'Soothing cream / gel',
        actives: ['Azelaic acid', 'Centella asiatica (cica)', 'Panthenol (vitamin B5)', 'Niacinamide up to 5%'],
        tip: 'Avoid scrubs, hot water and alcohol toners. Persistent cheek/nose redness may be rosacea: see a dermatologist.',
        styles: {
          pharmacy: {
            brands: ['Physiogel Hypoallergenic AI Cream', 'Bioderma Sensibio Defensive / AR', 'Venusia Max Cream', 'Cetaphil Redness Relieving Cream', 'Aziderm 10% Cream', 'La Roche-Posay Cicaplast Baume B5', 'Aveeno Calm + Restore'],
            price: '₹350 – ₹1,450',
            timing: 'AM & PM',
            usage: 'Apply soothing barrier cream on damp skin after lukewarm water wash.',
            caution: 'Avoid fragrance, physical scrubs, and steam on red skin.',
            q: 'Physiogel AI soothing barrier cream India',
          },
          actives: {
            brands: ['Minimalist Sepicalm 3% + Oat Moisturizer', 'The Ordinary Azelaic Acid Suspension 10%', 'Minimalist Vitamin B5 10%', 'Deconstruct Soothing Gel', 'Dr. Sheth’s Cica & Ceramide', 'Simple Water Boost Hydrating Gel'],
            price: '₹349 – ₹950',
            timing: 'AM & PM (soothing) / PM (Azelaic)',
            usage: 'Keep routine minimal: gentle cleanser, calming B5 moisturizer, and mineral sunscreen.',
            caution: 'Patch-test azelaic acid behind the ear first.',
            q: 'Azelaic acid calming serum India',
          },
          kbeauty: {
            brands: ['SKIN1004 Madagascar Centella Ampoule', 'COSRX Pure Fit Cica Cream', 'Purito Centella Unscented Serum', 'Anua Heartleaf 77% Soothing Toner', 'Etude SoonJung 2x Barrier Intensive Cream', 'Klairs Midnight Blue Calming Cream'],
            price: '₹950 – ₹1,650',
            timing: 'AM & PM',
            usage: 'Layer 2–3 drops of Centella ampoule under a calming cica cream.',
            caution: 'Choose fragrance-free / essential-oil-free versions for reactive skin.',
            q: 'Centella calming cream Korean India',
          },
        },
      },
    },
    pores: {
      label: 'Blackheads / pores',
      re: /blackhead|whitehead|open pore|large pore|pores|clogged|keel|romchidra/,
      card: {
        title: 'Pore-clearing gel / serum',
        actives: ['Salicylic acid 1–2%', 'Niacinamide 5–10%', 'Clay mask once a week'],
        tip: 'Do not squeeze blackheads. Use salicylic acid on alternate nights if your skin gets dry.',
        styles: {
          pharmacy: {
            brands: ['Cipla Saslic DS Foaming Wash', 'Sebogel (Salicylic + Nicotinamide)', 'Cipla Excela Moisturizer', 'Bioderma Sébium Pore Refiner', 'Ahaglow S Foaming Wash', 'Kaya Purifying Cleanser'],
            price: '₹220 – ₹1,350',
            timing: 'PM (alternate nights)',
            usage: 'Leave salicylic face wash on for 30–60 seconds on T-zone before rinsing, or dab Sebogel at night.',
            caution: 'Avoid harsh nose pore strips that irritate skin.',
            q: 'Salicylic acid pore clearing pharmacy India',
          },
          actives: {
            brands: ['Minimalist Salicylic Acid 2% Serum', 'Minimalist Niacinamide 5% / 10%', 'The Ordinary Salicylic Acid 2%', 'The Derma Co 10% Niacinamide', 'Plum 10% Niacinamide', 'Paula’s Choice 2% BHA', 'Dot & Key 10% Niacinamide'],
            price: '₹499 – ₹1,150',
            timing: 'PM (2–3x week)',
            usage: 'Apply on nose/T-zone at night; use Niacinamide 5% in the morning to help balance oil.',
            caution: 'Moisturize well so oil production does not rebound.',
            q: 'Salicylic acid niacinamide pores India',
          },
          kbeauty: {
            brands: ['COSRX BHA Blackhead Power Liquid', 'Innisfree Super Volcanic Pore Clay Mask', 'Anua Heartleaf Pore Control Cleansing Oil', 'SKIN1004 Poremizing Fresh Ampoule', 'Isntree Chestnut BHA 2% Clear Liquid', 'Some By Mi Super Matcha Pore Tightening Serum'],
            price: '₹850 – ₹1,550',
            timing: 'PM (BHA 2x/week, Clay 1x/week)',
            usage: 'Massage cleansing oil gently on dry skin, emulsify with water, rinse, then follow with water-based cleanser.',
            caution: 'Never use clay masks more than once or twice a week.',
            q: 'Korean blackhead pore care India',
          },
        },
      },
    },
    aging: {
      label: 'Fine lines',
      re: /wrinkle|fine line|aging|ageing|sagging|jhuriyan|झुर्रियां|surukku/,
      card: {
        title: 'Anti-aging night cream',
        actives: ['Retinol 0.1–0.3% (start 2 nights a week)', 'Peptides', 'Vitamin C (morning)'],
        tip: 'Retinol is not for pregnancy or breastfeeding. Always use sunscreen the next morning.',
        styles: {
          pharmacy: {
            brands: ['Yugard Under & Face Cream', 'Retiglow Cream', 'Olay Regenerist (Fragrance-Free)', 'Neutrogena Rapid Wrinkle Repair', 'Sesderma Reti Age', 'La Roche-Posay Retinol B3'],
            price: '₹450 – ₹1,850',
            timing: 'PM only (2 nights/week to start)',
            usage: 'Apply a pea-sized amount over moisturizer ("sandwich method") on dry skin at night.',
            caution: 'Avoid during pregnancy or breastfeeding. Mandatory SPF 50 next morning.',
            q: 'Retinol anti aging cream India',
          },
          actives: {
            brands: ['Minimalist Retinol 0.3% + Q10', 'The Ordinary Granactive Retinoid 2% Emulsion', 'Minimalist Multi-Peptide 10%', 'The Ordinary Buffet / Multi-Peptide + HA', 'The Derma Co 0.3% Retinol', 'Dot & Key Retinol + Ceramide', 'Loreal Paris Revitalift 1.5% HA'],
            price: '₹599 – ₹1,350',
            timing: 'PM (Retinol 2–3x/week) / AM (Peptides)',
            usage: 'Start retinol twice a week at night; use peptide serum on off-nights or mornings.',
            caution: 'Do not combine retinol with AHAs/BHAs in the same routine at first.',
            q: 'Minimalist The Ordinary retinol peptides India',
          },
          kbeauty: {
            brands: ['Beauty of Joseon Revive Eye Serum (Ginseng + Retinal)', 'COSRX The Retinol 0.1 Cream', 'COSRX 6 Peptide Skin Booster', 'Innisfree Retinol Cica Repair Ampoule', 'Laneige Perfect Renew Youth Retinol'],
            price: '₹1,050 – ₹1,950',
            timing: 'PM only',
            usage: 'Use a tiny pea-sized amount on dry skin at night, followed by a ceramide moisturizer.',
            caution: 'Avoid during pregnancy/nursing; wear SPF 50 daily.',
            q: 'Korean retinol peptide cream India',
          },
        },
      },
    },
    circles: {
      label: 'Dark circles',
      re: /dark circle|under[- ]?eye|kale ghere|काले घेरे/,
      card: {
        title: 'Under-eye cream / gel',
        actives: ['Caffeine', 'Vitamin K', 'Niacinamide', 'Hyaluronic acid'],
        tip: 'Sleep, hydration and sunscreen around the eyes matter as much as the cream. Dark circles can also be genetic.',
        styles: {
          pharmacy: {
            brands: ['Avarta Under Eye Cream', 'Eyebliss Under Eye Cream', 'Melalumin Under Eye Serum', 'Cetaphil Optimal Hydration Eye Serum', 'Fixderma Under Eye Cream', 'Bioderma Sensibio Eye'],
            price: '₹350 – ₹1,250',
            timing: 'AM & PM',
            usage: 'Gently tap a rice-grain amount along the orbital bone using your ring finger.',
            caution: 'Keep away from the lash line and avoid rubbing eyes.',
            q: 'Under eye cream pharmacy India',
          },
          actives: {
            brands: ['The Ordinary Caffeine Solution 5% + EGCG', 'Minimalist Vitamin K + Retinal 01%', 'MCaffeine Coffee Under Eye Cream', 'Pilgrim Retinol Under Eye Cream', 'Dot & Key Caffeine Eye Gel', 'Loreal Revitalift Eye Serum'],
            price: '₹399 – ₹899',
            timing: 'AM (Caffeine) / PM (Vitamin K)',
            usage: 'Apply 1 tiny drop under each eye and top with a gentle moisturizer.',
            caution: 'If under-eye skin stings, switch to plain ceramide moisturizer + sunscreen.',
            q: 'Caffeine vitamin K under eye serum India',
          },
          kbeauty: {
            brands: ['Beauty of Joseon Revive Eye Serum', 'COSRX Advanced Snail Peptide Eye Cream', 'Benton Fermentation Eye Cream', 'Innisfree Green Tea Seed Eye Cream', 'Haruharu Wonder Black Rice Eye Cream'],
            price: '₹1,050 – ₹1,750',
            timing: 'PM (Retinal) / AM & PM (Peptide)',
            usage: 'Dab gently around the under-eye area; apply sunscreen carefully in the morning.',
            caution: 'Patch-test first if eyes are sensitive.',
            q: 'Korean under eye cream India',
          },
        },
      },
    },
  };

  // Conditions that need a doctor first
  const SPECIAL = [
    {
      re: /ringworm|fungal|tinea|ring[- ]?shaped|circular patch|తామర|thamara|daad|dad\b|दाद|padarthamarai|படர்தாமரை/,
      title: 'Ring-shaped / fungal-looking patch',
      msg: 'This needs an antifungal chosen by a doctor or pharmacist. Do not apply steroid creams — they can make it worse. Keep the area dry and do not share towels.',
    },
    {
      re: /eczema|atopic|itchy|duradha|దురద|khujli|खुजली|arippu|அரிப்பு|turike|ತುರಿಕೆ|ചൊറിച്ചിൽ|chulkani|চুলকানি|khaj|खाज|khanjval/,
      title: 'Itchy / eczema-like skin',
      msg: 'Use a fragrance-free ceramide moisturizer 2–3 times a day and short lukewarm showers. Prescription creams, if needed, should come from a doctor.',
    },
    {
      re: /hair ?fall|hair loss|bald|alopecia|patchy hair|baal jhad|बाल झड़ना/,
      title: 'Hair loss / bald patches',
      msg: 'Hair loss has many causes (iron or thyroid issues, stress, fungal infection, autoimmune). A dermatologist can examine and test; creams alone will not solve it.',
    },
  ];

  // ---------- base routine by skin type ----------
  const BASE = {
    oily: {
      wash: {
        what: 'Gel / foaming face wash',
        actives: ['Salicylic acid 0.5–2%', 'Niacinamide', 'Zinc PCA'],
        styles: {
          pharmacy: { brands: ['Cetaphil Oily Skin Cleanser', 'Simple Refreshing Facial Wash', 'Cipla Saslic DS', 'Ahaglow Foaming Wash', 'Bioderma Sébium Gel Moussant', 'Sebamed Clear Face Foam', 'CeraVe Foaming Cleanser'], price: '₹250 – ₹990', timing: 'AM & PM', usage: 'Massage gently for 30 seconds and rinse with cool/lukewarm water.', caution: 'Do not wash more than twice a day.', q: 'Oily skin face wash pharmacy India' },
          actives: { brands: ['Minimalist Salicylic Acid + LHA 2% Cleanser', 'The Derma Co 1% Salicylic Gel Wash', 'Deconstruct Salicylic Wash', 'Plum Green Tea Pore Cleansing Wash', 'Dot & Key Cica + Salicylic Wash', 'Foxtale Daily Duet Cleanser'], price: '₹249 – ₹399', timing: 'AM or PM', usage: 'Use once or twice daily; follow with light moisturizer.', caution: 'Switch to a plain cleanser if skin feels tight.', q: 'Salicylic acid face wash India' },
          kbeauty: { brands: ['COSRX Low pH Good Morning Gel Cleanser', 'Etude SoonJung pH 6.5 Whip Cleanser', 'Anua Heartleaf Quercetinol Pore Foam', 'Innisfree Green Tea Amino Acid Foam', 'SKIN1004 Centella Ampoule Foam', 'Round Lab 1025 Dokdo Cleanser'], price: '₹750 – ₹1,250', timing: 'AM & PM', usage: 'Lather with water and cleanse gently without harsh scrubbing.', caution: 'Contains mild tea tree oil in COSRX Good Morning cleanser.', q: 'Korean oily skin cleanser India' },
        },
      },
      moist: {
        what: 'Oil-free gel moisturizer',
        actives: ['Hyaluronic acid', 'Niacinamide', 'Glycerin'],
        styles: {
          pharmacy: { brands: ['Cipla Excela Moisturizer', 'Acnemoist Cream', 'Acne-OC Moisturizer', 'Neutrogena Hydro Boost Water Gel', 'Sebamed Clear Face Care Gel', 'Re’equil Oil Free Moisturizer', 'Bioderma Sébium Hydra'], price: '₹350 – ₹1,050', timing: 'AM & PM', usage: 'Apply a coin-sized amount on damp skin after washing.', caution: 'Even oily skin needs moisturizer to protect the barrier.', q: 'Oil free moisturizer pharmacy India' },
          actives: { brands: ['Minimalist Vitamin B5 10% Moisturizer', 'Minimalist Sepicalm 3% + Oat', 'The Ordinary Natural Moisturizing Factors', 'Plum Green Tea Oil-Free Moisturizer', 'Dot & Key 72hr Hydrating Gel', 'Deconstruct Oil-Free Moisturizer', 'Dr. Sheth’s Haldi & Hyaluronic Gel'], price: '₹349 – ₹695', timing: 'AM & PM', usage: 'Apply evenly on slightly damp skin.', caution: 'Use a smaller amount in humid weather.', q: 'Oil free gel moisturizer India' },
          kbeauty: { brands: ['COSRX Oil-Free Ultra-Moisturizing Lotion', 'Isntree Hyaluronic Acid Aqua Gel Cream', 'Beauty of Joseon Red Bean Water Gel', 'Torriden DIVE-IN Soothing Cream', 'SKIN1004 Centella Soothing Cream', 'Innisfree Green Tea Seed Gel Cream'], price: '₹990 – ₹1,550', timing: 'AM & PM', usage: 'Spread a thin layer over face and neck.', caution: 'Store in a cool, dry place.', q: 'Korean gel moisturizer oily skin India' },
        },
      },
      sun: {
        what: 'Gel / fluid sunscreen, SPF 30–50, matte finish',
        actives: ['PA+++ / PA++++', 'Lightweight UV filters'],
        styles: {
          pharmacy: { brands: ['UV Doux Silicone Sunscreen Gel SPF 50', 'Acne-UV Gel SPF 50', 'La Shield Matte SPF 40 / 50', 'Bello Photostable Emulgel', 'Fixderma Shadow SPF 50+ Gel', 'Solasafe SPF 50+', 'Rivela Lite SPF 50'], price: '₹350 – ₹850', timing: 'Every morning (reapply 2–3 hrs outdoors)', usage: 'Use two-finger length across face and neck 15 minutes before sun.', caution: 'Wash off thoroughly with cleanser at night.', q: 'Matte sunscreen gel pharmacy India' },
          actives: { brands: ['Minimalist Light Fluid SPF 50', 'Re’equil Ultra Matte Dry Touch SPF 50', 'The Derma Co 1% Hyaluronic Aqua Gel', 'Deconstruct Gel Sunscreen SPF 55+', 'Aqualogica Glow+ / Radiance+ Dewy', 'Dot & Key Watermelon Cooling SPF 50', 'Dr. Sheth’s Ceramide & Vitamin C SPF 50'], price: '₹349 – ₹695', timing: 'Every morning', usage: 'Apply two-finger amount generously after moisturizer.', caution: 'Reapply after sweating or swimming.', q: 'Lightweight gel sunscreen SPF 50 India' },
          kbeauty: { brands: ['SKIN1004 Hyalu-Cica Water-Fit Sun Serum', 'Beauty of Joseon Matte Sun Stick / Aqua-Fresh', 'Isntree Hyaluronic Acid Watery Sun Gel', 'Round Lab Birch Juice Sun Cream', 'Tocobo Bio Watery Sun Cream', 'COSRX Aloe Soothing Sun Cream'], price: '₹950 – ₹1,550', timing: 'Every morning', usage: 'Two-finger length on face & neck; zero white cast.', caution: 'Stick formats are best for reapplication over base layers.', q: 'Korean sunscreen oily skin India' },
        },
      },
    },
    dry: {
      wash: {
        what: 'Creamy, soap-free hydrating cleanser',
        actives: ['Ceramides', 'Glycerin', 'Hyaluronic acid'],
        styles: {
          pharmacy: { brands: ['Cetaphil Gentle Skin Cleanser', 'Episoft Cleansing Lotion', 'Bioderma Sensibio Gel Moussant', 'CeraVe Hydrating Cleanser', 'Aveeno Calm + Restore Cleanser', 'Moiz Cleansing Lotion', 'CleanseMe Gentle Cleanser'], price: '₹280 – ₹950', timing: 'AM & PM (or water-only rinse in AM)', usage: 'Massage on damp skin and rinse with lukewarm water.', caution: 'Avoid hot water and foaming sulfates.', q: 'Hydrating gentle cleanser dry skin India' },
          actives: { brands: ['Minimalist Oat Extract 6% Gentle Cleanser', 'Simple Kind to Skin Moisturising Wash', 'Foxtale Daily Duet Hydrating Cleanser', 'Dot & Key Barrier Repair Hydrating Wash', 'Deconstruct Hydrating Amino Acid Wash', 'Plum Oat & Allantoin Cleanser'], price: '₹249 – ₹399', timing: 'AM & PM', usage: 'Cleanse gently for 20–30 seconds without stripping.', caution: 'Apply moisturizer immediately while skin is slightly damp.', q: 'Oat hydrating face wash India' },
          kbeauty: { brands: ['Round Lab 1025 Dokdo Cleanser', 'Isntree Yam Root Vegan Milk Cleanser', 'The Face Shop Rice Water Bright Foam', 'COSRX Low pH Niacinamide Micellar Cleansing Gel', 'Beauty of Joseon Green Plum Cleanser', 'Etude SoonJung 5.5 Foam Cleanser'], price: '₹790 – ₹1,450', timing: 'AM & PM', usage: 'Gentle hydrating cleanse that leaves skin soft.', caution: 'Double cleanse only if wearing heavy waterproof sunscreen.', q: 'Korean hydrating cleanser dry skin India' },
        },
      },
      moist: {
        what: 'Rich ceramide moisturizer / barrier cream',
        actives: ['Ceramides', 'Shea butter', 'Urea 5%', 'Glycerin'],
        styles: {
          pharmacy: { brands: ['Venusia Max Intensive Cream', 'Bioderma Atoderm Crème Ultra', 'CeraVe Moisturising Cream', 'Cetaphil DAM Daily Advance', 'Elovera / Oryza Cream', 'Physiogel Daily Moisture Cream', 'Aveeno Daily Moisturizing Cream'], price: '₹390 – ₹1,350', timing: 'AM & PM', usage: 'Apply generously on damp skin right after washing.', caution: 'Reapply on flaky patches whenever skin feels tight.', q: 'Ceramide moisturizer cream dry skin India' },
          actives: { brands: ['Minimalist Ceramide 0.3% + Madecassoside Cream', 'Re’equil Ceramide & Hyaluronic Acid Cream', 'Dot & Key Barrier Repair Cream', 'Foxtale Ceramide Supercream', 'Dr. Sheth’s Ceramide & Oat Cream', 'The Derma Co Ceramide + HA Intense Cream'], price: '₹395 – ₹599', timing: 'AM & PM', usage: 'Smooth over face and neck to lock in hydration.', caution: 'Great for repairing barrier after overuse of actives.', q: 'Ceramide hyaluronic cream India' },
          kbeauty: { brands: ['Illiyoon Ceramide Ato Concentrate Cream', 'Etude SoonJung 2x Barrier Intensive Cream', 'COSRX Hyaluronic Acid Intensive Cream', 'Laneige Water Bank Blue Hyaluronic Cream', 'Klairs Rich Moist Soothing Cream', 'Torriden SOLID-IN Ceramide Cream'], price: '₹1,050 – ₹1,950', timing: 'AM & PM', usage: 'Seal in serums with a rich ceramide layer.', caution: 'A little goes a long way in humid climates.', q: 'Korean ceramide barrier cream India' },
        },
      },
      sun: {
        what: 'Cream sunscreen, SPF 30–50, with moisturizing base',
        actives: ['PA+++ / PA++++', 'Hyaluronic acid or glycerin'],
        styles: {
          pharmacy: { brands: ['Blynds Emulgel SPF 40+', 'Episoft AC SPF 30 (Moisturizer + SPF)', 'Cetaphil Sun SPF 50+ Light Gel', 'Bioderma Photoderm Crème SPF 50+', 'Suncros Matte Lotion', 'Neutrogena Ultra Sheer Dry-Touch'], price: '₹390 – ₹1,250', timing: 'Every morning', usage: 'Apply two-finger length across face and neck.', caution: 'Reapply every 2–3 hours outdoors.', q: 'Moisturizing sunscreen dry skin India' },
          actives: { brands: ['Minimalist SPF 50 Multi-Vitamin Sunscreen', 'The Derma Co Ceramide + HA Sunscreen', 'Dot & Key Barrier Repair Sunscreen', 'Dr. Sheth’s Ceramide & Vitamin C Sunscreen', 'Foxtale Dewy Finish Sunscreen', 'Aqualogica Hydrate+ Dewy Sunscreen'], price: '₹399 – ₹599', timing: 'Every morning', usage: 'Apply as the final morning skincare step.', caution: 'Still use moisturizer underneath if skin is very dry.', q: 'Hydrating ceramide sunscreen SPF 50 India' },
          kbeauty: { brands: ['Beauty of Joseon Relief Sun: Rice + Probiotics SPF 50+', 'Round Lab Birch Juice Moisturizing Sun Cream', 'COSRX Aloe Soothing Sun Cream', 'SKIN1004 Hyalu-Cica Sun Serum', 'Isntree Hyaluronic Acid Watery Sun Gel'], price: '₹1,050 – ₹1,650', timing: 'Every morning', usage: 'Creamy, dewy finish with zero white cast.', caution: 'Reapply outdoors every 2–3 hours.', q: 'Beauty of Joseon Relief Sun India' },
        },
      },
    },
    combination: {
      wash: {
        what: 'Gentle gel face wash',
        actives: ['Mild surfactants', 'Niacinamide', 'Glycerin'],
        styles: {
          pharmacy: { brands: ['Simple Refreshing Facial Wash', 'Cetaphil Gentle Foaming Cleanser', 'Bioderma Sensibio Gel Moussant', 'CeraVe Foaming / Hydrating Cleanser', 'Neutrogena Deep Clean Foaming', 'Sebamed Clear Face Foam'], price: '₹325 – ₹950', timing: 'AM & PM', usage: 'Focus slightly more on the oily T-zone, rinse gently.', caution: 'Avoid drying soap bars.', q: 'Gentle gel face wash combination skin India' },
          actives: { brands: ['Minimalist Aquaporin Booster 5% Cleanser', 'Deconstruct Hydrating Amino Acid Wash', 'Plum Chamomile & White Tea Wash', 'Dot & Key Barrier Repair Wash', 'Foxtale Daily Duet Cleanser'], price: '₹249 – ₹399', timing: 'AM & PM', usage: 'Gentle daily cleanse that balances T-zone and cheeks.', caution: 'Pat dry with a clean towel instead of rubbing.', q: 'Hydrating gel cleanser India' },
          kbeauty: { brands: ['COSRX Low pH Good Morning Gel Cleanser', 'Round Lab 1025 Dokdo Cleanser', 'Beauty of Joseon Green Plum Refreshing Cleanser', 'Anua Heartleaf Pore Foam', 'Innisfree Blueberry Rebalancing 5.5 Cleanser'], price: '₹750 – ₹1,250', timing: 'AM & PM', usage: 'Work into a soft foam and rinse with lukewarm water.', caution: 'Do not over-wash during the day.', q: 'Korean gentle gel cleanser India' },
        },
      },
      moist: {
        what: 'Lightweight gel-cream moisturizer',
        actives: ['Hyaluronic acid', 'Niacinamide', 'Glycerin'],
        styles: {
          pharmacy: { brands: ['Cetaphil Moisturising Lotion', 'Neutrogena Hydro Boost Water Gel', 'Physiogel Daily Moisture Lotion', 'CeraVe Daily Moisturising Lotion', 'Bioderma Atoderm Gel-Crème', 'Simple Hydrating Light Moisturiser'], price: '₹350 – ₹1,150', timing: 'AM & PM', usage: 'Apply lightly on T-zone and slightly more on dry cheeks.', caution: 'Use morning and night.', q: 'Lightweight lotion gel moisturizer India' },
          actives: { brands: ['Minimalist Sepicalm 3% + Oat Moisturizer', 'Dot & Key 72hr Hydrating Gel', 'Plum Niacinamide + Rice Water Gel Cream', 'Deconstruct Brightening Moisturizer', 'Dr. Sheth’s Kesar & Kojic Gel Cream', 'The Ordinary Natural Moisturizing Factors'], price: '₹349 – ₹650', timing: 'AM & PM', usage: 'Apply on damp skin after cleansing.', caution: 'Adjust quantity seasonally (lighter in summer).', q: 'Gel cream moisturizer combination skin India' },
          kbeauty: { brands: ['COSRX Advanced Snail 92 All In One Cream', 'Torriden DIVE-IN Soothing Cream', 'Isntree Hyaluronic Acid Moist Cream', 'Beauty of Joseon Dynasty Cream', 'Laneige Water Bank Gel Cream', 'Etude SoonJung Hydro Barrier Cream'], price: '₹1,050 – ₹1,850', timing: 'AM & PM', usage: 'Balances hydration without feeling greasy.', caution: 'Patch-test snail mucin if you have dust-mite allergies.', q: 'Korean gel cream moisturizer India' },
        },
      },
      sun: {
        what: 'Fluid / gel-cream sunscreen, SPF 30–50',
        actives: ['PA+++ / PA++++', 'Non-comedogenic base'],
        styles: {
          pharmacy: { brands: ['Bello Photostable Emulgel SPF 55', 'UV Doux SPF 50', 'Fixderma Shadow SPF 50+ Gel', 'La Shield Fisico / Matte', 'Rivela Lite SPF 50', 'Bioderma Photoderm Aquafluide'], price: '₹350 – ₹1,150', timing: 'Every morning', usage: 'Two-finger rule over face and neck 15 minutes before sun.', caution: 'Reapply every 2–3 hours outdoors.', q: 'Fluid sunscreen SPF 50 combination skin India' },
          actives: { brands: ['Minimalist Light Fluid SPF 50', 'Deconstruct Gel Sunscreen SPF 55+', 'The Derma Co 1% Hyaluronic Aqua Gel', 'Dot & Key Vitamin C + E Super Bright SPF 50', 'Dr. Sheth’s Ceramide & Vitamin C', 'Aqualogica Radiance+ Dewy'], price: '₹349 – ₹599', timing: 'Every morning', usage: 'Lightweight fluid that settles cleanly on combo skin.', caution: 'Reapply after outdoor exposure.', q: 'Minimalist Light Fluid SPF 50 India' },
          kbeauty: { brands: ['SKIN1004 Hyalu-Cica Water-Fit Sun Serum', 'Beauty of Joseon Relief Sun Aqua-Fresh', 'Round Lab Birch Juice Sun Cream', 'Isntree Hyaluronic Acid Watery Sun Gel', 'Haruharu Wonder Black Rice Moisture Airyfit'], price: '₹1,100 – ₹1,650', timing: 'Every morning', usage: 'Feels like a light serum with broad-spectrum protection.', caution: 'Store away from heat.', q: 'Korean fluid sunscreen India' },
        },
      },
    },
    normal: {
      wash: {
        what: 'Mild, pH-balanced face wash',
        actives: ['Glycerin', 'Mild surfactants'],
        styles: {
          pharmacy: { brands: ['Simple Refreshing Facial Wash', 'Cetaphil Gentle Skin Cleanser', 'CeraVe Hydrating / Foaming Cleanser', 'Bioderma Sensibio Gel Moussant', 'Neutrogena Extra Gentle Cleanser'], price: '₹325 – ₹950', timing: 'AM & PM', usage: 'Gentle 30-second wash with lukewarm water.', caution: 'Stick to mild pH-balanced cleansers.', q: 'Mild pH balanced face wash India' },
          actives: { brands: ['Minimalist Aquaporin Booster Cleanser', 'Deconstruct Gentle Cleanser', 'Foxtale Daily Duet Cleanser', 'Dot & Key Barrier Repair Wash', 'Plum Oat & Allantoin Wash'], price: '₹249 – ₹399', timing: 'AM & PM', usage: 'Maintains hydration while removing sweat and sunscreen.', caution: 'Avoid harsh scrubs.', q: 'Gentle hydrating cleanser India' },
          kbeauty: { brands: ['Round Lab 1025 Dokdo Cleanser', 'COSRX Good Morning Gel Cleanser', 'Beauty of Joseon Green Plum Cleanser', 'The Face Shop Rice Water Bright'], price: '₹750 – ₹1,250', timing: 'AM & PM', usage: 'Daily gentle foaming wash.', caution: 'Follow with light moisturizer.', q: 'Round Lab Dokdo cleanser India' },
        },
      },
      moist: {
        what: 'Light lotion / gel moisturizer',
        actives: ['Hyaluronic acid', 'Glycerin', 'Ceramides'],
        styles: {
          pharmacy: { brands: ['Cetaphil Moisturising Lotion', 'Physiogel Daily Moisture Lotion', 'CeraVe Daily Moisturising Lotion', 'Simple Hydrating Light Moisturiser', 'Aveeno Daily Moisturising Lotion'], price: '₹350 – ₹990', timing: 'AM & PM', usage: 'Apply evenly after cleansing.', caution: 'Keep routine simple when skin is balanced.', q: 'Light daily moisturizer pharmacy India' },
          actives: { brands: ['The Ordinary Natural Moisturizing Factors + HA', 'Minimalist Vitamin B5 10%', 'Dot & Key 72hr Hydrating Gel', 'Re’equil Ceramide & HA Cream', 'Plum Rice Water & Niacinamide Gel'], price: '₹349 – ₹650', timing: 'AM & PM', usage: 'Apply a pea-sized layer morning and night.', caution: 'Hydrates without heaviness.', q: 'Daily moisturizer normal skin India' },
          kbeauty: { brands: ['COSRX Oil-Free Ultra-Moisturizing Lotion', 'Beauty of Joseon Dynasty Cream', 'Torriden DIVE-IN Soothing Cream', 'Laneige Water Bank Cream'], price: '₹1,100 – ₹1,850', timing: 'AM & PM', usage: 'Smooth onto skin after essence or serum.', caution: 'Use less in humid summer months.', q: 'Korean daily moisturizer India' },
        },
      },
      sun: {
        what: 'Sunscreen, SPF 30–50, broad spectrum',
        actives: ['PA+++ / PA++++'],
        styles: {
          pharmacy: { brands: ['Bello Photostable SPF 55', 'Fixderma Shadow SPF 50+', 'UV Doux SPF 50', 'La Shield SPF 40', 'Neutrogena Ultra Sheer SPF 50+'], price: '₹350 – ₹780', timing: 'Every morning', usage: 'Two-finger length over face and neck daily.', caution: 'Reapply outdoors every 2–3 hours.', q: 'Broad spectrum sunscreen SPF 50 India' },
          actives: { brands: ['Minimalist Light Fluid SPF 50', 'The Derma Co 1% Hyaluronic Sunscreen', 'Dr. Sheth’s Ceramide & Vitamin C', 'Dot & Key Watermelon Sunscreen', 'Aqualogica Glow+ Dewy Sunscreen'], price: '₹399 – ₹599', timing: 'Every morning', usage: 'Apply 15 minutes before sun exposure.', caution: 'Never skip sunscreen even indoors near windows.', q: 'Hyaluronic sunscreen SPF 50 India' },
          kbeauty: { brands: ['Beauty of Joseon Relief Sun SPF 50+', 'SKIN1004 Hyalu-Cica Sun Serum', 'Isntree Watery Sun Gel', 'Round Lab Birch Juice Sun Cream'], price: '₹1,150 – ₹1,650', timing: 'Every morning', usage: 'Lightweight, zero-cast everyday protection.', caution: 'Reapply if outdoors long hours.', q: 'Korean sunscreen SPF 50 India' },
        },
      },
    },
    sensitive: {
      wash: {
        what: 'Fragrance-free, soap-free mild cleanser',
        actives: ['Glycerin', 'Panthenol', 'Ceramides'],
        styles: {
          pharmacy: { brands: ['Cetaphil Gentle Skin Cleanser', 'Episoft Cleansing Lotion', 'Bioderma Sensibio Gel Moussant', 'CeraVe Hydrating Cleanser', 'Aveeno Calm + Restore Cleanser', 'CleanseMe Lotion'], price: '₹280 – ₹950', timing: 'PM (water rinse or gentle cleanse AM)', usage: 'Use lukewarm water only; pat dry gently.', caution: 'Avoid fragrance, menthol, and exfoliating acids in face wash.', q: 'Fragrance free cleanser sensitive skin India' },
          actives: { brands: ['Minimalist Oat Extract 6% Gentle Cleanser', 'Simple Kind to Skin Refreshing Wash', 'Deconstruct Hydrating Amino Acid Wash', 'Dot & Key Barrier Repair Wash'], price: '₹299 – ₹399', timing: 'AM & PM', usage: 'Zero fragrance and sulfate-free.', caution: 'Patch-test any new product on jawline first.', q: 'Oat gentle cleanser sensitive skin India' },
          kbeauty: { brands: ['Etude SoonJung pH 6.5 Whip Cleanser', 'COSRX Pure Fit Cica Cleanser', 'Round Lab 1025 Dokdo Cleanser', 'Purito From Green Deep Foaming Cleanser'], price: '₹850 – ₹1,250', timing: 'AM & PM', usage: 'Soft foam minimizes friction on reactive skin.', caution: 'Avoid essential oils if your skin stings easily.', q: 'SoonJung pH 6.5 whip cleanser India' },
        },
      },
      moist: {
        what: 'Fragrance-free barrier-repair cream',
        actives: ['Ceramides', 'Panthenol', 'Centella'],
        styles: {
          pharmacy: { brands: ['Physiogel Hypoallergenic AI Cream', 'Bioderma Sensibio Defensive', 'Venusia Max Cream', 'La Roche-Posay Cicaplast Baume B5', 'CeraVe Moisturising Cream', 'Aveeno Dermexa Emollient'], price: '₹450 – ₹1,350', timing: 'AM & PM', usage: 'Apply on slightly damp skin to calm redness and dryness.', caution: 'Keep your routine to 3 basic steps when skin is flared up.', q: 'Fragrance free barrier repair cream India' },
          actives: { brands: ['Minimalist Ceramide 0.3% + Madecassoside', 'Minimalist Sepicalm 3% + Oat', 'Re’equil Ceramide & Hyaluronic Acid', 'Dot & Key Barrier Repair Cream', 'Dr. Sheth’s Cica & Ceramide'], price: '₹349 – ₹599', timing: 'AM & PM', usage: 'Fragrance-free barrier support.', caution: 'Introduce only one new product per week.', q: 'Sepicalm ceramide cream sensitive skin India' },
          kbeauty: { brands: ['Etude SoonJung 2x Barrier Intensive Cream', 'Illiyoon Ceramide Ato Soothing Gel / Cream', 'COSRX Pure Fit Cica Cream', 'Klairs Midnight Blue Calming Cream', 'Purito Dermide Relief Barrier Moisturizer'], price: '₹1,100 – ₹1,750', timing: 'AM & PM', usage: 'Gentle panthenol + madecassoside barrier care.', caution: 'Avoid strong active serums until barrier is calm.', q: 'Korean barrier repair cream sensitive skin India' },
        },
      },
      sun: {
        what: 'Mineral / gentle sunscreen, SPF 30–50',
        actives: ['Zinc oxide', 'Titanium dioxide'],
        styles: {
          pharmacy: { brands: ['Suncros Matte Finish Soft SPF 50+ (100% Mineral)', 'La Shield Fisico Matte SPF 50+', 'Z-Block Zinc Oxide Gel', 'Cetaphil Sun Kids / Sensitive SPF 50+', 'Bioderma Photoderm Mineral'], price: '₹550 – ₹1,250', timing: 'Every morning', usage: 'Mineral UV filters sit gently on sensitive skin.', caution: 'Warm between fingers before pressing onto skin to reduce white cast.', q: 'Mineral zinc oxide sunscreen India' },
          actives: { brands: ['Re’equil Sheer Zinc Tinted Mineral SPF 50', 'Minimalist SPF 50 (Oat / Gentle)', 'The Derma Co 100% Mineral Zinc SPF 50', 'Dr. Sheth’s Mineral & Ceramide SPF 50'], price: '₹499 – ₹795', timing: 'Every morning', usage: 'Apply gently without rubbing hard.', caution: 'Tinted mineral versions help avoid white cast.', q: 'Mineral sunscreen sensitive skin India' },
          kbeauty: { brands: ['AXIS-Y Complete No-Stress Physical Sunscreen', 'SKIN1004 Madagascar Centella Air-Fit Suncream', 'Etude SoonJung Director’s Mineral Filter Sun Cream', 'Haruharu Wonder Black Rice Pure Mineral'], price: '₹1,150 – ₹1,650', timing: 'Every morning', usage: 'Mineral/cica formula designed for sensitive skin.', caution: 'Cleanse gently at night to remove mineral filters.', q: 'Korean mineral sunscreen sensitive skin India' },
        },
      },
    },
  };

  // ---------- Ingredient Conflict Rules ----------
  const ACTIVE_OPTIONS = [
    { id: 'vitc', label: 'Vitamin C' },
    { id: 'niacinamide', label: 'Niacinamide' },
    { id: 'bha', label: 'Salicylic Acid (BHA)' },
    { id: 'aha', label: 'Glycolic / Lactic Acid (AHA)' },
    { id: 'retinol', label: 'Retinol / Retinoid' },
    { id: 'bp', label: 'Benzoyl Peroxide' },
    { id: 'azelaic', label: 'Azelaic Acid' },
    { id: 'ha', label: 'Hyaluronic Acid / Ceramides' },
  ];

  const CONFLICT_RULES = [
    { pair: ['retinol', 'bha'], level: 'warning', msg: 'Retinol + Salicylic Acid (BHA): Do NOT layer on the same night — can cause peeling and barrier irritation. Use on alternate nights.' },
    { pair: ['retinol', 'aha'], level: 'warning', msg: 'Retinol + Glycolic/Lactic Acid (AHA): High risk of redness and over-exfoliation. Alternate nights instead.' },
    { pair: ['retinol', 'bp'], level: 'danger', msg: 'Retinol + Benzoyl Peroxide: Can deactivate standard retinol and severely dry out skin. Use Benzoyl Peroxide in AM and Retinol in PM (or alternate days).' },
    { pair: ['retinol', 'vitc'], level: 'info', msg: 'Retinol + Vitamin C: Best split by time of day — Vitamin C in the Morning (AM) and Retinol at Night (PM).' },
    { pair: ['bha', 'aha'], level: 'warning', msg: 'Salicylic Acid (BHA) + Glycolic/Lactic (AHA): Using two exfoliating acids together can damage your skin barrier. Pick one or alternate nights.' },
    { pair: ['vitc', 'bha'], level: 'info', msg: 'Vitamin C + BHA: Keep Vitamin C in the Morning and Salicylic Acid at Night to avoid stinging.' },
    { pair: ['vitc', 'aha'], level: 'info', msg: 'Vitamin C + AHA: Use Vitamin C in the Morning and AHA at Night (2x/week).' },
    { pair: ['bp', 'vitc'], level: 'warning', msg: 'Benzoyl Peroxide + Vitamin C: Benzoyl Peroxide can oxidize Vitamin C. Use them on separate days or wash off BP before Vitamin C.' },
  ];

  function evaluateSelectedConflicts(selectedIds) {
    if (selectedIds.length < 2) {
      return '<p class="muted" style="margin:.45rem 0 0; font-size:.86rem;">Tick any 2 or more actives above to check if they are safe together.</p>';
    }
    const set = new Set(selectedIds);
    const hits = CONFLICT_RULES.filter((r) => set.has(r.pair[0]) && set.has(r.pair[1]));
    if (!hits.length) {
      return '<div class="alert alert-success" style="margin:.55rem 0 0; padding:.6rem .8rem; font-size:.88rem;"><strong>Safe combination:</strong> These actives generally work well together. Still introduce one new product at a time!</div>';
    }
    return hits
      .map(
        (h) =>
          '<div class="alert alert-' +
          h.level +
          '" style="margin:.45rem 0 0; padding:.55rem .75rem; font-size:.86rem;">' +
          esc(h.msg) +
          '</div>'
      )
      .join('');
  }

  // ---------- helpers ----------
  const esc = (str) =>
    String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

  function parseMinPrice(priceStr) {
    const m = String(priceStr || '').replace(/,/g, '').match(/\d+/);
    return m ? Number(m[0]) : 0;
  }

  function matchesBudget(priceStr, budget) {
    if (!budget || budget === 'all') return true;
    const minP = parseMinPrice(priceStr);
    if (budget === 'under500') return minP > 0 && minP < 500;
    if (budget === '500to1000') return minP >= 500 && minP <= 1000;
    if (budget === 'above1000') return minP > 1000;
    return true;
  }

  function storeUrls(q) {
    const enc = encodeURIComponent(q);
    return [
      { label: 'Google', url: 'https://www.google.com/search?q=' + enc },
      { label: 'Nykaa', url: 'https://www.nykaa.com/search/result/?q=' + enc },
      { label: 'Tira', url: 'https://www.tirabeauty.com/products/?q=' + enc },
      { label: 'Amazon', url: 'https://www.amazon.in/s?k=' + enc },
      { label: 'Purplle', url: 'https://www.purplle.com/search?q=' + enc },
      { label: '1mg', url: 'https://www.1mg.com/search/all?name=' + enc },
    ];
  }

  function storeLinksRow(q) {
    const links = storeUrls(q)
      .map(
        (s) =>
          '<a class="btn btn-sm btn-outline" style="font-size:.76rem; padding:.2rem .5rem;" target="_blank" rel="noopener noreferrer" href="' +
          s.url +
          '">' +
          s.label +
          '</a>'
      )
      .join(' ');
    return (
      '<div style="margin-top:.65rem; padding-top:.55rem; border-top:1px solid #e2e8f0;">' +
      '<div class="muted" style="font-size:.78rem; margin-bottom:.35rem;">Check / buy online (optional):</div>' +
      '<div style="display:flex; flex-wrap:wrap; gap:.35rem;">' +
      links +
      '</div></div>'
    );
  }

  function ensureModal() {
    let modal = document.getElementById('saProductModal');
    if (modal) return modal;

    modal = document.createElement('div');
    modal.id = 'saProductModal';
    modal.style.cssText =
      'display:none; position:fixed; inset:0; background:rgba(15,23,42,.58); z-index:9999; align-items:center; justify-content:center; padding:1rem;';
    modal.innerHTML =
      '<div style="background:#fff; color:#0f172a; max-width:580px; width:100%; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 20px 50px rgba(0,0,0,.25); max-height:90vh; overflow-y:auto;">' +
      '  <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:1rem; margin-bottom:.65rem;">' +
      '    <div>' +
      '      <span id="saModalStyle" style="display:inline-block; font-size:.75rem; font-weight:700; padding:.18rem .55rem; border-radius:999px; background:#e6f4f1; color:#0f766e; margin-bottom:.35rem;"></span>' +
      '      <h3 id="saModalTitle" style="margin:0; font-size:1.15rem;"></h3>' +
      '    </div>' +
      '    <button type="button" id="saModalClose" class="btn btn-sm btn-outline" aria-label="Close">✕</button>' +
      '  </div>' +
      '  <p id="saModalWhat" class="muted" style="margin:0 0 .75rem;"></p>' +
      '  <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:.8rem .9rem; margin-bottom:.75rem;">' +
      '    <div style="margin-bottom:.55rem;"><strong>Popular Brand Options:</strong><div id="saModalBrands" style="display:flex; flex-wrap:wrap; gap:.35rem; margin-top:.4rem;"></div></div>' +
      '    <div style="display:flex; gap:1rem; flex-wrap:wrap; font-size:.9rem;">' +
      '      <span><strong>Approx. Price:</strong> <span id="saModalPrice"></span></span>' +
      '      <span><strong>When to use:</strong> <span id="saModalTiming"></span></span>' +
      '    </div>' +
      '  </div>' +
      '  <p style="margin:0 0 .5rem;"><strong>Key Actives:</strong> <span id="saModalActives"></span></p>' +
      '  <p style="margin:0 0 .5rem;"><strong>How to use:</strong> <span id="saModalUsage"></span></p>' +
      '  <p style="margin:0 0 .75rem; color:#9a3412; background:#fff7ed; padding:.55rem .7rem; border-radius:8px; font-size:.88rem;"><strong>Caution:</strong> <span id="saModalCaution"></span></p>' +
      '  <div id="saModalStores"></div>' +
      '  <p class="muted" style="margin:.75rem 0 0; font-size:.78rem;">Educational &amp; non-sponsored examples only. Always patch-test first and consult a dermatologist for persistent skin issues.</p>' +
      '</div>';

    document.body.appendChild(modal);
    modal.addEventListener('click', function (e) {
      if (e.target === modal || e.target.id === 'saModalClose') {
        modal.style.display = 'none';
      }
    });
    return modal;
  }

  function openProductModal(item) {
    const modal = ensureModal();
    const styleLabel =
      activeStyle === 'pharmacy'
        ? 'Indian Pharmacy'
        : activeStyle === 'actives'
        ? 'Active Serums & D2C Brands'
        : 'Korean (K-Beauty)';
    const st = item.styles[activeStyle] || item.styles.pharmacy;

    document.getElementById('saModalStyle').textContent = styleLabel;
    document.getElementById('saModalTitle').textContent = item.title;
    document.getElementById('saModalWhat').textContent = item.what || '';

    const brandsWrap = document.getElementById('saModalBrands');
    brandsWrap.innerHTML = st.brands
      .map(
        (b) =>
          '<span style="font-size:.82rem; background:#fff; border:1px solid #cbd5e1; border-radius:999px; padding:.2rem .6rem; color:#0f172a;">' +
          esc(b) +
          '</span>'
      )
      .join('');

    document.getElementById('saModalPrice').textContent = st.price;
    document.getElementById('saModalTiming').textContent = st.timing;
    document.getElementById('saModalActives').textContent = item.actives.join(', ');
    document.getElementById('saModalUsage').textContent = st.usage;
    document.getElementById('saModalCaution').textContent = st.caution;
    document.getElementById('saModalStores').innerHTML = storeLinksRow(st.q || item.title + ' India');
    modal.style.display = 'flex';
  }

  const productRegistry = [];

  function card(title, what, actives, tip, styles) {
    const st = (styles && (styles[activeStyle] || styles.pharmacy)) || {
      brands: ['Consult pharmacist / dermatologist'],
      price: 'Varies',
      timing: 'As directed',
      usage: tip || '',
      caution: 'Patch-test before regular use.',
      q: title + ' India',
    };
    if (!matchesBudget(st.price, activeBudget)) return '';

    const idx = productRegistry.length;
    productRegistry.push({ title, what, actives, tip, styles });

    const brandChips = st.brands.slice(0, 3).map(function (b) {
      return '<span style="display:inline-block;padding:.22rem .58rem;border-radius:999px;background:#f5f3ff;color:#5b21b6;border:1px solid #ede9fe;font-size:.76rem;font-weight:600;">' + esc(b.split('(')[0].trim()) + '</span>';
    }).join('');
    const moreChip = st.brands.length > 3
      ? '<span style="display:inline-block;padding:.22rem .55rem;border-radius:999px;background:#fdf2f8;color:#be185d;font-size:.76rem;font-weight:700;">+' + (st.brands.length - 3) + ' more</span>'
      : '';

    return (
      '<div class="card" style="margin:0; display:flex; flex-direction:column; justify-content:space-between; gap:.85rem; padding:1.25rem; border-radius:20px;">' +
      '<div>' +
      '<div style="display:flex;justify-content:space-between;align-items:center;gap:.5rem;margin-bottom:.55rem;flex-wrap:wrap;">' +
      '<span style="font-size:.73rem;font-weight:700;padding:.22rem .65rem;border-radius:999px;background:#f0fdfa;color:#0f766e;">' + esc(st.timing) + '</span>' +
      '<span style="font-size:.76rem;font-weight:700;padding:.22rem .65rem;border-radius:999px;background:#f5f3ff;color:#6d28d9;">' + esc(st.price) + '</span>' +
      '</div>' +
      '<h4 class="card-title" style="margin:0 0 .25rem; font-size:1.05rem;">' + esc(title) + '</h4>' +
      (what ? '<p class="muted" style="margin:0 0 .65rem; font-size:.86rem;">' + esc(what) + '</p>' : '') +
      '<div style="display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:.65rem;">' + brandChips + moreChip + '</div>' +
      '<p style="margin:0; font-size:.81rem; color:#5b5675;"><strong>Key actives:</strong> ' + esc(actives.slice(0, 3).join(' &bull; ')) + '</p>' +
      '</div>' +
      '<button type="button" class="btn btn-sm btn-outline sa-detail-btn" data-idx="' + idx + '" style="width:100%;">View All ' + st.brands.length + ' Brands &amp; Buy &rarr;</button>' +
      '</div>'
    );
  }

  function alertBox(kind, html) {
    return '<div class="alert alert-' + kind + '" style="margin-bottom:1rem;">' + html + '</div>';
  }

  // ---------- analysis ----------
  function analyse(raw) {
    const original = raw.toLowerCase();
    const t = original.replace(NEG, ' ');

    const s = {
      oily: count(TYPE.oily, t),
      dry: count(TYPE.dry, t),
      combination: count(TYPE.combination, t),
    };
    let type = null;
    if (/normal skin|neither oily nor dry|balanced skin/.test(original) && !s.oily && !s.dry && !s.combination) {
      type = 'normal';
    } else if (s.combination > 0 || (s.oily > 0 && s.dry > 0)) {
      type = 'combination';
    } else if (s.oily > 0) {
      type = 'oily';
    } else if (s.dry > 0) {
      type = 'dry';
    }

    const sensitive = SENSITIVE.test(t);
    const pregnancy = PREGNANCY.test(original);
    const redFlag = RED_FLAG.test(original);

    const concerns = [];
    for (const k in CONCERNS) {
      if (CONCERNS[k].re.test(t)) concerns.push(k);
    }
    const specials = SPECIAL.filter((sp) => sp.re.test(original));

    return { type, sensitive, pregnancy, redFlag, concerns, specials };
  }

  function buildRoutineSteps(res) {
    const c = new Set(res.concerns);
    const am = ['Gentle face wash'];
    const pm = ['Gentle face wash'];

    if (c.has('dull') || c.has('spots')) {
      am.push('Vitamin C / Niacinamide serum (brightening & antioxidant)');
    } else if (c.has('redness')) {
      am.push('Centella / Panthenol soothing serum');
    } else if (c.has('circles')) {
      am.push('Caffeine under-eye gel (optional)');
    }

    am.push('Moisturizer (light gel or ceramide cream)');
    am.push('Broad-spectrum Sunscreen SPF 30–50 (reapply every 2–3 hrs outdoors)');

    const nightActives = [];
    if (c.has('acne') || c.has('pores')) nightActives.push('Salicylic acid / Azelaic acid (2–4 nights/week)');
    if (c.has('spots') && !c.has('acne')) nightActives.push('Alpha arbutin / Azelaic acid');
    if (c.has('dull')) nightActives.push('Glycolic / Lactic acid (1–2 nights/week only)');
    if (c.has('aging') && !res.pregnancy) nightActives.push('Retinol 0.1–0.3% (2–3 nights/week, NOT on acid nights)');
    if (c.has('redness') && !nightActives.length) nightActives.push('Azelaic acid 10% or Centella barrier serum');

    if (nightActives.length) {
      pm.push(nightActives.join(' — alternate nights: '));
    }
    pm.push('Barrier-repair moisturizer');

    const warnings = [];
    if ((c.has('acne') || c.has('pores')) && c.has('dull')) {
      warnings.push('Do not layer Salicylic Acid (BHA) and Glycolic/Lactic Acid (AHA) on the same night — alternate nights.');
    }
    if (c.has('aging') && !res.pregnancy && (c.has('acne') || c.has('pores') || c.has('dull'))) {
      warnings.push('Never use Retinol on the same night as Salicylic or Glycolic/Lactic acid. Alternate nights and moisturize well.');
    }
    if (res.sensitive) {
      warnings.push('Because your skin is sensitive, introduce only ONE active product every 7–10 days after a patch test.');
    }

    return { am, pm, warnings };
  }

  function render(res) {
    lastAnalysis = res;
    productRegistry.length = 0;
    const L = LANGS[activeLang] || LANGS.en;

    if (!res.type && !res.sensitive && !res.concerns.length && !res.specials.length && !res.redFlag) {
      out.innerHTML = alertBox(
        'warning',
        'I could not spot your skin type or concern yet. You can type in English, Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi, or Gujarati (e.g., <strong>oily</strong>, <strong>dry</strong>, <strong>jiddu</strong>, <strong>muhase</strong>, <strong>dark spots</strong>) — or tap the quick buttons above.'
      );
      return;
    }

    let html = '';

    // Language Switcher Bar
    html += '<div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.5rem; margin-bottom:.85rem; padding:.55rem .75rem; background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px;">';
    html += '<span class="muted" style="font-size:.84rem; font-weight:600;">Language / भाषा / భాష:</span>';
    html += '<div style="display:flex; flex-wrap:wrap; gap:.35rem;">';
    Object.entries(LANGS).forEach(([code, obj]) => {
      const cls = activeLang === code ? 'btn btn-sm' : 'btn btn-sm btn-outline';
      html += '<button type="button" class="' + cls + ' sa-lang-tab" data-lang="' + code + '" style="font-size:.78rem; padding:.22rem .55rem;">' + obj.name + '</button>';
    });
    html += '</div></div>';

    if (res.redFlag) {
      html += alertBox(
        'danger',
        '<strong>' + esc(L.redFlagHead) + '</strong> you mentioned a sign that should be checked in person (bleeding, pus, a changing mole, swelling, fever or a non-healing sore). ' +
          '<a href="' + DOCTORS_URL + '">Find a dermatologist &rarr;</a>'
      );
    }
    if (res.pregnancy) {
      html += alertBox(
        'warning',
        '<strong>' + esc(L.pregHead) + '</strong> avoid retinol / retinoids and strong exfoliating acids. Stick to gentle cleanser, ceramides and sunscreen, and check any treatment with your doctor.'
      );
    }

    for (const sp of res.specials) {
      html += alertBox('info', '<strong>' + sp.title + ':</strong> ' + sp.msg);
    }

    const typeKey = res.sensitive && !res.type ? 'sensitive' : res.type || 'normal';
    const typeTitle = L.types[typeKey] || LANGS.en.types[typeKey];

    html += '<div class="card" style="margin-bottom:1rem;">';
    html += '<h3 class="card-title" style="margin-top:0;">' + esc(L.estTitle) + '</h3>';
    html += '<p style="margin:.25rem 0 .6rem;"><span class="badge badge-info" style="font-size:1rem; padding:.35rem .8rem;">' + esc(typeTitle) + '</span>';
    if (res.sensitive && res.type) {
      html += ' <span class="badge badge-warning" style="font-size:.9rem; padding:.3rem .65rem;">+ ' + esc(L.types.sensitive) + '</span>';
    }
    for (const k of res.concerns) {
      html += ' <span class="badge" style="font-size:.85rem; padding:.25rem .6rem; background:#f1f5f9; color:#334155;">' + CONCERNS[k].label + '</span>';
    }
    html += '</p>';
    html += '<p class="muted" style="margin:0; font-size:.88rem;">' + esc(L.estNote) + '</p>';
    html += '</div>';

    // Style tabs + Budget filter bar
    const tabStyle = (key) => (activeStyle === key ? 'btn btn-sm' : 'btn btn-sm btn-outline');
    const budgetStyle = (key) => (activeBudget === key ? 'btn btn-sm' : 'btn btn-sm btn-outline');

    html += '<div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.6rem; margin-bottom:.5rem;">';
    html += '<h3 style="margin:0;">' + esc(L.productsTitle) + '</h3>';
    html += '<div style="display:flex; flex-wrap:wrap; gap:.4rem;">';
    html += '<button type="button" class="' + tabStyle('pharmacy') + ' sa-style-tab" data-style="pharmacy">Indian Pharmacy</button>';
    html += '<button type="button" class="' + tabStyle('actives') + ' sa-style-tab" data-style="actives">Active Serums &amp; D2C</button>';
    html += '<button type="button" class="' + tabStyle('kbeauty') + ' sa-style-tab" data-style="kbeauty">Korean (K-Beauty)</button>';
    html += '</div></div>';

    html += '<div style="display:flex; flex-wrap:wrap; align-items:center; gap:.4rem; margin-bottom:.85rem;">';
    html += '<span class="muted" style="font-size:.85rem; font-weight:600; margin-right:.2rem;">' + esc(L.budgetLabel) + '</span>';
    html += '<button type="button" class="' + budgetStyle('all') + ' sa-budget-tab" data-budget="all">All Prices</button>';
    html += '<button type="button" class="' + budgetStyle('under500') + ' sa-budget-tab" data-budget="under500">Under ₹500</button>';
    html += '<button type="button" class="' + budgetStyle('500to1000') + ' sa-budget-tab" data-budget="500to1000">₹500 – ₹1,000</button>';
    html += '<button type="button" class="' + budgetStyle('above1000') + ' sa-budget-tab" data-budget="above1000">₹1,000+</button>';
    html += '</div>';

    const base = BASE[typeKey];
    const cards = [
      card('1. Face wash', base.wash.what, base.wash.actives, '', base.wash.styles),
      card('2. Moisturizer', base.moist.what, base.moist.actives, 'Use morning and night, even for oily skin.', base.moist.styles),
      card('3. Sunscreen (daily)', base.sun.what, base.sun.actives, 'Apply every morning and reapply every 2–3 hours outdoors.', base.sun.styles),
    ];

    for (const k of res.concerns) {
      if (k === 'aging' && res.pregnancy) continue;
      const c = CONCERNS[k].card;
      cards.push(card(c.title, '', c.actives, c.tip, c.styles));
    }

    const visibleCards = cards.filter(Boolean);
    if (visibleCards.length) {
      html += '<div class="grid grid-3" style="gap:1rem; margin-bottom:1rem;">' + visibleCards.join('') + '</div>';
    } else {
      html += alertBox(
        'info',
        'No products match this style + budget filter. Click <strong>All Prices</strong> or try another style tab.'
      );
    }

    // Smart AM/PM Routine + Auto Warnings
    const routine = buildRoutineSteps(res);
    html += '<div class="card" style="margin-bottom:1rem;">';
    html += '<h3 class="card-title" style="margin-top:0;">' + esc(L.routineTitle) + '</h3>';
    if (routine.warnings.length) {
      html += '<div class="alert alert-warning" style="margin-bottom:.8rem; font-size:.88rem;"><strong>Active Safety Tip:</strong><ul style="margin:.3rem 0 0; padding-left:1.1rem;">';
      routine.warnings.forEach((w) => {
        html += '<li>' + esc(w) + '</li>';
      });
      html += '</ul></div>';
    }
    html += '<div class="grid grid-2" style="gap:1rem;">';
    html += '<div><strong>' + esc(L.morning) + '</strong><ol style="margin:.4rem 0 0; padding-left:1.2rem;">' + routine.am.map((s) => '<li>' + esc(s) + '</li>').join('') + '</ol></div>';
    html += '<div><strong>' + esc(L.night) + '</strong><ol style="margin:.4rem 0 0; padding-left:1.2rem;">' + routine.pm.map((s) => '<li>' + esc(s) + '</li>').join('') + '</ol></div>';
    html += '</div></div>';

    // Interactive Ingredient Conflict Checker
    html += '<div class="card" style="margin-bottom:1rem;">';
    html += '<h3 class="card-title" style="margin-top:0;">' + esc(L.conflictTitle) + '</h3>';
    html += '<p class="muted" style="margin:0 0 .6rem; font-size:.88rem;">' + esc(L.conflictDesc) + '</p>';
    html += '<div style="display:flex; flex-wrap:wrap; gap:.45rem;">';
    ACTIVE_OPTIONS.forEach((opt) => {
      html +=
        '<label style="display:inline-flex; align-items:center; gap:.35rem; padding:.3rem .65rem; border:1px solid #cbd5e1; border-radius:999px; font-size:.84rem; cursor:pointer; background:#f8fafc;">' +
        '<input type="checkbox" class="sa-conflict-chk" value="' + opt.id + '"> ' +
        esc(opt.label) +
        '</label>';
    });
    html += '</div>';
    html += '<div id="saConflictOut">' + evaluateSelectedConflicts([]) + '</div>';
    html += '</div>';

    html += '<p class="muted" style="font-size:.85rem;">Educational &amp; non-sponsored OTC examples only. Want a camera face check? Try the <a href="' + FACESCAN_URL + '">Face Scan</a>. For persistent skin issues, <a href="' + DOCTORS_URL + '">book a dermatologist</a>.</p>';

    out.innerHTML = html;

    out.querySelectorAll('.sa-lang-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        activeLang = btn.dataset.lang || 'en';
        render(lastAnalysis);
      });
    });

    out.querySelectorAll('.sa-style-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        activeStyle = btn.dataset.style || 'pharmacy';
        render(lastAnalysis);
      });
    });

    out.querySelectorAll('.sa-budget-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        activeBudget = btn.dataset.budget || 'all';
        render(lastAnalysis);
      });
    });

    out.querySelectorAll('.sa-detail-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const item = productRegistry[Number(btn.dataset.idx)];
        if (item) openProductModal(item);
      });
    });

    const conflictOut = document.getElementById('saConflictOut');
    out.querySelectorAll('.sa-conflict-chk').forEach((chk) => {
      chk.addEventListener('change', () => {
        const selected = Array.from(out.querySelectorAll('.sa-conflict-chk:checked')).map((el) => el.value);
        conflictOut.innerHTML = evaluateSelectedConflicts(selected);
      });
    });
  }

  function run() {
    const val = (input.value || '').trim();
    if (!val) {
      out.innerHTML = alertBox('warning', 'Please describe your skin first, or tap the quick buttons above.');
      return;
    }
    render(analyse(val));
  }

  if (goBtn) goBtn.addEventListener('click', run);
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      input.value = '';
      out.innerHTML = '';
      input.focus();
    });
  }
  if (input) {
    input.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') run();
    });
  }
  document.querySelectorAll('[data-add]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const word = btn.dataset.add;
      if (!word) return;
      input.value = input.value.trim() ? input.value.trim() + ', ' + word : word;
      input.focus();
    });
  });
})();