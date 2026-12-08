(() => {
  const input = document.getElementById("query");
  const status = document.getElementById("matches");
  const links = Array.from(document.querySelectorAll("#toc a"));
  const sections = links.map(link => document.getElementById(link.hash.slice(1)));
  const normalize = value => value.normalize("NFC").toLocaleLowerCase("ko").replace(/\s+/g, " ").trim();
  const searchable = sections.map(section => normalize(section.textContent));

  input.addEventListener("input", () => {
    const query = normalize(input.value);
    let matches = 0;
    links.forEach((link, index) => {
      link.hidden = !searchable[index].includes(query);
      if (!link.hidden) matches += 1;
    });
    status.textContent = query ? (matches ? matches + "개 장에서 찾았습니다." : "일치하는 장이 없습니다.") : "";
  });
  document.querySelectorAll("main table").forEach(table => {
    const headings = Array.from(table.tHead.rows[0].cells, cell => cell.textContent);
    [...table.tBodies[0].rows].forEach(row => {
      [...row.cells].forEach((cell, index) => { cell.dataset.heading = headings[index]; });
    });
    table.classList.add("stacked");
  });
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        for (const link of links) {
          if (link.hash === "#" + entry.target.id) link.setAttribute("aria-current", "location");
          else link.removeAttribute("aria-current");
        }
      }
    }, { rootMargin: "0px 0px -75% 0px" });
    sections.forEach(section => observer.observe(section));
  }
})();
