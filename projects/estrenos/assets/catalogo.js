"use strict";
(() => {
  const format = document.getElementById("catalog-format");
  const platform = document.getElementById("catalog-platform");
  const count = document.getElementById("catalog-count");
  const empty = document.getElementById("catalog-empty");
  const rows = document.querySelectorAll("tr[data-format][data-platforms]");

  function filterCatalog() {
    let visible = 0;
    rows.forEach(row => {
      const personal = !row.hasAttribute("data-personal-only") ||
        row.querySelector(".personal-rating")?.value === "recommended";
      const matchesFormat = !format.value || row.dataset.format === format.value;
      const matchesPlatform = !platform.value ||
        row.dataset.platforms.split(" ").includes(platform.value);
      row.hidden = !(personal && matchesFormat && matchesPlatform);
      if (!row.hidden) visible += 1;
    });
    count.textContent = visible;
    empty.hidden = visible > 0;
  }

  format.addEventListener("change", filterCatalog);
  platform.addEventListener("change", filterCatalog);
  document.addEventListener("change", event => {
    if (event.target.matches(".personal-rating")) filterCatalog();
  });
  window.addEventListener("storage", filterCatalog);
  filterCatalog();
})();
