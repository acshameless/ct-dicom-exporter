(() => {
  const nav = document.getElementById("mainNav");
  window.addEventListener("scroll", () => {
    nav.classList.toggle("scrolled", window.scrollY > 12);
  }, { passive: true });

  const toastEl = document.getElementById("toast");
  let toastTimer = null;
  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 3200);
  }

  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const text = btn.getAttribute("data-copy") || "";
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        showToast("已复制到剪贴板");
      } catch (_) {
        showToast("浏览器限制自动复制，请手动选中复制");
      }
    });
  });

  // Interactive Demo step switcher
  const demoTabs = Array.from(document.querySelectorAll("[data-demo-step]"));
  const demoPanels = Array.from(document.querySelectorAll("[data-demo-panel]"));
  const demoNext = document.getElementById("demoNextBtn");
  let currentStep = 0;

  function activateStep(idx) {
    currentStep = ((idx % demoTabs.length) + demoTabs.length) % demoTabs.length;
    demoTabs.forEach((tab, i) => {
      const active = i === currentStep;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });
    demoPanels.forEach((panel, i) => {
      panel.classList.toggle("active", i === currentStep);
    });
  }

  demoTabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => activateStep(idx));
  });
  if (demoNext && demoTabs.length > 0) {
    demoNext.addEventListener("click", () => activateStep(currentStep + 1));
  }
})();
