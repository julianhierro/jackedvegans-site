// Website forms -> jv-site-forms Cloudflare Worker -> GoHighLevel
(() => {
  const ENDPOINT = "https://jv-site-forms.julianhierro.workers.dev/";
  document.querySelectorAll("form[data-jvform]").forEach((form) => {
    const btn = form.querySelector("button[type=submit]");
    const msg = form.querySelector(".form__msg");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!form.reportValidity()) return;
      const data = Object.fromEntries(new FormData(form));
      data.page = location.href;
      const label = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = '<span class="spin"></span>';
      msg.className = "form__msg";
      msg.textContent = "";
      try {
        const r = await fetch(ENDPOINT + form.dataset.jvform, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        });
        const res = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(res.error || "Something went wrong. Please try again.");
        form.classList.add("is-done");
        msg.className = "form__msg ok";
        msg.textContent = form.dataset.success || "Thank you!";
        if (window.gtag) gtag("event", "generate_lead", { form: form.dataset.jvform });
        if (window.fbq) fbq("track", "Lead");
      } catch (err) {
        msg.className = "form__msg err";
        msg.textContent = err.message;
        btn.disabled = false;
        btn.innerHTML = label;
      }
    });
  });
})();
