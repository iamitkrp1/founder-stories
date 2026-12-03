(function () {
  "use strict";

  const PLATFORM_ORDER = [
    "Reddit",
    "X (Twitter)",
    "Indie Hackers",
    "Hacker News",
    "YouTube",
    "Dev.to",
    "Medium",
    "Mastodon",
  ];

  const PLATFORM_COLORS = {
    "Reddit": "var(--p-reddit)",
    "X (Twitter)": "var(--p-x)",
    "Indie Hackers": "var(--p-ih)",
    "Hacker News": "var(--p-hn)",
    "YouTube": "var(--p-yt)",
    "Dev.to": "var(--p-devto)",
    "Medium": "var(--p-medium)",
    "Mastodon": "var(--p-mastodon)",
  };

  const state = {
    allPosts: [],
    platform: "ALL",
    category: "ALL",
    sort: "revenue_desc",
    search: "",
    aiOnly: false,
    savedOnly: false,
    view: "cards",
    savedIds: new Set(JSON.parse(localStorage.getItem("founderStories_saved") || "[]")),
  };

  // DOM refs
  const els = {
    platformTabs: document.getElementById("platformTabs"),
    categorySelect: document.getElementById("categorySelect"),
    sortSelect: document.getElementById("sortSelect"),
    searchInput: document.getElementById("searchInput"),
    aiOnlyToggle: document.getElementById("aiOnlyToggle"),
    savedOnlyToggle: document.getElementById("savedOnlyToggle"),
    savedCount: document.getElementById("savedCount"),
    viewCardsBtn: document.getElementById("viewCardsBtn"),
    viewListBtn: document.getElementById("viewListBtn"),
    contentRoot: document.getElementById("contentRoot"),
    statTotal: document.getElementById("statTotal"),
    statPlatforms: document.getElementById("statPlatforms"),
    statAi: document.getElementById("statAi"),
    statShowing: document.getElementById("statShowing"),
    exportCsvBtn: document.getElementById("exportCsvBtn"),
    themeToggle: document.getElementById("themeToggle"),
    themeIconMoon: document.getElementById("themeIconMoon"),
    themeIconSun: document.getElementById("themeIconSun"),
  };

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDate(iso) {
    if (!iso) return "";
    const [y, m, d] = iso.split("-").map(Number);
    const dt = new Date(Date.UTC(y, m - 1, d));
    return dt.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      timeZone: "UTC",
    });
  }

  function formatEngagement(post) {
    const parts = [];
    if (post.score > 0) {
      const icon = post.platform === "X (Twitter)" ? "♥" : "▲";
      parts.push(`${icon} ${post.score.toLocaleString()}`);
    }
    if (post.comments > 0) {
      parts.push(`💬 ${post.comments.toLocaleString()}`);
    }
    return parts.join(" · ");
  }

  function initTheme() {
    const stored = localStorage.getItem("founderStories_theme");
    const theme = stored || "light";
    applyTheme(theme);
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("founderStories_theme", theme);
    els.themeIconMoon.style.display = theme === "dark" ? "none" : "block";
    els.themeIconSun.style.display = theme === "dark" ? "block" : "none";
  }

  async function loadData() {
    if (window.FOUNDER_STORIES_DATA && Array.isArray(window.FOUNDER_STORIES_DATA.posts)) {
      return window.FOUNDER_STORIES_DATA;
    }
    const res = await fetch("./data/posts.json");
    if (!res.ok) throw new Error("Failed to load posts.json");
    return res.json();
  }

  function getFilteredPosts(ignorePlatform = false) {
    const q = state.search.trim().toLowerCase();
    return state.allPosts.filter((p) => {
      if (!ignorePlatform && state.platform !== "ALL" && p.platform !== state.platform) return false;
      if (state.category !== "ALL" && p.category !== state.category) return false;
      if (state.aiOnly && !p.built_with_ai) return false;
      if (state.savedOnly && !state.savedIds.has(p.id)) return false;
      if (q) {
        const hay = `${p.title} ${p.summary} ${p.author} ${p.platform} ${p.subplatform} ${p.revenue} ${p.category}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function sortPosts(posts) {
    const copy = posts.slice();
    if (state.sort === "date_desc") {
      copy.sort((a, b) => b.date.localeCompare(a.date) || b.est_monthly_usd - a.est_monthly_usd);
    } else if (state.sort === "score_desc") {
      copy.sort((a, b) => b.score - a.score || b.comments - a.comments || b.est_monthly_usd - a.est_monthly_usd);
    } else {
      copy.sort((a, b) => b.est_monthly_usd - a.est_monthly_usd || b.date.localeCompare(a.date));
    }
    return copy;
  }

  function renderPlatformTabs() {
    const baseFiltered = getFilteredPosts(true);
    const counts = {};
    for (const p of baseFiltered) {
      counts[p.platform] = (counts[p.platform] || 0) + 1;
    }

    const tabs = [
      { key: "ALL", label: "All Platforms", count: baseFiltered.length, color: null },
      ...PLATFORM_ORDER.filter((pl) => state.allPosts.some((p) => p.platform === pl)).map((pl) => ({
        key: pl,
        label: pl,
        count: counts[pl] || 0,
        color: PLATFORM_COLORS[pl] || "#64748b",
      })),
    ];

    els.platformTabs.innerHTML = tabs
      .map(
        (t) => `
        <button class="platform-tab ${state.platform === t.key ? "active" : ""}" data-platform="${escapeHtml(t.key)}">
          ${t.color ? `<span class="tab-dot" style="background:${t.color}"></span>` : ""}
          <span>${escapeHtml(t.label)}</span>
          <span class="tab-count">${t.count}</span>
        </button>`
      )
      .join("");
  }

  function renderCard(post) {
    const color = PLATFORM_COLORS[post.platform] || "#64748b";
    const isSaved = state.savedIds.has(post.id);
    const eng = formatEngagement(post);
    const showSeparateAiPill = post.built_with_ai && post.category !== "AI / AI Wrapper";
    const catClass = post.category === "AI / AI Wrapper" ? "meta-pill ai-pill" : "meta-pill";
    return `
      <article class="post-card">
        <div class="card-top">
          <span class="revenue-badge" title="${escapeHtml(post.revenue)}">${escapeHtml(post.revenue)}</span>
          <div class="card-badges">
            ${showSeparateAiPill ? `<span class="meta-pill ai-pill">AI</span>` : ""}
            <span class="${catClass}">${escapeHtml(post.category)}</span>
          </div>
        </div>

        <div class="card-source-row">
          <span class="subplatform-label">
            <span class="subplatform-dot" style="background:${color}"></span>
            ${escapeHtml(post.platform)} &middot; ${escapeHtml(post.subplatform)}
          </span>
          <time datetime="${escapeHtml(post.date)}">${formatDate(post.date)}</time>
        </div>

        <h3 class="post-title">
          <a href="${escapeHtml(post.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(post.title)}</a>
        </h3>

        <p class="post-summary">${escapeHtml(post.summary)}</p>

        <div class="card-footer">
          <div class="footer-left">
            <span class="author-text" title="${escapeHtml(post.author)}">by ${escapeHtml(post.author)}</span>
            ${eng ? `<span>${escapeHtml(eng)}</span>` : ""}
          </div>
          <div class="footer-right">
            <button class="save-btn ${isSaved ? "saved" : ""}" data-save-id="${escapeHtml(post.id)}" title="${isSaved ? "Remove bookmark" : "Bookmark story"}">
              ${isSaved ? "★" : "☆"}
            </button>
            <a class="open-link" href="${escapeHtml(post.url)}" target="_blank" rel="noopener noreferrer">Open ↗</a>
          </div>
        </div>
      </article>
    `;
  }

  function renderRow(post) {
    const color = PLATFORM_COLORS[post.platform] || "#64748b";
    const isSaved = state.savedIds.has(post.id);
    const eng = formatEngagement(post);
    return `
      <article class="post-row">
        <div class="row-rev">
          <span class="revenue-badge">${escapeHtml(post.revenue)}</span>
          <span class="subplatform-label" style="font-size:0.74rem">
            <span class="subplatform-dot" style="background:${color}"></span>
            ${escapeHtml(post.subplatform)}
          </span>
        </div>
        <div class="row-main">
          <h3 class="post-title">
            <a href="${escapeHtml(post.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(post.title)}</a>
          </h3>
          <p class="post-summary">${escapeHtml(post.summary)}</p>
          <div class="row-meta-inline">
            <span>${formatDate(post.date)}</span>
            <span>&middot;</span>
            <span>by ${escapeHtml(post.author)}</span>
            <span>&middot;</span>
            <span>${escapeHtml(post.category)}</span>
            ${post.built_with_ai ? `<span class="meta-pill ai-pill">AI</span>` : ""}
            ${eng ? `<span>&middot; ${escapeHtml(eng)}</span>` : ""}
          </div>
        </div>
        <div class="row-actions">
          <button class="save-btn ${isSaved ? "saved" : ""}" data-save-id="${escapeHtml(post.id)}" title="Bookmark">
            ${isSaved ? "★" : "☆"}
          </button>
          <a class="open-link" href="${escapeHtml(post.url)}" target="_blank" rel="noopener noreferrer">Open ↗</a>
        </div>
      </article>
    `;
  }

  function renderContent() {
    renderPlatformTabs();
    const filtered = getFilteredPosts(false);
    els.statShowing.textContent = filtered.length;
    els.savedCount.textContent = state.savedIds.size;

    if (filtered.length === 0) {
      els.contentRoot.innerHTML = `
        <div class="empty-state">
          <h3>No matching stories</h3>
          <p>Try clearing your search query or toggling off one of the filters.</p>
        </div>
      `;
      return;
    }

    // Group strictly by platform order
    const platformsToShow =
      state.platform === "ALL"
        ? PLATFORM_ORDER.filter((pl) => filtered.some((p) => p.platform === pl))
        : [state.platform];

    const sectionsHtml = platformsToShow
      .map((pl) => {
        const items = sortPosts(filtered.filter((p) => p.platform === pl));
        if (!items.length) return "";
        const color = PLATFORM_COLORS[pl] || "#64748b";
        const bodyHtml =
          state.view === "list"
            ? `<div class="posts-list">${items.map(renderRow).join("")}</div>`
            : `<div class="posts-grid">${items.map(renderCard).join("")}</div>`;

        return `
          <section class="platform-section" id="platform-${pl.toLowerCase().replace(/[^a-z0-9]+/g, "-")}">
            <div class="platform-section-header">
              <div class="platform-heading">
                <span class="platform-badge-dot" style="background:${color}"></span>
                <h2>${escapeHtml(pl)}</h2>
              </div>
              <span class="platform-section-count">${items.length} ${items.length === 1 ? "story" : "stories"}</span>
            </div>
            ${bodyHtml}
          </section>
        `;
      })
      .join("");

    els.contentRoot.innerHTML = sectionsHtml;
  }

  function exportCsv() {
    const rows = sortPosts(getFilteredPosts(false));
    const headers = ["Platform", "Subplatform", "Date", "Title", "Author", "Reported Revenue", "Category", "AI Built/Product", "Summary", "URL"];
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const csv = [
      headers.join(","),
      ...rows.map((p) =>
        [
          p.platform,
          p.subplatform,
          p.date,
          p.title,
          p.author,
          p.revenue,
          p.category,
          p.built_with_ai ? "Yes" : "No",
          p.summary,
          p.url,
        ]
          .map(esc)
          .join(",")
      ),
    ].join("\r\n");

    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `profitable-founder-stories-${state.platform.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function bindEvents() {
    els.platformTabs.addEventListener("click", (e) => {
      const btn = e.target.closest(".platform-tab");
      if (!btn) return;
      state.platform = btn.dataset.platform;
      renderContent();
    });

    els.contentRoot.addEventListener("click", (e) => {
      const saveBtn = e.target.closest("[data-save-id]");
      if (!saveBtn) return;
      const id = saveBtn.dataset.saveId;
      if (state.savedIds.has(id)) {
        state.savedIds.delete(id);
      } else {
        state.savedIds.add(id);
      }
      localStorage.setItem("founderStories_saved", JSON.stringify([...state.savedIds]));
      renderContent();
    });

    els.searchInput.addEventListener("input", (e) => {
      state.search = e.target.value;
      renderContent();
    });

    els.categorySelect.addEventListener("change", (e) => {
      state.category = e.target.value;
      renderContent();
    });

    els.sortSelect.addEventListener("change", (e) => {
      state.sort = e.target.value;
      renderContent();
    });

    els.aiOnlyToggle.addEventListener("click", () => {
      state.aiOnly = !state.aiOnly;
      els.aiOnlyToggle.setAttribute("aria-pressed", String(state.aiOnly));
      renderContent();
    });

    els.savedOnlyToggle.addEventListener("click", () => {
      state.savedOnly = !state.savedOnly;
      els.savedOnlyToggle.setAttribute("aria-pressed", String(state.savedOnly));
      renderContent();
    });

    els.viewCardsBtn.addEventListener("click", () => {
      state.view = "cards";
      els.viewCardsBtn.classList.add("active");
      els.viewListBtn.classList.remove("active");
      els.viewCardsBtn.setAttribute("aria-pressed", "true");
      els.viewListBtn.setAttribute("aria-pressed", "false");
      renderContent();
    });

    els.viewListBtn.addEventListener("click", () => {
      state.view = "list";
      els.viewListBtn.classList.add("active");
      els.viewCardsBtn.classList.remove("active");
      els.viewListBtn.setAttribute("aria-pressed", "true");
      els.viewCardsBtn.setAttribute("aria-pressed", "false");
      renderContent();
    });

    els.exportCsvBtn.addEventListener("click", exportCsv);

    els.themeToggle.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      applyTheme(current === "dark" ? "light" : "dark");
    });
  }

  async function init() {
    initTheme();
    bindEvents();
    try {
      const data = await loadData();
      state.allPosts = data.posts || [];

      // Populate stats
      els.statTotal.textContent = state.allPosts.length;
      els.statPlatforms.textContent = new Set(state.allPosts.map((p) => p.platform)).size;
      els.statAi.textContent = state.allPosts.filter((p) => p.built_with_ai).length;

      // Populate category dropdown
      const cats = [...new Set(state.allPosts.map((p) => p.category))].sort();
      for (const c of cats) {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        els.categorySelect.appendChild(opt);
      }

      renderContent();
    } catch (err) {
      els.contentRoot.innerHTML = `
        <div class="empty-state">
          <h3>Could not load dataset</h3>
          <p>${escapeHtml(err.message)}</p>
        </div>
      `;
    }
  }

  init();
})();
