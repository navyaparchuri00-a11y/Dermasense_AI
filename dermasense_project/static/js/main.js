// DermaSense AI — Core Navigation, Upload Preview & UI Animations

document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.getElementById("navToggle");
  const navMenu = document.getElementById("navMenu");
  if (navToggle && navMenu) {
    navToggle.addEventListener("click", () => {
      navMenu.classList.toggle("open");
    });
  }

  // Smooth scroll-reveal animation for cards
  const cards = document.querySelectorAll(".card, .stat-card");
  if ("IntersectionObserver" in window && cards.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    cards.forEach((el, idx) => {
      el.classList.add("reveal-on-scroll");
      el.style.transitionDelay = `${Math.min(idx * 45, 240)}ms`;
      observer.observe(el);
    });
  }

  // Smooth integer count-up animation for dashboard stat numbers
  document.querySelectorAll(".stat-value").forEach((el) => {
    const target = parseInt(el.textContent.trim(), 10);
    if (!Number.isFinite(target) || target <= 0) return;
    let current = 0;
    const step = Math.max(1, Math.ceil(target / 18));
    const timer = setInterval(() => {
      current += step;
      if (current >= target) {
        el.textContent = String(target);
        clearInterval(timer);
      } else {
        el.textContent = String(current);
      }
    }, 24);
  });

  // Image upload preview & basic client-side validation
  const fileInput = document.getElementById("skinImageInput");
  const previewImg = document.getElementById("uploadPreviewImg");
  const previewText = document.getElementById("uploadPreviewText");
  const dropzone = document.getElementById("uploadDropzone");

  const showPreview = (file) => {
    if (!file || !previewImg) return;
    if (!file.type.startsWith("image/")) {
      alert("Please select a valid image file (JPG or PNG).");
      return;
    }
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      previewImg.style.display = "block";
      if (previewText) previewText.style.display = "none";
    };
    reader.readAsDataURL(file);
  };

  if (fileInput) {
    fileInput.addEventListener("change", (e) => showPreview(e.target.files[0]));
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer.files.length) {
        fileInput.files = e.dataTransfer.files;
        showPreview(e.dataTransfer.files[0]);
      }
    });
  }

  // Animated AI scanning beam & progress indicator on Upload / Live Scan submit
  document.querySelectorAll("form").forEach((form) => {
    const hasScanInput = form.querySelector("#skinImageInput, #capturedImageData");
    if (!hasScanInput) return;

    form.addEventListener("submit", () => {
      const previewBox = document.querySelector(".preview-box");
      if (previewBox) previewBox.classList.add("scanning");

      let banner = form.querySelector(".scan-loading-banner");
      if (!banner) {
        banner = document.createElement("div");
        banner.className = "scan-loading-banner active";
        banner.innerHTML =
          '<span class="spinner-ring"></span><span>Running OpenCV quality check, CNN analysis &amp; Grad-CAM...</span>';
        form.appendChild(banner);
      } else {
        banner.classList.add("active");
      }
    });
  });
});
