window.JovacAPI = (() => {
  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = { error: `Server returned HTTP ${response.status}` };
    }
    return { ok: response.ok, status: response.status, data };
  }

  return {
    health() {
      return requestJson("/api/health");
    },
    modelStatus(model) {
      const qs = model ? `?model=${encodeURIComponent(model)}` : "";
      return requestJson(`/api/model-status${qs}`);
    },
    analyze({ code, filename, language }) {
      return requestJson("/api/analyze", {
        method: "POST",
        body: JSON.stringify({ code, filename, language }),
      });
    },
    generateComments({ code, filename, language, style, model }) {
      return requestJson("/api/generate-comments", {
        method: "POST",
        body: JSON.stringify({ code, filename, language, style, model }),
      });
    },
    validate({ original_code, generated_code, language, filename, allow_docstrings }) {
      return requestJson("/api/validate", {
        method: "POST",
        body: JSON.stringify({
          original_code,
          generated_code,
          language,
          filename,
          allow_docstrings,
        }),
      });
    },
  };
})();
