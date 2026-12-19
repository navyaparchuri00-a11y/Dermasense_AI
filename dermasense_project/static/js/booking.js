// DermaSense AI — Appointment Slot Selector Helper (Phase 6)

document.addEventListener("DOMContentLoaded", () => {
  const slotButtons = document.querySelectorAll(".slot-option-btn");
  const slotInput = document.getElementById("selectedSlotId");

  slotButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      slotButtons.forEach((b) => b.classList.remove("btn-secondary"));
      btn.classList.add("btn-secondary");
      if (slotInput) slotInput.value = btn.getAttribute("data-slot-id") || "";
    });
  });
});
