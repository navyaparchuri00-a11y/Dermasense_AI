// DermaSense AI — Side-by-Side Skin Scan Comparison Helper (Phase 6)

document.addEventListener("DOMContentLoaded", () => {
  const leftSelect = document.getElementById("compareLeftSelect");
  const rightSelect = document.getElementById("compareRightSelect");
  const leftPreview = document.getElementById("compareLeftImg");
  const rightPreview = document.getElementById("compareRightImg");

  const bindSelect = (selectEl, imgEl) => {
    if (!selectEl || !imgEl) return;
    selectEl.addEventListener("change", () => {
      const selected = selectEl.options[selectEl.selectedIndex];
      const src = selected.getAttribute("data-img");
      if (src) {
        imgEl.src = src;
        imgEl.style.display = "block";
      }
    });
  };

  bindSelect(leftSelect, leftPreview);
  bindSelect(rightSelect, rightPreview);
});
