(function () {
  function qs(sel) {
    return document.querySelector(sel);
  }

  function toast(msg, isError) {
    var el = qs("#toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    if (isError) el.classList.add("error");
    else el.classList.remove("error");
    window.setTimeout(function () {
      el.classList.remove("show");
    }, 3500);
  }

  async function postJson(url) {
    var resp = await fetch(url, { method: "POST", headers: { "Accept": "application/json" } });
    var data = await resp.json().catch(function () { return null; });
    return { ok: resp.ok, data: data };
  }

  async function handleIngest() {
    var btn = qs("#btnIngest");
    if (!btn) return;
    btn.disabled = true;
    btn.textContent = "Ingesting...";
    try {
      var res = await postJson("/ingest/run");
      try { console.debug("/ingest/run response", res); } catch (_) {}
      if (!res.ok || !res.data || res.data.ok === false) {
        var err = (res.data && (res.data.error || res.data.detail)) || "ingest failed";
        toast("Ingest failed: " + err, true);
      } else {
        toast(
          "Ingest complete (" + (res.data.source || "?") + "): inserted " + res.data.inserted + ", skipped " + res.data.skipped_existing,
          false
        );
      }
    } catch (e) {
      toast("Ingest failed: " + String(e), true);
    } finally {
      window.setTimeout(function () {
        window.location.reload();
      }, 1500);
    }
  }

  async function handleReport(windowKey) {
    var url = "/reports/" + windowKey;
    try {
      var empty = qs("#reportEmpty");
      var loading = qs("#reportLoading");
      var container = qs("#reportContainer");
      if (empty) empty.style.display = "none";
      if (loading) loading.style.display = "block";
      if (container) container.innerHTML = "";

      var res = await postJson(url);
      try { console.debug(url + " response", res); } catch (_) {}
      if (!res.ok || !res.data || res.data.ok === false) {
        var err = (res.data && (res.data.error || res.data.detail)) || "report failed";
        if (loading) loading.style.display = "none";
        if (empty) {
          empty.textContent = "Could not generate report. " + err;
          empty.style.display = "block";
        }
        toast("Report error: " + err, true);
        return;
      }
      if (res.data.report_url) {
        var reportResp = await fetch(res.data.report_url, { method: "GET" });
        var html = await reportResp.text();

        if (res.data && res.data.openai_configured === false) {
          try { console.warn("OpenAI summaries disabled: missing KNOWLEDGE_HUB_OPENAI_API_KEY"); } catch (_) {}
        }

        var styleMatch = html.match(/<style[^>]*>([\s\S]*?)<\/style>/i);
        var bodyMatch = html.match(/<body[^>]*>([\s\S]*?)<\/body>/i);
        var styleText = styleMatch ? styleMatch[1] : "";
        var bodyHtml = bodyMatch ? bodyMatch[1] : html;

        if (styleText) {
          // Scope report CSS so it does not affect the dashboard (e.g. .wrap collisions).
          styleText = styleText.replace(/(^|\})\s*([^{@}][^{]*?)\s*\{/g, function (m, p1, sel) {
            var selectors = sel
              .split(",")
              .map(function (s) {
                s = s.trim();
                if (!s) return s;
                if (s.startsWith(".kh-report")) return s;
                if (s.startsWith("@")) return s;
                return ".kh-report " + s;
              })
              .join(", ");
            return p1 + " " + selectors + " {";
          });
        }

        if (container) {
          container.innerHTML =
            "<div class=\"kh-report\">" +
            (styleText ? "<style>" + styleText + "</style>" : "") +
            bodyHtml +
            "</div>";
        }
        if (loading) loading.style.display = "none";
        toast("Report generated.", false);
      } else {
        if (loading) loading.style.display = "none";
        if (empty) empty.style.display = "block";
        toast("Report request received (" + windowKey + ").", false);
      }
    } catch (e) {
      var loading2 = qs("#reportLoading");
      var empty2 = qs("#reportEmpty");
      if (loading2) loading2.style.display = "none";
      if (empty2) {
        empty2.textContent = "Could not generate report. " + String(e);
        empty2.style.display = "block";
      }
      toast("Report error: " + String(e), true);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var ingestBtn = qs("#btnIngest");
    if (ingestBtn) ingestBtn.addEventListener("click", handleIngest);

    document.querySelectorAll("[data-report-window]").forEach(function (el) {
      el.addEventListener("click", function () {
        document.querySelectorAll(".tab").forEach(function (t) {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        el.classList.add("active");
        el.setAttribute("aria-selected", "true");

        handleReport(el.getAttribute("data-report-window"));
      });
    });

    // Load default tab on first paint.
    var def = document.querySelector('[data-default-tab="true"]');
    if (def) {
      window.setTimeout(function () {
        def.click();
      }, 0);
    }
  });

  function openPdfModal(arxivId, externalUrl) {
    var modal = qs("#pdfModal");
    var frame = qs("#pdfFrame");
    var loading = qs("#pdfLoading");
    var ext = qs("#pdfExternal");
    var title = qs("#pdfTitle");
    if (!modal || !frame) return;

    if (title) title.textContent = "Paper PDF" + (arxivId ? " - " + arxivId : "");
    if (loading) loading.classList.add("show");

    // Reset iframe to force load events.
    frame.onload = function () {
      try { if (loading) loading.classList.remove("show"); } catch (_) {}
    };
    frame.onerror = function () {
      try { if (loading) loading.classList.remove("show"); } catch (_) {}
    };

    frame.src = "/papers/pdf/" + encodeURIComponent(arxivId);

    if (ext) {
      ext.href = externalUrl || ("https://arxiv.org/abs/" + encodeURIComponent(arxivId));
    }

    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
  }

  function closePdfModal() {
    var modal = qs("#pdfModal");
    var frame = qs("#pdfFrame");
    var loading = qs("#pdfLoading");
    if (!modal) return;
    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
    if (frame) frame.src = "about:blank";
    if (loading) loading.classList.remove("show");
    document.body.classList.remove("modal-open");
  }

  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t) return;

    if (t && t.id === "pdfClose") {
      e.preventDefault();
      closePdfModal();
      return;
    }

    if (t && t.getAttribute && t.getAttribute("data-close") === "true") {
      closePdfModal();
      return;
    }

    // Delegate PDF open from report content.
    if (t && t.classList && t.classList.contains("pdf-btn")) {
      e.preventDefault();
      var arxivId = t.getAttribute("data-arxiv-id");
      var ext = null;
      try {
        // Find "Open externally" anchor in the same paper card.
        var paper = t.closest(".paper");
        if (paper) {
          var a = paper.querySelector("a.ext");
          if (a) ext = a.getAttribute("href");
        }
      } catch (_) {}
      openPdfModal(arxivId, ext);
      return;
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closePdfModal();
  });
})();
