/* Click-to-fullscreen lightbox for content images across Fabrica */
document.addEventListener("DOMContentLoaded", () => {
  const imgs = Array.from(document.querySelectorAll("main img")).filter((img) => {
    if (img.classList.contains("logo") || img.closest(".card-media")) return false;
    const link = img.closest("a");
    if (link && !link.classList.contains("image-reference") && !img.closest("figure.photon-picture")) {
      return false;
    }
    return true;
  });

  if (!imgs.length) return;

  const lb = document.createElement("div");
  lb.className = "fabrica-lb";
  lb.setAttribute("role", "dialog");
  lb.setAttribute("aria-modal", "true");
  lb.innerHTML = `
    <div class="fabrica-lb-bar">
      <span class="fabrica-lb-count"></span>
      <div class="fabrica-lb-tools">
        <button type="button" class="fabrica-lb-btn fabrica-lb-fs">⤢ Full Screen</button>
        <a class="fabrica-lb-btn fabrica-lb-raw" href="#" target="_blank" rel="noopener">Raw ↗</a>
        <button type="button" class="fabrica-lb-btn fabrica-lb-close" aria-label="Close">✕</button>
      </div>
    </div>
    <div class="fabrica-lb-stage">
      <button type="button" class="fabrica-lb-nav fabrica-lb-prev" aria-label="Previous">‹</button>
      <img src="" alt="" />
      <button type="button" class="fabrica-lb-nav fabrica-lb-next" aria-label="Next">›</button>
    </div>
    <div class="fabrica-lb-cap"></div>
  `;
  document.body.appendChild(lb);

  const countEl = lb.querySelector(".fabrica-lb-count");
  const imgEl = lb.querySelector(".fabrica-lb-stage img");
  const capEl = lb.querySelector(".fabrica-lb-cap");
  const rawEl = lb.querySelector(".fabrica-lb-raw");
  const fsBtn = lb.querySelector(".fabrica-lb-fs");
  const prevBtn = lb.querySelector(".fabrica-lb-prev");
  const nextBtn = lb.querySelector(".fabrica-lb-next");
  const closeBtn = lb.querySelector(".fabrica-lb-close");
  const stageEl = lb.querySelector(".fabrica-lb-stage");

  if (!document.fullscreenEnabled) {
    fsBtn.style.display = "none";
  }

  let cur = 0;

  function show(idx) {
    cur = (idx + imgs.length) % imgs.length;
    const srcImg = imgs[cur];
    const figLink = srcImg.closest("figure.photon-picture a");
    const src = (figLink && figLink.href) || srcImg.currentSrc || srcImg.src;
    const figCap = srcImg.closest("figure") && srcImg.closest("figure").querySelector("figcaption");
    const caption = (figCap && figCap.textContent.trim()) || srcImg.alt || "";
    imgEl.src = src;
    imgEl.alt = caption;
    rawEl.href = src;
    countEl.textContent = imgs.length > 1 ? `${cur + 1} / ${imgs.length}` : "Image";
    capEl.textContent = caption;
    capEl.style.display = caption ? "block" : "none";
    prevBtn.style.display = imgs.length > 1 ? "flex" : "none";
    nextBtn.style.display = imgs.length > 1 ? "flex" : "none";
    lb.classList.add("open");
  }

  function close() {
    if (document.fullscreenElement === lb) {
      document.exitFullscreen().catch(() => {});
    }
    lb.classList.remove("open");
  }

  imgs.forEach((img, idx) => {
    img.classList.add("fabrica-zoomable");
    img.addEventListener("click", (e) => {
      e.preventDefault();
      show(idx);
    });
  });

  prevBtn.addEventListener("click", (e) => { e.stopPropagation(); show(cur - 1); });
  nextBtn.addEventListener("click", (e) => { e.stopPropagation(); show(cur + 1); });
  closeBtn.addEventListener("click", close);
  imgEl.addEventListener("click", close);
  stageEl.addEventListener("click", (e) => { if (e.target === stageEl) close(); });

  fsBtn.addEventListener("click", () => {
    if (document.fullscreenElement === lb) {
      document.exitFullscreen().catch(() => {});
    } else if (lb.requestFullscreen) {
      lb.requestFullscreen().catch(() => {});
    }
  });

  document.addEventListener("fullscreenchange", () => {
    fsBtn.textContent = document.fullscreenElement === lb ? "⤡ Exit Full Screen" : "⤢ Full Screen";
  });

  window.addEventListener("keydown", (e) => {
    if (!lb.classList.contains("open")) return;
    if (e.key === "Escape") close();
    if (e.key === "ArrowLeft" && imgs.length > 1) show(cur - 1);
    if (e.key === "ArrowRight" && imgs.length > 1) show(cur + 1);
  });
});
