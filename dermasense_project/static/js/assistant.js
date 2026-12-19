// DermaSense AI — Multilingual Educational Assistant UI Helper (Phase 6)

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("assistantForm");
  const input = document.getElementById("assistantInput");
  const langSelect = document.getElementById("assistantLang");
  const messagesBox = document.getElementById("assistantMessages");

  if (!form || !input || !messagesBox) return;

  const appendMsg = (text, sender) => {
    const div = document.createElement("div");
    div.className = `chat-msg ${sender}`;
    div.textContent = text;
    messagesBox.appendChild(div);
    messagesBox.scrollTop = messagesBox.scrollHeight;
  };

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!question) return;

    appendMsg(question, "user");
    input.value = "";

    const endpoint = form.getAttribute("data-endpoint");
    if (!endpoint) {
      appendMsg(
        langSelect && langSelect.value === "te"
          ? "సహాయక API Phase 14 లో కనెక్ట్ చేయబడుతుంది. దయచేసి వైద్య సలహా కోసం ధృవీకరించబడిన చర్మవైద్యుడిని సంప్రదించండి."
          : "Assistant backend connects in Phase 14. For medical concerns, please consult a verified dermatologist.",
        "bot"
      );
      return;
    }

    try {
      const csrf = document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({ question, language: langSelect ? langSelect.value : "en" }),
      });
      const data = await resp.json();
      appendMsg(data.reply || "No response received.", "bot");
    } catch {
      appendMsg("Unable to reach assistant service right now.", "bot");
    }
  });
});
