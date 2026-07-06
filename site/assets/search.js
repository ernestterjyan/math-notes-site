(function () {
  const input = document.getElementById("site-search");
  const results = document.getElementById("search-results");

  if (!input || !results) {
    return;
  }

  const prefix = document.querySelector("link[rel='stylesheet']").getAttribute("href").startsWith("../") ? "../" : "";
  let entries = [];

  fetch(`${prefix}search.json`)
    .then((response) => response.json())
    .then((data) => {
      entries = Array.isArray(data) ? data : [];
    })
    .catch(() => {
      entries = [];
    });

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
        const tags = entry.tags.map((tag) => `<span>${tag}</span>`).join("");
        return `
          <a class="search-result" href="${prefix}${entry.url}">
            <strong>${entry.title}</strong>
            <em>${entry.type}</em>
            <p>${entry.text}</p>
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
      const haystack = [entry.title, entry.type, entry.text, entry.tags.join(" ")]
        .join(" ")
        .toLowerCase();
      return haystack.includes(query);
    });

    render(matches);
  });

  document.addEventListener("click", (event) => {
    if (!results.contains(event.target) && event.target !== input) {
      results.hidden = true;
    }
  });
})();
