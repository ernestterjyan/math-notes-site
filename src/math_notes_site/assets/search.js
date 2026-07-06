(function () {
  const input = document.getElementById("site-search");
  const results = document.getElementById("search-results");

  if (!input || !results) {
    return;
  }

  const stylesheet = document.querySelector("link[rel='stylesheet']");
  const prefix = stylesheet && stylesheet.getAttribute("href").startsWith("../") ? "../" : "";
  let entries = [];

  fetch(`${prefix}search.json`)
    .then((response) => response.json())
    .then((data) => {
      entries = Array.isArray(data) ? data : [];
    })
    .catch(() => {
      entries = [];
    });

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function render(matches) {
    if (matches.length === 0) {
      results.hidden = true;
      results.innerHTML = "";
      return;
    }

    results.hidden = false;
    results.innerHTML = matches
      .slice(0, 8)
      .map((entry) => {
        const tags = entry.tags.map((tag) => `<span>${escapeHtml(tag)}</span>`).join("");
        return `
          <a class="search-result" href="${prefix}${escapeHtml(entry.url)}">
            <strong>${escapeHtml(entry.title)}</strong>
            <em>${escapeHtml(entry.type)}</em>
            <p>${escapeHtml(entry.course || "")} · ${escapeHtml(entry.section || "")}</p>
            <p>${escapeHtml(entry.text)}</p>
            <div>${tags}</div>
          </a>
        `;
      })
      .join("");
  }

  input.addEventListener("input", () => {
    const query = input.value.trim().toLowerCase();
    if (query.length < 2) {
      render([]);
      return;
    }

    const matches = entries.filter((entry) => {
      const haystack = [entry.title, entry.type, entry.text, entry.course || "", entry.section || "", entry.tags.join(" ")]
        .join(" ")
        .toLowerCase();
      return haystack.includes(query);
    });

    render(matches);
  });

  input.addEventListener("focus", () => {
    if (input.value.trim().length >= 2) {
      input.dispatchEvent(new Event("input"));
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      results.hidden = true;
    }
  });

  document.addEventListener("click", (event) => {
    if (!results.contains(event.target) && event.target !== input) {
      results.hidden = true;
    }
  });
})();
