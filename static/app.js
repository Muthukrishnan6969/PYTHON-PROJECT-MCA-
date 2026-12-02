(() => {
  "use strict";

  // 1. Responsive Navbar (inline when wide, popover when narrow)
  const header = document.getElementById("site-header");
  const headerInner = document.getElementById("header-inner");
  const siteMenu = document.getElementById("site-menu");

  if (header && headerInner && siteMenu) {
    let lastWidth = header.clientWidth;

    const updateNavLayout = () => {
      const wasOpen =
        typeof siteMenu.matches === "function" &&
        siteMenu.matches(":popover-open");
      header.classList.add("is-measuring", "is-wide");
      siteMenu.removeAttribute("popover");

      const fitsInline = headerInner.scrollWidth <= headerInner.clientWidth;
      header.classList.toggle("is-wide", fitsInline);

      if (!fitsInline) {
        siteMenu.setAttribute("popover", "auto");
        if (wasOpen && typeof siteMenu.showPopover === "function") {
          try {
            siteMenu.showPopover();
          } catch (_) {
            // Ignore if popover API is unavailable
          }
        }
      }

      requestAnimationFrame(() => {
        header.classList.remove("is-measuring");
      });
    };

    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(() => {
        const currentWidth = header.clientWidth;
        const isWide = header.classList.contains("is-wide");
        if (isWide || currentWidth > lastWidth) {
          updateNavLayout();
        }
        lastWidth = currentWidth;
      });
      ro.observe(header);
      ro.observe(siteMenu);
    }
    updateNavLayout();
  }

  // 2. Consistent ARIA sync for :user-invalid
  const linkError = (el, shown) => {
    const errorId = el.dataset.error;
    if (!errorId) return;
    const ids = (el.getAttribute("aria-describedby") || "")
      .split(/\s+/)
      .filter((id) => id && id !== errorId);
    if (shown) ids.push(errorId);
    if (ids.length) el.setAttribute("aria-describedby", ids.join(" "));
    else el.removeAttribute("aria-describedby");
  };

  const supportsUserInvalid = (() => {
    try {
      return CSS.supports("selector(:user-invalid)");
    } catch (_) {
      return false;
    }
  })();

  const dirtyFields = new WeakSet();
  const syncAria = (el, fromBlurOrInvalid = false) => {
    if (!el.matches || !el.matches("input, select, textarea")) return;
    let invalid = false;
    if (supportsUserInvalid) {
      invalid = el.matches(":user-invalid");
    } else if (fromBlurOrInvalid || dirtyFields.has(el)) {
      invalid = !el.validity.valid;
      el.classList.toggle("user-invalid-fallback", invalid);
    }
    el.setAttribute("aria-invalid", invalid ? "true" : "false");
    linkError(el, invalid);
  };

  document.querySelectorAll("input, select, textarea").forEach((el) => {
    el.setAttribute("aria-invalid", "false");
  });

  document.addEventListener(
    "blur",
    (e) => {
      dirtyFields.add(e.target);
      syncAria(e.target, true);
    },
    true
  );
  document.addEventListener("input", (e) => {
    if (e.target.hasAttribute("aria-invalid")) syncAria(e.target, false);
  });
  document.addEventListener(
    "invalid",
    (e) => {
      dirtyFields.add(e.target);
      syncAria(e.target, true);
    },
    true
  );

  // 3. Blueprint Editor: live sum check and dynamic topic row
  const bpForm = document.getElementById("blueprint-form");
  if (bpForm) {
    const totalInput = document.getElementById("bp-total");
    const topicContainer = document.getElementById("topic-targets-container");
    const addTopicBtn = document.getElementById("add-topic-row-btn");
    const topicSumEl = document.getElementById("topic-sum-indicator");
    const diffSumEl = document.getElementById("diff-sum-indicator");

    const updateBlueprintSums = () => {
      const targetTotal = parseInt(totalInput?.value || "0", 10) || 0;

      let topicSum = 0;
      bpForm.querySelectorAll(".topic-mark-input").forEach((inp) => {
        topicSum += parseInt(inp.value || "0", 10) || 0;
      });
      if (topicSumEl) {
        topicSumEl.textContent = `Topic sum: ${topicSum} / ${targetTotal}`;
        topicSumEl.classList.toggle("sum-ok", topicSum === targetTotal);
        topicSumEl.classList.toggle("sum-mismatch", topicSum !== targetTotal);
      }

      let diffSum = 0;
      bpForm.querySelectorAll(".diff-mark-input").forEach((inp) => {
        diffSum += parseInt(inp.value || "0", 10) || 0;
      });
      if (diffSumEl) {
        diffSumEl.textContent = `Difficulty sum: ${diffSum} / ${targetTotal}`;
        diffSumEl.classList.toggle("sum-ok", diffSum === targetTotal);
        diffSumEl.classList.toggle("sum-mismatch", diffSum !== targetTotal);
      }
    };

    if (addTopicBtn && topicContainer) {
      addTopicBtn.addEventListener("click", () => {
        const row = document.createElement("div");
        row.className = "target-row topic-target-row";
        row.innerHTML = `
          <div class="field">
            <label>Topic Name</label>
            <input type="text" name="topic_name" placeholder="e.g. Operating Systems" required>
          </div>
          <div class="field">
            <label>Target Marks</label>
            <input type="number" name="topic_marks" class="topic-mark-input" min="0" step="1" value="0" required>
          </div>
        `;
        topicContainer.appendChild(row);
        updateBlueprintSums();
      });
    }

    bpForm.addEventListener("input", updateBlueprintSums);
    updateBlueprintSums();
  }

  // 4. Paper Builder: running marks total & save-before-check state
  const builderForm = document.getElementById("paper-builder-form");
  if (builderForm) {
    const checkboxes = builderForm.querySelectorAll(".paper-q-checkbox");
    const runningValueEl = document.getElementById("running-total-value");
    const unsavedBadge = document.getElementById("unsaved-badge");
    const checkLink = document.getElementById("open-blueprint-check-link");
    const saveAndCheckBtn = document.getElementById("save-and-check-btn");
    const nameInput = document.getElementById("paper-name");
    const bpSelect = document.getElementById("paper-blueprint");

    const initialChecked = new Set(
      Array.from(checkboxes)
        .filter((cb) => cb.checked)
        .map((cb) => cb.value)
    );
    const initialName = nameInput ? nameInput.value : "";
    const initialBp = bpSelect ? bpSelect.value : "";

    const updateBuilderState = () => {
      let total = 0;
      let dirty =
        (nameInput && nameInput.value !== initialName) ||
        (bpSelect && bpSelect.value !== initialBp);

      checkboxes.forEach((cb) => {
        const tr = cb.closest("tr");
        if (tr) tr.classList.toggle("row-selected", cb.checked);
        if (cb.checked) {
          total += parseInt(cb.dataset.marks || "0", 10) || 0;
        }
        if (cb.checked !== initialChecked.has(cb.value)) {
          dirty = true;
        }
      });

      if (runningValueEl) runningValueEl.textContent = String(total);
      if (unsavedBadge) unsavedBadge.hidden = !dirty;
      if (checkLink) checkLink.hidden = dirty;
      if (saveAndCheckBtn) saveAndCheckBtn.hidden = !dirty;
    };

    builderForm.addEventListener("change", updateBuilderState);
    if (nameInput) nameInput.addEventListener("input", updateBuilderState);
    updateBuilderState();
  }

  // 5. Results & What-If Question Swaps: interactive non-destructive preview
  const previewDataEl = document.getElementById("swap-previews-data");
  const comparisonTable = document.getElementById("comparison-table");
  if (previewDataEl && comparisonTable) {
    let previews = [];
    try {
      previews = JSON.parse(previewDataEl.textContent || "[]");
    } catch (_) {
      previews = [];
    }

    const previewBanner = document.getElementById("preview-banner");
    const previewLabelEl = document.getElementById("preview-swap-label");
    const clearBtn = document.getElementById("clear-preview-btn");
    const previewCols = comparisonTable.querySelectorAll(".preview-col");
    const swapCards = document.querySelectorAll(".swap-card");

    const clearPreview = () => {
      previewCols.forEach((col) => {
        col.hidden = true;
      });
      comparisonTable.querySelectorAll("tbody tr").forEach((tr) => {
        tr.classList.remove("row-preview-worsened");
        const valCell = tr.querySelector(".preview-after-val");
        const statusCell = tr.querySelector(".preview-after-status");
        if (valCell) valCell.textContent = "—";
        if (statusCell) statusCell.textContent = "—";
      });
      swapCards.forEach((card) => card.classList.remove("is-previewing"));
      if (previewBanner) previewBanner.hidden = true;
    };

    const applyPreview = (index) => {
      const preview = previews.find((p) => p.index === index);
      if (!preview) return;

      clearPreview();
      previewCols.forEach((col) => {
        col.hidden = false;
      });

      const worsenedSet = new Set(preview.worsened_keys || []);

      comparisonTable.querySelectorAll("tbody tr").forEach((tr) => {
        const key = tr.dataset.rowKey;
        const afterInfo = preview.after_rows[key];
        const valCell = tr.querySelector(".preview-after-val");
        const statusCell = tr.querySelector(".preview-after-status");

        if (afterInfo && valCell && statusCell) {
          valCell.textContent = String(afterInfo.actual);

          const badge = document.createElement("span");
          badge.className = "row-status ";
          if (afterInfo.is_match) {
            badge.className += "status-match";
          } else if (afterInfo.status.startsWith("Short")) {
            badge.className += "status-short";
          } else {
            badge.className += "status-over";
          }
          badge.textContent = afterInfo.status;

          statusCell.textContent = "";
          statusCell.appendChild(badge);

          if (worsenedSet.has(key)) {
            tr.classList.add("row-preview-worsened");
            const warn = document.createElement("span");
            warn.className = "worsened-badge";
            warn.textContent = "Gets worse";
            statusCell.appendChild(warn);
          }
        }
      });

      const activeCard = document.querySelector(
        `.swap-card[data-swap-index="${index}"]`
      );
      if (activeCard) activeCard.classList.add("is-previewing");

      if (previewLabelEl) {
        previewLabelEl.textContent = `Option ${index + 1} (${preview.label})`;
      }
      if (previewBanner) previewBanner.hidden = false;
    };

    document.querySelectorAll(".preview-swap-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = parseInt(btn.dataset.swapIndex || "-1", 10);
        applyPreview(idx);
      });
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", clearPreview);
    }
  }
})();
