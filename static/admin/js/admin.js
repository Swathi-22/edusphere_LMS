document.addEventListener("DOMContentLoaded", function () {
  const sidebar = document.getElementById("sidebar");
  const menuToggle = document.getElementById("menuToggle");
  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", () => {
      const isOpen = sidebar.classList.toggle("open");
      menuToggle.setAttribute("aria-expanded", String(isOpen));
      menuToggle.setAttribute("aria-label", isOpen ? "Close navigation menu" : "Open navigation menu");
    });
    document.addEventListener("click", (event) => {
      if (window.innerWidth <= 800 && sidebar.classList.contains("open") &&
          !sidebar.contains(event.target) && !menuToggle.contains(event.target)) {
        sidebar.classList.remove("open");
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.setAttribute("aria-label", "Open navigation menu");
      }
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && sidebar.classList.contains("open")) {
        sidebar.classList.remove("open");
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.setAttribute("aria-label", "Open navigation menu");
        menuToggle.focus();
      }
    });
  }

  document.querySelectorAll("form.filter-bar").forEach((form) => {
    const searchInput = form.querySelector('input[name="search"]');
    let searchTimer;
    let activeRequest;

    const refreshResults = async () => {
      const url = new URL(form.action || window.location.href, window.location.href);
      url.search = "";
      new FormData(form).forEach((value, key) => {
        if (String(value).trim()) url.searchParams.set(key, String(value).trim());
      });
      url.searchParams.delete("page");

      if (activeRequest) activeRequest.abort();
      const controller = new AbortController();
      activeRequest = controller;

      try {
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) throw new Error(`Search failed with status ${response.status}`);
        const html = await response.text();
        if (activeRequest !== controller) return;

        const responseDocument = new DOMParser().parseFromString(html, "text/html");
        const categoryList = document.querySelector(".category-list");
        const updatedCategoryList = responseDocument.querySelector(".category-list");
        if (categoryList && updatedCategoryList) {
          categoryList.replaceWith(updatedCategoryList);
        } else {
          const currentTable = document.querySelector(".data-table");
          const updatedTable = responseDocument.querySelector(".data-table");
          if (!currentTable || !updatedTable) {
            window.location.assign(url);
            return;
          }

          const currentTableContainer = currentTable.closest(".table-responsive");
          const updatedTableContainer = updatedTable.closest(".table-responsive");
          currentTableContainer.replaceWith(updatedTableContainer);

          const currentPagination = document.querySelector(".pagination-wrap");
          const updatedPagination = responseDocument.querySelector(".pagination-wrap");
          if (currentPagination && updatedPagination) {
            currentPagination.replaceWith(updatedPagination);
          } else if (currentPagination) {
            currentPagination.remove();
          } else if (updatedPagination) {
            updatedTableContainer.insertAdjacentElement("afterend", updatedPagination);
          }
        }

        const currentCount = document.querySelector(".page-heading .count-chip");
        const updatedCount = responseDocument.querySelector(".page-heading .count-chip");
        if (currentCount && updatedCount) currentCount.replaceWith(updatedCount);
        window.history.replaceState({}, "", url);
      } catch (error) {
        if (error.name !== "AbortError") window.location.assign(url);
      } finally {
        if (activeRequest === controller) activeRequest = null;
      }
    };

    if (searchInput) {
      searchInput.addEventListener("input", () => {
        window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(refreshResults, 250);
      });
    }

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      window.clearTimeout(searchTimer);
      refreshResults();
    });

    form.querySelectorAll("select").forEach((select) => {
      select.addEventListener("change", refreshResults);
    });
  });

  document.addEventListener("submit", (event) => {
    const form = event.target.closest("form[data-confirm]");
    if (form) {
      const message = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) event.preventDefault();
    }
  });

  const password = document.getElementById("password");
  const togglePassword = document.getElementById("togglePassword");
  if (password && togglePassword) {
    togglePassword.addEventListener("click", () => {
      const showing = password.type === "text";
      password.type = showing ? "password" : "text";
      togglePassword.innerHTML = showing ? '<i class="bi bi-eye"></i>' : '<i class="bi bi-eye-slash"></i>';
      togglePassword.setAttribute("aria-label", showing ? "Show password" : "Hide password");
    });
  }
});