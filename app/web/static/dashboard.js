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
      if (!res.ok || !res.data || res.data.ok === false) {
        var err = (res.data && (res.data.error || res.data.detail)) || "ingest failed";
        toast("Ingest failed: " + err, true);
      } else {
        toast("Ingest complete: inserted " + res.data.inserted + ", skipped " + res.data.skipped_existing, false);
      }
    } catch (e) {
      toast("Ingest failed: " + String(e), true);
    } finally {
      window.setTimeout(function () {
        window.location.reload();
      }, 600);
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
})();
