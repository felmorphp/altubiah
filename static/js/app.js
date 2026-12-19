document.addEventListener("DOMContentLoaded", () => {
  // Menú móvil
  const toggle = document.querySelector("[data-mobile-toggle]");
  const nav = document.querySelector("[data-nav-links]");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      nav.classList.toggle("open");
    });
  }

  // Botones de copiar (Zoom PIN, enlace, IBAN, Bizum)
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const value = btn.getAttribute("data-copy") || "";
      navigator.clipboard?.writeText(value).then(() => {
        const original = btn.textContent;
        btn.textContent = "¡Copiado!";
        setTimeout(() => {
          btn.textContent = original;
        }, 1600);
      });
    });
  });

  // Editor visual sencillo para Manuela (blog)
  const editor = document.getElementById("blog-editor");
  const hiddenInput = document.getElementById("blog-content-input");
  const form = document.getElementById("blog-form");
  if (editor && hiddenInput) {
    document.querySelectorAll("[data-cmd]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        const cmd = btn.getAttribute("data-cmd");
        const val = btn.getAttribute("data-val") || null;
        if (cmd === "createLink") {
          const url = prompt("Pega el enlace (ejemplo: https://...):");
          if (url) document.execCommand(cmd, false, url);
        } else {
          document.execCommand(cmd, false, val);
        }
        editor.focus();
        runLegalCheck();
      });
    });

    if (form) {
      form.addEventListener("submit", () => {
        hiddenInput.value = editor.innerHTML;
      });
    }
    editor.addEventListener("input", runLegalCheck);
  }

  // Campos de curso también usan el revisor legal RD 1907/1996
  const legalWatchInputs = document.querySelectorAll("[data-legal-watch]");
  legalWatchInputs.forEach((el) => el.addEventListener("input", runLegalCheck));

  function runLegalCheck() {
    const box = document.getElementById("legal-check-box");
    const rulesEl = document.getElementById("legal-rules-data");
    if (!box || !rulesEl) return;

    let rules = [];
    try {
      rules = JSON.parse(rulesEl.textContent || "[]");
    } catch {
      return;
    }

    let combined = "";
    if (editor) combined += " " + editor.innerText;
    legalWatchInputs.forEach((el) => {
      combined += " " + (el.value || "");
    });

    const findings = [];
    const seen = new Set();
    for (const rule of rules) {
      try {
        const re = new RegExp(rule.pattern, "i");
        const match = combined.match(re);
        if (match && !seen.has(rule.term)) {
          seen.add(rule.term);
          findings.push({ matched: match[0], ...rule });
        }
      } catch {
        // Ignorar si algún patrón no aplica
      }
    }

    if (findings.length === 0) {
      box.className = "legal-box ok";
      box.innerHTML =
        "<strong>✓ Texto revisado:</strong> No se detectan palabras de riesgo sanitario según el RD 1907/1996. Puedes publicar con tranquilidad.";
    } else {
      box.className = "legal-box warn";
      const items = findings
        .map(
          (f) =>
            `<li><strong>«${f.matched}»</strong> (${f.term}) → Mejor usar: <em>${f.suggestion}</em></li>`
        )
        .join("");
      box.innerHTML = `<strong>⚠ Revisa estas palabras antes de publicar (normativa no sanitaria):</strong><ul style="margin:0.45rem 0 0;padding-left:1.2rem;">${items}</ul>`;
    }
  }

  runLegalCheck();
});
