// DermaSense AI — HD Live Camera Target-Box Capture Controller

document.addEventListener("DOMContentLoaded", () => {
  const video = document.getElementById("cameraVideo");
  const canvas = document.getElementById("cameraCanvas");
  const targetBox = document.getElementById("cameraTargetBox");
  const startBtn = document.getElementById("startCameraBtn");
  const captureBtn = document.getElementById("captureFrameBtn");
  const retakeBtn = document.getElementById("retakeCameraBtn");
  const statusEl = document.getElementById("cameraStatus");
  const capturedInput = document.getElementById("capturedImageData");
  const submitBtn = document.getElementById("analyzeCapturedBtn");

  if (!video || !startBtn) return;

  let stream = null;

  startBtn.addEventListener("click", async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: "environment",
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      });
      video.srcObject = stream;
      video.style.display = "block";
      canvas.style.display = "none";
      if (targetBox) targetBox.style.display = "flex";
      captureBtn.disabled = false;
      if (statusEl) {
        statusEl.style.display = "none";
      }
    } catch (err) {
      if (statusEl) {
        statusEl.style.display = "block";
        statusEl.textContent = "Camera access denied or unavailable: " + err.message;
      }
    }
  });

  if (captureBtn) {
    captureBtn.addEventListener("click", () => {
      if (!video.videoWidth || !video.videoHeight) return;

      // Tight 44% centered square crop at native HD resolution (no blurry upscaling)
      const vw = video.videoWidth;
      const vh = video.videoHeight;
      const side = Math.round(Math.min(vw, vh) * 0.44);
      const sx = Math.round((vw - side) / 2);
      const sy = Math.round((vh - side) / 2);

      const outSize = Math.max(256, Math.min(448, side));
      canvas.width = outSize;
      canvas.height = outSize;
      const ctx = canvas.getContext("2d");
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = "high";
      ctx.drawImage(video, sx, sy, side, side, 0, 0, outSize, outSize);

      const dataUrl = canvas.toDataURL("image/jpeg", 0.96);
      if (capturedInput) capturedInput.value = dataUrl;

      video.style.display = "none";
      if (targetBox) targetBox.style.display = "none";
      canvas.style.display = "block";
      if (retakeBtn) retakeBtn.disabled = false;
      if (submitBtn) submitBtn.disabled = false;
    });
  }

  if (retakeBtn) {
    retakeBtn.addEventListener("click", () => {
      canvas.style.display = "none";
      video.style.display = "block";
      if (targetBox) targetBox.style.display = "flex";
      if (capturedInput) capturedInput.value = "";
      if (submitBtn) submitBtn.disabled = true;
    });
  }
});