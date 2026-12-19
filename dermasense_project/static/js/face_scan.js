document.addEventListener("DOMContentLoaded", function () {
  const faceStatusPill = document.getElementById("faceStatusPill");
  const faceVideo = document.getElementById("faceVideo");
  const capturedPreview = document.getElementById("capturedPreview");
  const faceOverlayCanvas = document.getElementById("faceOverlayCanvas");
  const captureCanvas = document.getElementById("captureCanvas");
  const startCamBtn = document.getElementById("startCamBtn");
  const uploadFaceBtn = document.getElementById("uploadFaceBtn");
  const uploadFaceInput = document.getElementById("uploadFaceInput");
  const captureScanBtn = document.getElementById("captureScanBtn");
  const retakeScanBtn = document.getElementById("retakeScanBtn");
  const stopCamBtn = document.getElementById("stopCamBtn");

  const scanPlaceholder = document.getElementById("scanPlaceholder");
  const scanResultsBox = document.getElementById("scanResultsBox");
  const fsScoreText = document.getElementById("fsScoreText");
  const fsIntensityBars = document.getElementById("fsIntensityBars");
  const fsRingsGrid = document.getElementById("fsRingsGrid");
  const fsRadarChart = document.getElementById("fsRadarChart");
  const resLighting = document.getElementById("resLighting");
  const resSharpness = document.getElementById("resSharpness");
  const resAcneMarks = document.getElementById("resAcneMarks");
  const resSpotsTexture = document.getElementById("resSpotsTexture");
  const resObservationsList = document.getElementById("resObservationsList");

  let stream = null;
  let detectTimer = null;
  let animFrameId = null;

  function getCookie(name) {
    const v = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
    return v ? v.pop() : "";
  }

  function setStatus(text, tone) {
    if (!faceStatusPill) return;
    faceStatusPill.textContent = text;
    faceStatusPill.className = "fs-status-pill" + (tone === "ready" ? " ready" : tone === "warn" ? " warn" : "");
  }

  function stopAnim() {
    if (animFrameId) {
      cancelAnimationFrame(animFrameId);
      animFrameId = null;
    }
  }

  function stopStream() {
    if (detectTimer) {
      clearInterval(detectTimer);
      detectTimer = null;
    }
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    if (faceVideo) faceVideo.srcObject = null;
  }

  function getCoverTransform(cw, ch, iw, ih) {
    const scale = Math.max(cw / Math.max(1, iw), ch / Math.max(1, ih));
    return { scale, ox: (cw - iw * scale) / 2, oy: (ch - ih * scale) / 2 };
  }

  function drawCornerBrackets(ctx, x, y, w, h, color) {
    const len = Math.max(16, Math.min(w, h) * 0.14);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(x, y + len); ctx.lineTo(x, y); ctx.lineTo(x + len, y);
    ctx.moveTo(x + w - len, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w, y + len);
    ctx.moveTo(x, y + h - len); ctx.lineTo(x, y + h); ctx.lineTo(x + len, y + h);
    ctx.moveTo(x + w - len, y + h); ctx.lineTo(x + w, y + h); ctx.lineTo(x + w, y + h - len);
    ctx.stroke();
  }

  function drawMeshAndZones(ctx, x, y, w, h, spots, tInfo, skinScore, progress) {
    ctx.save();
    ctx.globalAlpha = 0.28 * progress;
    ctx.fillStyle = "#c084fc";
    ctx.beginPath();
    ctx.ellipse(x + w * 0.28, y + h * 0.58, w * 0.15, h * 0.10, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.ellipse(x + w * 0.72, y + h * 0.58, w * 0.15, h * 0.10, 0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.save();
    ctx.beginPath();
    ctx.ellipse(x + w * 0.5, y + h * 0.5, w * 0.44, h * 0.48, 0, 0, Math.PI * 2);
    ctx.clip();

    ctx.strokeStyle = `rgba(255, 255, 255, ${(0.55 * progress).toFixed(2)})`;
    ctx.lineWidth = 1;
    const cols = 8;
    const rows = 10;
    const pts = [];
    for (let r = 0; r <= rows; r++) {
      const rowPts = [];
      const ny = r / rows;
      for (let c = 0; c <= cols; c++) {
        const nx = c / cols;
        const curveX = (nx - 0.5) * (1 - 0.18 * Math.pow(ny - 0.45, 2));
        const px = x + w * (0.5 + curveX * 0.92);
        const py = y + h * (0.04 + ny * 0.92 + 0.04 * Math.sin(nx * Math.PI));
        rowPts.push({ x: px, y: py });
      }
      pts.push(rowPts);
    }

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const p1 = pts[r][c], p2 = pts[r][c + 1], p3 = pts[r + 1][c], p4 = pts[r + 1][c + 1];
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.lineTo(p4.x, p4.y); ctx.lineTo(p3.x, p3.y);
        ctx.closePath();
        ctx.stroke();
      }
    }
    ctx.restore();

    drawCornerBrackets(ctx, x - 6, y - 6, w + 12, h + 12, "rgba(255,255,255,0.9)");

    if (progress > 0.7 && Array.isArray(spots)) {
      spots.forEach((sp) => {
        const sx = tInfo.ox + sp.x * tInfo.scale;
        const sy = tInfo.oy + sp.y * tInfo.scale;
        ctx.beginPath();
        ctx.arc(sx, sy, 6.5, 0, Math.PI * 2);
        ctx.fillStyle = sp.type === "red" ? "rgba(16, 185, 129, 0.28)" : "rgba(56, 189, 248, 0.28)";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(sx, sy, 2.5, 0, Math.PI * 2);
        ctx.fillStyle = sp.type === "red" ? "#10b981" : "#1e293b";
        ctx.fill();
      });
    }

    if (progress > 0.85 && skinScore) {
      const cx = x + w * 0.5;
      const cy = Math.min(ctx.canvas.height - 34, y + h + 32);
      const r = 22;
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, r + 5, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(15, 23, 42, 0.78)";
      ctx.fill();
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(255,255,255,0.22)";
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + (Math.PI * 2 * skinScore) / 100);
      ctx.strokeStyle = "#34d399";
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 12px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(skinScore + "%", cx, cy);
      ctx.restore();
    }
  }

  function runScanAnimation(data) {
    if (!faceOverlayCanvas) return;
    stopAnim();
    const cw = faceOverlayCanvas.width = faceOverlayCanvas.clientWidth || 560;
    const ch = faceOverlayCanvas.height = faceOverlayCanvas.clientHeight || 420;
    const ctx = faceOverlayCanvas.getContext("2d");

    const fb = data.face_box || { x: 140, y: 60, w: 260, h: 300, img_w: 560, img_h: 420 };
    const tInfo = getCoverTransform(cw, ch, fb.img_w || cw, fb.img_h || ch);
    const fx = tInfo.ox + fb.x * tInfo.scale;
    const fy = tInfo.oy + fb.y * tInfo.scale;
    const fw = fb.w * tInfo.scale;
    const fh = fb.h * tInfo.scale;
    const start = performance.now();
    const duration = 1400;

    function step(now) {
      const p = Math.min(1, (now - start) / duration);
      ctx.clearRect(0, 0, cw, ch);
      drawMeshAndZones(ctx, fx, fy, fw, fh, data.spots || [], tInfo, data.metrics?.skin_score || 88, p);

      if (p < 1) {
        const scanY = fy + fh * p;
        const grad = ctx.createLinearGradient(fx, scanY - 12, fx, scanY + 12);
        grad.addColorStop(0, "rgba(52, 211, 153, 0)");
        grad.addColorStop(0.5, "rgba(52, 211, 153, 0.95)");
        grad.addColorStop(1, "rgba(52, 211, 153, 0)");
        ctx.fillStyle = grad;
        ctx.fillRect(fx - 10, scanY - 8, fw + 20, 16);
        animFrameId = requestAnimationFrame(step);
      }
    }
    animFrameId = requestAnimationFrame(step);
  }

  function renderRings(metrics) {
    if (!fsRingsGrid) return;
    fsRingsGrid.innerHTML = metrics
      .map((m) => {
        const val = Math.max(0, Math.min(100, Number(m.value) || 0));
        const r = 25, c = 2 * Math.PI * r, off = c - (val / 100) * c;
        return `
          <div class="fs-ring-card">
            <div class="fs-ring-svg-wrap">
              <svg viewBox="0 0 62 62">
                <circle cx="31" cy="31" r="${r}" fill="none" stroke="#ede9fe" stroke-width="6"></circle>
                <circle cx="31" cy="31" r="${r}" fill="none" stroke="${m.color}" stroke-width="6"
                  stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}" stroke-linecap="round"></circle>
              </svg>
              <div class="fs-ring-num">${val}%</div>
            </div>
            <div class="fs-ring-label">${m.label}</div>
            <div class="fs-ring-sub">${m.sub}</div>
          </div>`;
      })
      .join("");
  }

  function renderRadar(axes) {
    if (!fsRadarChart) return;
    const cx = 130, cy = 120, maxR = 76;
    const n = axes.length;
    const angle = (i) => -Math.PI / 2 + (i * 2 * Math.PI) / n;

    let gridSvg = "";
    [0.33, 0.66, 1].forEach((s) => {
      const pts = axes.map((_, i) => `${(cx + Math.cos(angle(i)) * maxR * s).toFixed(1)},${(cy + Math.sin(angle(i)) * maxR * s).toFixed(1)}`).join(" ");
      gridSvg += `<polygon points="${pts}" fill="none" stroke="#ddd6fe" stroke-width="1"></polygon>`;
    });

    const dataPts = axes.map((a, i) => {
      const r = (Math.max(15, Math.min(100, a.val)) / 100) * maxR;
      return `${(cx + Math.cos(angle(i)) * r).toFixed(1)},${(cy + Math.sin(angle(i)) * r).toFixed(1)}`;
    }).join(" ");

    const labelsSvg = axes.map((a, i) => {
      const lx = cx + Math.cos(angle(i)) * (maxR + 22);
      const ly = cy + Math.sin(angle(i)) * (maxR + 18);
      return `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" font-size="10" font-weight="700" fill="#4c1d95">${a.label}</text>`;
    }).join("");

    fsRadarChart.innerHTML = `
      ${gridSvg}
      <polygon points="${dataPts}" fill="rgba(124, 58, 237, 0.24)" stroke="#7c3aed" stroke-width="2"></polygon>
      ${labelsSvg}`;
  }

  function renderIntensityBars(m) {
    if (!fsIntensityBars) return;
    const bars = [
      { label: "Melasma / Tone", val: m.melasma_pct, color: "#f97316" },
      { label: "UV / Sun Stress", val: m.uv_damage_pct, color: "#eab308" },
      { label: "Dark Spots", val: m.dark_spots_pct, color: "#06b6d4" },
      { label: "Blemish Load", val: m.acne_pct, color: "#10b981" },
    ];
    fsIntensityBars.innerHTML = bars.map((b) => `
      <div style="display:flex;align-items:center;gap:0.5rem;font-size:0.74rem;">
        <span style="width:95px;font-weight:700;color:#475569;">${b.label}</span>
        <div style="flex:1;height:7px;background:#e2e8f0;border-radius:99px;overflow:hidden;">
          <div style="width:${b.val}%;height:100%;background:${b.color};border-radius:99px;"></div>
        </div>
        <span style="width:32px;text-align:right;font-weight:800;color:#1e1b2e;">${b.val}%</span>
      </div>`).join("");
  }

  async function analyzeDataUrl(dataUrl) {
    setStatus("Scanning facial mesh...", "");
    try {
      const res = await fetch("/scanner/face-scan/analyze/", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
        body: JSON.stringify({ image_data: dataUrl, mode: "analyze" }),
      });
      const data = await res.json();
      if (!data.ok || !data.face_detected) {
        setStatus(data.message || data.error || "No clear face detected — try better lighting", "warn");
        return;
      }

      setStatus("AI Face Mesh Complete", "ready");
      runScanAnimation(data);

      if (scanPlaceholder) scanPlaceholder.style.display = "none";
      if (scanResultsBox) scanResultsBox.style.display = "block";

      const m = data.metrics || {};
      const q = data.quality || {};
      const obs = data.observations || {};

      if (fsScoreText) fsScoreText.textContent = `${m.skin_score || 86}%`;
      renderIntensityBars({
        melasma_pct: m.melasma_pct ?? 35,
        uv_damage_pct: m.uv_damage_pct ?? 42,
        dark_spots_pct: m.dark_spots_pct ?? 28,
        acne_pct: m.acne_pct ?? 22,
      });

      if (resLighting) resLighting.textContent = q.lighting_status || "Well Lit";
      if (resSharpness) resSharpness.textContent = q.sharpness_status || "Clear Focus";
      if (resAcneMarks) resAcneMarks.textContent = `${m.acne_pct ?? 20}% intensity`;
      if (resSpotsTexture) resSpotsTexture.textContent = `${m.dark_spots_pct ?? 25}% spots`;

      renderRings([
        { label: "AI Score", sub: "Overall", value: m.skin_score ?? 86, color: "#10b981" },
        { label: "Clarity", sub: "Blemishes", value: m.clarity_pct ?? 82, color: "#7c3aed" },
        { label: "Evenness", sub: "Pigment", value: m.evenness_pct ?? 80, color: "#ec4899" },
        { label: "Smoothness", sub: "Texture", value: m.smoothness_pct ?? 84, color: "#0ea5e9" },
        { label: "Lighting", sub: "Frame", value: m.lighting_pct ?? 88, color: "#f59e0b" },
        { label: "Sharpness", sub: "Focus", value: m.sharpness_pct ?? 85, color: "#6366f1" },
      ]);

      renderRadar([
        { label: "Clarity", val: m.clarity_pct ?? 82 },
        { label: "Evenness", val: m.evenness_pct ?? 80 },
        { label: "Texture", val: m.smoothness_pct ?? 84 },
        { label: "Lighting", val: m.lighting_pct ?? 88 },
        { label: "Focus", val: m.sharpness_pct ?? 85 },
      ]);

      if (resObservationsList) {
        const lines = [obs.acne_like_marks, obs.dark_spots, obs.skin_texture, obs.general_summary].filter(Boolean);
        resObservationsList.innerHTML = lines.map((l) => `<li>${l}</li>`).join("");
      }
    } catch (err) {
      setStatus("Server error during analysis", "warn");
    }
  }

  async function detectLiveFace() {
    if (!stream || !faceVideo || faceVideo.readyState < 2 || !captureCanvas) return;
    captureCanvas.width = faceVideo.videoWidth || 480;
    captureCanvas.height = faceVideo.videoHeight || 360;
    captureCanvas.getContext("2d").drawImage(faceVideo, 0, 0, captureCanvas.width, captureCanvas.height);
    const dataUrl = captureCanvas.toDataURL("image/jpeg", 0.6);
    try {
      const res = await fetch("/scanner/face-scan/analyze/", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
        body: JSON.stringify({ image_data: dataUrl, mode: "detect" }),
      });
      const data = await res.json();
      if (faceOverlayCanvas) {
        const cw = faceOverlayCanvas.width = faceOverlayCanvas.clientWidth || 560;
        const ch = faceOverlayCanvas.height = faceOverlayCanvas.clientHeight || 420;
        const ctx = faceOverlayCanvas.getContext("2d");
        ctx.clearRect(0, 0, cw, ch);
        if (data.face_detected && data.face_box) {
          const b = data.face_box;
          const tInfo = getCoverTransform(cw, ch, b.img_w || cw, b.img_h || ch);
          drawCornerBrackets(ctx, tInfo.ox + b.x * tInfo.scale, tInfo.oy + b.y * tInfo.scale, b.w * tInfo.scale, b.h * tInfo.scale, "#34d399");
          setStatus("Ready — Click Capture & Analyze", "ready");
        } else {
          setStatus("Align face inside frame", "warn");
        }
      }
    } catch (e) {}
  }

  if (startCamBtn) {
    startCamBtn.addEventListener("click", async function () {
      stopAnim();
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
        faceVideo.srcObject = stream;
        faceVideo.style.display = "block";
        if (capturedPreview) capturedPreview.style.display = "none";
        if (captureScanBtn) captureScanBtn.disabled = false;
        if (stopCamBtn) stopCamBtn.disabled = false;
        if (retakeScanBtn) retakeScanBtn.style.display = "none";
        setStatus("Camera active", "");
        detectTimer = setInterval(detectLiveFace, 1200);
      } catch (err) {
        setStatus("Camera blocked — use Upload Full Face", "warn");
      }
    });
  }

  if (uploadFaceBtn && uploadFaceInput) {
    uploadFaceBtn.addEventListener("click", () => uploadFaceInput.click());
    uploadFaceInput.addEventListener("change", function () {
      const file = uploadFaceInput.files?.[0];
      if (!file) return;
      stopStream();
      stopAnim();
      const reader = new FileReader();
      reader.onload = function (ev) {
        const dataUrl = ev.target.result;
        if (capturedPreview) {
          capturedPreview.src = dataUrl;
          capturedPreview.style.display = "block";
        }
        if (faceVideo) faceVideo.style.display = "none";
        if (retakeScanBtn) retakeScanBtn.style.display = "inline-flex";
        analyzeDataUrl(dataUrl);
      };
      reader.readAsDataURL(file);
    });
  }

  if (stopCamBtn) {
    stopCamBtn.addEventListener("click", function () {
      stopStream();
      if (captureScanBtn) captureScanBtn.disabled = true;
      if (stopCamBtn) stopCamBtn.disabled = true;
      setStatus("Camera stopped", "");
    });
  }

  if (retakeScanBtn) {
    retakeScanBtn.addEventListener("click", function () {
      stopAnim();
      if (faceOverlayCanvas) faceOverlayCanvas.getContext("2d").clearRect(0, 0, faceOverlayCanvas.width, faceOverlayCanvas.height);
      if (capturedPreview) capturedPreview.style.display = "none";
      if (faceVideo) faceVideo.style.display = "block";
      retakeScanBtn.style.display = "none";
      if (startCamBtn) startCamBtn.click();
    });
  }

  if (captureScanBtn) {
    captureScanBtn.addEventListener("click", function () {
      if (!faceVideo || !captureCanvas) return;
      captureCanvas.width = faceVideo.videoWidth || 640;
      captureCanvas.height = faceVideo.videoHeight || 480;
      captureCanvas.getContext("2d").drawImage(faceVideo, 0, 0, captureCanvas.width, captureCanvas.height);
      const dataUrl = captureCanvas.toDataURL("image/jpeg", 0.92);
      if (capturedPreview) {
        capturedPreview.src = dataUrl;
        capturedPreview.style.display = "block";
      }
      faceVideo.style.display = "none";
      stopStream();
      if (retakeScanBtn) retakeScanBtn.style.display = "inline-flex";
      analyzeDataUrl(dataUrl);
    });
  }

  // ===== 2. PERSONALIZED OTC ROUTINE BUILDER =====
  const surveyForm = document.getElementById("skinSurveyForm");
  const resetSurveyBtn = document.getElementById("resetSurveyBtn");
  const qSkinType = document.getElementById("qSkinType");
  const qPrimaryConcern = document.getElementById("qPrimaryConcern");
  const qSensitivity = document.getElementById("qSensitivity");
  const qSunExposure = document.getElementById("qSunExposure");
  const qRoutineGoal = document.getElementById("qRoutineGoal");
  const surveyError = document.getElementById("surveyError");
  const surveyResultBox = document.getElementById("surveyResultBox");
  const surveyProfileTitle = document.getElementById("surveyProfileTitle");
  const surveySensitivityBadge = document.getElementById("surveySensitivityBadge");
  const surveyProfileSummary = document.getElementById("surveyProfileSummary");
  const fsStyleTabs = document.getElementById("fsStyleTabs");
  const surveyProductGrid = document.getElementById("surveyProductGrid");
  const fsProductModal = document.getElementById("fsProductModal");
  const fsModalTitle = document.getElementById("fsModalTitle");
  const fsModalClose = document.getElementById("fsModalClose");
  const fsModalBody = document.getElementById("fsModalBody");

  let activeStyle = "pharmacy";
  let lastSelection = null;

  const PRODUCT_CATALOG = {
    pharmacy: {
      oily: [
        { name: "Saslic DS Foaming Face Wash", step: "Cleanser", price: "₹400 – ₹460", key: "Salicylic Acid 1–2%", usage: "Use once or twice daily on damp skin; rinse after 30 seconds.", note: "Helps clear excess sebum and clogged pores without heavy residue." },
        { name: "Acne-OC / Excela Moisturizer", step: "Moisturizer", price: "₹450 – ₹550", key: "Niacinamide + Zinc PCA", usage: "Apply a pea-sized layer AM & PM after cleansing.", note: "Lightweight, non-comedogenic oil-control lotion." },
        { name: "UV Doux Silicone Sunscreen SPF 50", step: "Sunscreen", price: "₹650 – ₹750", key: "Broad-spectrum Matte SPF 50 PA+++", usage: "Apply 2 finger-lengths every morning, 15 mins before sun.", note: "Water-resistant matte finish suited for humid Indian weather." },
        { name: "Aziderm 10% Gel", step: "Targeted Active", price: "₹280 – ₹340", key: "Azelaic Acid 10%", usage: "Apply a thin layer at night 3–4x/week on clean dry skin.", note: "Calms redness, post-acne marks, and uneven tone." }
      ],
      dry: [
        { name: "Cetaphil Gentle Skin Cleanser", step: "Cleanser", price: "₹350 – ₹430", key: "Glycerin + Panthenol (Soap-free)", usage: "Massage gently AM & PM; rinse with lukewarm water.", note: "Preserves natural lipids without stripping dry skin." },
        { name: "Venusia Max / Bioderma Atoderm Creme", step: "Moisturizer", price: "₹480 – ₹680", key: "Ceramides + Shea + Squalane", usage: "Apply generously on slightly damp skin twice daily.", note: "Deep barrier-repair cream for dry or flaky skin." },
        { name: "Episoft AC SPF 30 / Solasafe", step: "Sunscreen", price: "₹550 – ₹680", key: "Moisturizing UV Filters", usage: "Apply generously every morning; reapply if outdoors.", note: "Creamy texture that doubles as a daytime hydrator." },
        { name: "Moisturex Soft / Urea 5% Cream", step: "Barrier Boost", price: "₹220 – ₹290", key: "Urea + Light Liquid Paraffin", usage: "Use at night over dry patches 3–4x/week.", note: "Softens rough patches and locks in overnight hydration." }
      ],
      combo: [
        { name: "Simple Refreshing Facial Wash", step: "Cleanser", price: "₹320 – ₹385", key: "Pro-Vitamin B5 + Vitamin E", usage: "Wash AM & PM for 30 seconds and pat dry.", note: "Fragrance-free balanced cleanser for T-zone + dry cheeks." },
        { name: "Emolene / Re'equil Oil-Free Moisturizer", step: "Moisturizer", price: "₹295 – ₹360", key: "Hyaluronic Acid / Propylene Glycol", usage: "Apply thinly on T-zone, slightly more on cheeks.", note: "Balanced hydration without greasy shine." },
        { name: "Blynds Emulgel SPF 40+", step: "Sunscreen", price: "₹490 – ₹590", key: "Emulgel Broad-Spectrum SPF", usage: "Apply every morning across face & neck.", note: "Light emulgel texture blends easily on combination skin." },
        { name: "Niamax D Gel", step: "Targeted Active", price: "₹260 – ₹320", key: "Niacinamide 4%", usage: "Apply PM before moisturizer on oily or dull zones.", note: "Balances sebum and supports skin barrier." }
      ],
      normal: [
        { name: "Episoft Cleansing Lotion", step: "Cleanser", price: "₹320 – ₹390", key: "Gentle Non-Irritating Surfactants", usage: "Cleanse AM & PM gently.", note: "Keeps balanced skin calm and hydrated." },
        { name: "Physiogel Daily Moisture Therapy", step: "Moisturizer", price: "₹480 – ₹580", key: "BioMimic Lipids", usage: "Apply AM & PM after cleansing.", note: "Supports healthy barrier resilience." },
        { name: "La Shield Fisico Matte SPF 50", step: "Sunscreen", price: "₹650 – ₹750", key: "Mineral Zinc Oxide SPF 50", usage: "Apply every morning before stepping out.", note: "Gentle mineral shield for daily UV protection." }
      ]
    },
    d2c: {
      oily: [
        { name: "Minimalist 2% Salicylic Acid Cleanser", step: "Cleanser", price: "₹299", key: "2% BHA + LHA", usage: "Use once daily (PM) on damp skin.", note: "Unclogs pores and reduces excess oil buildup." },
        { name: "Minimalist 5% Niacinamide Serum", step: "Serum", price: "₹599", key: "5% Niacinamide + Hyaluronic Acid", usage: "Apply 2–3 drops AM/PM before moisturizer.", note: "Gentle concentration for pore refinement and oil balance." },
        { name: "Deconstruct Oil-Free Gel Moisturizer", step: "Moisturizer", price: "₹349", key: "NMF + Panthenol", usage: "Apply evenly AM & PM.", note: "Fast-absorbing gel hydration." },
        { name: "Minimalist Light Fluid SPF 50", step: "Sunscreen", price: "₹499", key: "SPF 50 PA++++", usage: "Apply 2 finger-lengths every morning.", note: "Zero white cast, lightweight fluid." }
      ],
      dry: [
        { name: "Dot & Key Barrier Repair Face Wash", step: "Cleanser", price: "₹249 – ₹295", key: "5 Ceramides + Hyaluronic Acid", usage: "Use AM & PM with lukewarm water.", note: "Creamy non-foaming wash for dry skin." },
        { name: "Minimalist 2% Hyaluronic + PGA Serum", step: "Serum", price: "₹599", key: "Multi-molecular HA + B5", usage: "Apply on damp skin AM & PM, seal with cream.", note: "Plumps dehydration lines and boosts moisture." },
        { name: "FormulaRx Barrier Plus Cream", step: "Moisturizer", price: "₹699", key: "Ceramide Complex + Peptides", usage: "Apply AM & PM as final hydration step.", note: "Rich ceramide cream for barrier recovery." },
        { name: "Aqualogica Glow+ Dewy Sunscreen SPF 50", step: "Sunscreen", price: "₹399 – ₹449", key: "Hyaluronic Acid + SPF 50", usage: "Apply every morning.", note: "Dewy hydrating finish with no dryness." }
      ],
      combo: [
        { name: "Deconstruct Hydrating Face Wash", step: "Cleanser", price: "₹299", key: "Amino Acids + 0.5% HA", usage: "Use AM & PM.", note: "Cleans T-zone without drying cheeks." },
        { name: "Minimalist 10% Vitamin C + E + Ferulic", step: "Serum", price: "₹699", key: "10% Ethyl Ascorbic Acid", usage: "Apply 3 drops in AM before sunscreen.", note: "Brightens dullness and supports antioxidant defense." },
        { name: "FormulaRx Hydra Veil Gel", step: "Moisturizer", price: "₹649", key: "Ceramides + Oat Extract", usage: "Apply AM & PM.", note: "Light gel-cream balanced for combination skin." },
        { name: "Conscious Chemist Sundrink Unwind SPF 50", step: "Sunscreen", price: "₹499", key: "Ceramide + SPF 50 PA++++", usage: "Apply generously every morning.", note: "Satin finish suitable for mixed zones." }
      ],
      normal: [
        { name: "Simple Micellar Gel Wash", step: "Cleanser", price: "₹375", key: "Micellar Gentle Formula", usage: "Cleanse AM & PM.", note: "Maintains skin pH and clarity." },
        { name: "Minimalist Alpha Arbutin 2% Serum", step: "Serum", price: "₹549", key: "2% Alpha Arbutin + HA", usage: "Apply 2–3 drops at night for even tone.", note: "Targets dark spots gently without irritation." },
        { name: "Dot & Key 72hr Hydrating Gel", step: "Moisturizer", price: "₹495", key: "Probiotics + Hyaluronic", usage: "Apply AM & PM.", note: "Fresh everyday hydration." }
      ]
    },
    kbeauty: {
      oily: [
        { name: "COSRX Low pH Good Morning Gel Cleanser", step: "Cleanser", price: "₹750 – ₹850", key: "Tea Tree + BHA (pH 5.5)", usage: "Lather a small amount AM & PM.", note: "Refreshes oily skin without disrupting pH." },
        { name: "SKIN1004 Madagascar Centella Ampoule", step: "Soothing Serum", price: "₹1,100 – ₹1,400", key: "100% Centella Asiatica Extract", usage: "Apply 3 drops after cleansing AM/PM.", note: "Calms redness and active breakouts." },
        { name: "Beauty of Joseon Red Bean Water Gel", step: "Moisturizer", price: "₹1,150 – ₹1,350", key: "Red Bean + Peptides", usage: "Apply a thin layer AM & PM.", note: "Cooling water-gel that controls shine." },
        { name: "Skin1004 Hyalu-Cica Water-Fit Sun Serum", step: "Sunscreen", price: "₹1,200 – ₹1,450", key: "SPF 50+ PA++++", usage: "Apply generously every morning.", note: "Featherlight serum sunscreen with zero grease." }
      ],
      dry: [
        { name: "Round Lab 1025 Dokdo Cleanser", step: "Cleanser", price: "₹950 – ₹1,150", key: "Deep Sea Minerals + Panthenol", usage: "Massage gently and rinse.", note: "Creamy foam that leaves dry skin soft." },
        { name: "COSRX Advanced Snail 96 Mucin Essence", step: "Hydrating Essence", price: "₹1,150 – ₹1,450", key: "96% Snail Secretion Filtrate", usage: "Pat 2 pumps onto damp skin AM & PM.", note: "Deeply hydrates and repairs stressed barrier." },
        { name: "Illiyoon Ceramide Ato Concentrate Cream", step: "Moisturizer", price: "₹1,300 – ₹1,650", key: "Encapsulated Ceramides", usage: "Apply AM & PM.", note: "Gold-standard gentle barrier cream for dry/sensitive skin." },
        { name: "Beauty of Joseon Relief Sun SPF 50+", step: "Sunscreen", price: "₹1,150 – ₹1,350", key: "Rice + Probiotics SPF 50+", usage: "Apply 2 finger-lengths every morning.", note: "Moisturizing cream sunscreen with natural finish." }
      ],
      combo: [
        { name: "Isntree Green Tea Fresh Cleanser", step: "Cleanser", price: "₹900 – ₹1,100", key: "Jeju Green Tea Extract", usage: "Use AM & PM.", note: "Balances T-zone oil while calming cheeks." },
        { name: "Beauty of Joseon Glow Serum", step: "Serum", price: "₹1,150 – ₹1,350", key: "Propolis 60% + Niacinamide 2%", usage: "Apply 2–3 drops AM/PM.", note: "Adds healthy glow without clogging pores." },
        { name: "Torriden DIVE-IN Soothing Cream", step: "Moisturizer", price: "₹1,350 – ₹1,600", key: "5D Hyaluronic Acid", usage: "Apply AM & PM.", note: "Watery-bounce gel cream for combination skin." },
        { name: "Isntree Hyaluronic Acid Watery Sun Gel", step: "Sunscreen", price: "₹1,300 – ₹1,550", key: "8 Hyaluronic Acids + SPF 50+", usage: "Apply every morning.", note: "Hydrating yet non-sticky daily UV shield." }
      ],
      normal: [
        { name: "Round Lab Dokdo Toner", step: "Toner", price: "₹1,050 – ₹1,250", key: "Mineral Water + Panthenol", usage: "Pat onto skin after cleansing.", note: "Gentle daily hydration and mild smoothing." },
        { name: "COSRX Snail 92 All In One Cream", step: "Moisturizer", price: "₹1,250 – ₹1,500", key: "92% Snail Mucin", usage: "Apply AM & PM.", note: "Lightweight bounce for balanced skin." },
        { name: "Beauty of Joseon Matte Sun Stick", step: "Sunscreen", price: "₹1,100 – ₹1,300", key: "Mugwort + Camellia SPF 50+", usage: "Swipe over face for easy reapplication.", note: "Convenient mess-free daytime UV touch-up." }
      ]
    }
  };

  function openProductModal(item) {
    if (!fsProductModal || !fsModalTitle || !fsModalBody) return;
    fsModalTitle.textContent = item.name;
    fsModalBody.innerHTML = `
      <div style="margin-bottom:0.6rem;"><span class="badge badge-info">${item.step}</span> <strong style="margin-left:0.5rem;">${item.price}</strong></div>
      <p style="margin:0.4rem 0;"><strong>Key Actives:</strong> ${item.key}</p>
      <p style="margin:0.4rem 0;"><strong>How to Use:</strong> ${item.usage}</p>
      <p style="margin:0.4rem 0;color:#475569;"><strong>Why it fits:</strong> ${item.note}</p>
      <p style="margin:0.75rem 0 0;font-size:0.82rem;color:#64748b;">Educational OTC guide only. Always patch-test new products for 24–48 hours before full-face use.</p>`;
    fsProductModal.classList.add("open");
    fsProductModal.style.display = "flex";
    fsProductModal.setAttribute("aria-hidden", "false");
  }

  function closeProductModal() {
    if (!fsProductModal) return;
    fsProductModal.classList.remove("open");
    fsProductModal.style.display = "none";
    fsProductModal.setAttribute("aria-hidden", "true");
  }

  if (fsModalClose) fsModalClose.addEventListener("click", closeProductModal);
  if (fsProductModal) {
    fsProductModal.addEventListener("click", (e) => { if (e.target === fsProductModal) closeProductModal(); });
  }

  function renderProductCards() {
    if (!surveyProductGrid || !lastSelection) return;
    const styleGroup = PRODUCT_CATALOG[activeStyle] || PRODUCT_CATALOG.pharmacy;
    let items = styleGroup[lastSelection.topType] || styleGroup.normal || [];
    if (lastSelection.q5 === "minimal") items = items.slice(0, 3);

    surveyProductGrid.innerHTML = "";
    items.forEach((item) => {
      const card = document.createElement("div");
      card.className = "fs-product-card";
      card.style.cursor = "pointer";
      card.innerHTML = `
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;margin-bottom:0.35rem;">
            <span class="badge badge-info" style="font-size:0.75rem;">${item.step}</span>
            <span style="font-size:0.82rem;font-weight:700;color:#0f172a;">${item.price}</span>
          </div>
          <h4 style="margin:0.2rem 0 0.3rem;font-size:0.98rem;color:#0f172a;">${item.name}</h4>
          <p style="margin:0;font-size:0.82rem;color:#475569;">${item.key}</p>
        </div>
        <div style="font-size:0.78rem;font-weight:600;color:#6d28d9;">Click for usage & details →</div>`;
      card.addEventListener("click", () => openProductModal(item));
      surveyProductGrid.appendChild(card);
    });
  }

  if (fsStyleTabs) {
    fsStyleTabs.querySelectorAll(".fs-style-tab").forEach((btn) => {
      btn.addEventListener("click", function () {
        fsStyleTabs.querySelectorAll(".fs-style-tab").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeStyle = btn.getAttribute("data-style") || "pharmacy";
        renderProductCards();
      });
    });
  }

  if (surveyForm) {
    surveyForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const q1 = qSkinType?.value || "", q2 = qPrimaryConcern?.value || "", q3 = qSensitivity?.value || "", q4 = qSunExposure?.value || "", q5 = qRoutineGoal?.value || "";
      if (!q1 || !q2 || !q3 || !q4 || !q5) {
        if (surveyError) { surveyError.textContent = "Please answer all 5 questions to see your cream & gel suggestions."; surveyError.style.display = "block"; }
        return;
      }
      if (surveyError) surveyError.style.display = "none";

      const topType = q1 === "combination" ? "combo" : q1;
      const typeNames = { oily: "Oily-Prone Skin", dry: "Dry-Prone Skin", combo: "Combination Skin", normal: "Normal / Balanced Skin" };
      if (surveyProfileTitle) surveyProfileTitle.textContent = `Profile: ${typeNames[topType] || "Balanced Skin"} (${q2})`;
      if (surveySensitivityBadge) surveySensitivityBadge.textContent = q3 === "high" ? "Sensitivity: High (Gentle Picks)" : q3 === "medium" ? "Sensitivity: Moderate (Patch Test)" : "Sensitivity: Low / Tolerant";
      if (surveyProfileSummary) surveyProfileSummary.textContent = `Sun exposure: ${q4}. Switch between Indian Pharmacy, Active Serums & D2C, and Korean (K-Beauty) options below, then click any card to view price range & usage.`;

      lastSelection = { topType, q2, q4, q5 };
      renderProductCards();
      if (surveyResultBox) {
        surveyResultBox.style.display = "block";
        surveyResultBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    });
  }

  if (resetSurveyBtn && surveyForm) {
    resetSurveyBtn.addEventListener("click", function () {
      surveyForm.reset();
      if (surveyError) surveyError.style.display = "none";
      if (surveyResultBox) surveyResultBox.style.display = "none";
      lastSelection = null;
    });
  }

  // ===== 3. INGREDIENT CONFLICT & LAYERING CHECKER =====
  const ingPills = document.querySelectorAll(".ing-pill");
  const ingResult = document.getElementById("ingCheckResult");
  const selectedIngs = new Set();

  const CONFLICT_RULES = [
    { pair: ["retinol", "bha"], msg: "Retinol + Salicylic Acid (BHA): High dryness/peeling risk. Use BHA in AM (or alternate nights) and Retinol only at PM." },
    { pair: ["retinol", "aha"], msg: "Retinol + AHA (Glycolic/Lactic): Over-exfoliation risk. Alternate nights instead of layering together." },
    { pair: ["retinol", "bp"], msg: "Retinol + Benzoyl Peroxide: BP can oxidize Retinol and irritate skin. Use BP wash in AM and Retinol at PM." },
    { pair: ["vitc", "bp"], msg: "Vitamin C + Benzoyl Peroxide: Oxidizes Vitamin C, reducing efficacy. Use Vitamin C in AM and BP at PM." },
    { pair: ["vitc", "aha"], msg: "Vitamin C + AHA: Low-pH overload may sting sensitive skin. Keep Vitamin C in AM and AHA at PM." },
    { pair: ["vitc", "bha"], msg: "Vitamin C + Salicylic Acid: May cause stinging on sensitive skin. Use Vitamin C in AM and BHA at PM." },
    { pair: ["aha", "bha"], msg: "AHA + BHA: Double exfoliation can damage skin barrier unless formulated together in a mild wash." },
  ];

  function evaluateIngredients() {
    if (!ingResult) return;
    if (selectedIngs.size < 2) {
      ingResult.style.display = "none";
      return;
    }
    const list = Array.from(selectedIngs);
    const warnings = CONFLICT_RULES.filter((r) => list.includes(r.pair[0]) && list.includes(r.pair[1]));

    ingResult.style.display = "block";
    if (warnings.length > 0) {
      ingResult.style.background = "#fef2f2";
      ingResult.style.border = "1px solid #fecaca";
      ingResult.style.color = "#991b1b";
      ingResult.innerHTML =
        `<strong>⚠️ Layering Caution (${warnings.length} conflict${warnings.length > 1 ? "s" : ""}):</strong>` +
        `<ul style="margin:0.4rem 0 0;padding-left:1.1rem;">${warnings.map((w) => `<li>${w.msg}</li>`).join("")}</ul>`;
    } else {
      ingResult.style.background = "#f0fdf4";
      ingResult.style.border = "1px solid #bbf7d0";
      ingResult.style.color = "#166534";
      ingResult.innerHTML =
        `<strong>✅ Safe Combination:</strong> No major active conflict detected! Pair soothing hydrators (Niacinamide / Ceramides / Hyaluronic) with actives and always wear SPF 50 in the morning.`;
    }
  }

  ingPills.forEach((btn) => {
    btn.addEventListener("click", () => {
      const ing = btn.getAttribute("data-ing");
      if (selectedIngs.has(ing)) {
        selectedIngs.delete(ing);
        btn.classList.remove("active");
      } else {
        selectedIngs.add(ing);
        btn.classList.add("active");
      }
      evaluateIngredients();
    });
  });
});