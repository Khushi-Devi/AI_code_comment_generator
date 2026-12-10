(() => {
  const MONACO_LANG_MAP = {
    python: "python",
    java: "java",
    c: "c",
    cpp: "cpp",
    javascript: "javascript",
  };

  const EXT_MAP = {
    python: ".py",
    java: ".java",
    c: ".c",
    cpp: ".cpp",
    javascript: ".js",
  };

  const state = {
    files: [...window.JOVAC_SAMPLES],
    activeFilename: window.JOVAC_SAMPLES[0].filename,
    code: window.JOVAC_SAMPLES[0].code,
    detectedLanguage: "python",
    lastAnalysis: null,
    lastGeneration: null,
    lastValidation: null,
    diffMode: false,
    monacoReady: false,
    editor: null,
    outputEditor: null,
    diffEditor: null,
    settings: {
      model: "qwen2.5-coder:3b",
      fontSize: 13,
      wordWrap: false,
    },
  };

  const el = {
    currentFilename: document.getElementById("current-filename"),
    explorerSelected: document.getElementById("explorer-selected-file"),
    editorTabName: document.getElementById("editor-tab-name"),
    editorLangPill: document.getElementById("editor-lang-pill"),
    syntaxPill: document.getElementById("syntax-pill"),
    fileList: document.getElementById("file-list"),
    languageSelect: document.getElementById("language-select"),
    styleSelect: document.getElementById("style-select"),
    analyzeBtn: document.getElementById("analyze-btn"),
    generateBtn: document.getElementById("generate-btn"),
    generateSpinner: document.getElementById("generate-spinner"),
    generateBtnLabel: document.getElementById("generate-btn-label"),
    explorerPanel: document.getElementById("explorer-panel"),
    analysisPanel: document.getElementById("analysis-panel"),
    actExplorer: document.getElementById("act-explorer"),
    actAnalysis: document.getElementById("act-analysis"),
    actSettings: document.getElementById("act-settings"),
    settingsTopBtn: document.getElementById("settings-top-btn"),
    settingsModal: document.getElementById("settings-modal"),
    closeSettingsBtn: document.getElementById("close-settings-btn"),
    saveSettingsBtn: document.getElementById("save-settings-btn"),
    refreshOllamaBtn: document.getElementById("refresh-ollama-btn"),
    settingModel: document.getElementById("setting-model"),
    settingFontSize: document.getElementById("setting-fontsize"),
    settingWordWrap: document.getElementById("setting-wordwrap"),
    modalEndpoint: document.getElementById("modal-endpoint"),
    modalConnection: document.getElementById("modal-connection"),
    modalModelReady: document.getElementById("modal-model-ready"),
    modalModelError: document.getElementById("modal-model-error"),
    newFileBtn: document.getElementById("new-file-btn"),
    uploadFileBtn: document.getElementById("upload-file-btn"),
    fileUploadInput: document.getElementById("file-upload-input"),
    fallbackEditor: document.getElementById("fallback-editor"),
    monacoContainer: document.getElementById("monaco-editor-container"),
    outputEmptyState: document.getElementById("output-empty-state"),
    outputEditorContainer: document.getElementById("output-editor-container"),
    diffEditorContainer: document.getElementById("diff-editor-container"),
    outputBanner: document.getElementById("output-banner"),
    toggleDiffBtn: document.getElementById("toggle-diff-btn"),
    revalidateBtn: document.getElementById("revalidate-btn"),
    copyOutputBtn: document.getElementById("copy-output-btn"),
    downloadOutputBtn: document.getElementById("download-output-btn"),
    analysisReportContent: document.getElementById("analysis-report-content"),
    validationContent: document.getElementById("validation-content"),
    ollamaStatusDot: document.getElementById("ollama-status-dot"),
    ollamaStatusText: document.getElementById("ollama-status-text"),
    cursorPosition: document.getElementById("cursor-position"),
    statusIntegrity: document.getElementById("status-integrity"),
    metricLanguage: document.getElementById("metric-language"),
    metricComplexity: document.getElementById("metric-complexity"),
    metricNesting: document.getElementById("metric-nesting"),
    metricPriority: document.getElementById("metric-priority"),
    metricFunctions: document.getElementById("metric-functions"),
    metricClasses: document.getElementById("metric-classes"),
    metricLoops: document.getElementById("metric-loops"),
    metricBranches: document.getElementById("metric-branches"),
    priorityBadge: document.getElementById("analysis-priority-badge"),
    listFunctions: document.getElementById("list-functions"),
    listClasses: document.getElementById("list-classes"),
    listControlFlow: document.getElementById("list-control-flow"),
    listSignals: document.getElementById("list-signals"),
  };

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getEditorCode() {
    if (state.monacoReady && state.editor) {
      return state.editor.getValue();
    }
    return el.fallbackEditor.value;
  }

  function setEditorCode(code, language) {
    state.code = code;
    if (state.monacoReady && state.editor) {
      const model = state.editor.getModel();
      if (model) {
        monaco.editor.setModelLanguage(model, MONACO_LANG_MAP[language] || "plaintext");
      }
      state.editor.setValue(code);
    } else {
      el.fallbackEditor.value = code;
    }
  }

  function updateEditorLanguage(language) {
    state.detectedLanguage = language;
    el.editorLangPill.textContent = language;
    if (state.monacoReady && state.editor) {
      const model = state.editor.getModel();
      if (model) {
        monaco.editor.setModelLanguage(model, MONACO_LANG_MAP[language] || "plaintext");
      }
    }
  }

  function showBanner(message, isError = false) {
    if (!message) {
      el.outputBanner.classList.add("hidden");
      el.outputBanner.textContent = "";
      return;
    }
    el.outputBanner.textContent = message;
    el.outputBanner.className = `output-banner ${isError ? "error" : "info"}`;
  }

  function switchBottomTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });
    document.querySelectorAll(".tab-pane").forEach((pane) => {
      pane.classList.toggle("active", pane.id === `tab-${tabName}`);
    });
    if (tabName === "commented" && state.monacoReady) {
      if (state.diffMode && state.diffEditor) state.diffEditor.layout();
      else if (state.outputEditor) state.outputEditor.layout();
    }
  }

  function renderFileList() {
    el.fileList.innerHTML = "";
    state.files.forEach((f) => {
      const li = document.createElement("li");
      li.className = `file-item ${f.filename === state.activeFilename ? "active" : ""}`;
      li.innerHTML = `<span>${escapeHtml(f.filename)}</span><span class="file-lang-tag">${escapeHtml(f.language || "auto")}</span>`;
      li.addEventListener("click", () => selectFile(f.filename));
      el.fileList.appendChild(li);
    });
  }

  function selectFile(filename) {
    // Save current edits back to active file entry
    const current = state.files.find((f) => f.filename === state.activeFilename);
    if (current) {
      current.code = getEditorCode();
    }

    const target = state.files.find((f) => f.filename === filename);
    if (!target) return;

    state.activeFilename = target.filename;
    el.currentFilename.textContent = target.filename;
    el.explorerSelected.textContent = target.filename;
    el.editorTabName.textContent = target.filename;
    el.languageSelect.value = "auto";

    setEditorCode(target.code, target.language || "python");
    clearGenerationOutput();
    renderFileList();
    runAnalyze();
  }

  function clearGenerationOutput() {
    state.lastGeneration = null;
    state.lastValidation = null;
    state.diffMode = false;
    el.toggleDiffBtn.classList.remove("active");
    el.toggleDiffBtn.disabled = true;
    el.revalidateBtn.disabled = true;
    el.copyOutputBtn.disabled = true;
    el.downloadOutputBtn.disabled = true;
    el.outputEmptyState.classList.remove("hidden");
    el.outputEditorContainer.classList.add("hidden");
    el.diffEditorContainer.classList.add("hidden");
    el.statusIntegrity.textContent = "Integrity: Not Run";
    showBanner(null);
  }

  function renderAnalysisPanel(data) {
    state.lastAnalysis = data;
    updateEditorLanguage(data.language);

    const cx = data.complexity;
    el.metricLanguage.textContent = `${data.language} (${data.detection_source})`;
    el.metricComplexity.textContent = String(cx.cyclomatic_complexity);
    el.metricNesting.textContent = String(cx.max_nesting_depth);
    el.metricPriority.textContent = `${data.overall_comment_priority.toUpperCase()} (${data.overall_comment_score})`;
    el.metricFunctions.textContent = String(cx.function_count);
    el.metricClasses.textContent = String(cx.class_count);
    el.metricLoops.textContent = String(cx.loop_count);
    el.metricBranches.textContent = String(cx.branch_count);

    el.priorityBadge.textContent = data.overall_comment_priority.toUpperCase();
    el.priorityBadge.className = `priority-badge ${data.overall_comment_priority}`;

    if (data.syntax_valid) {
      el.syntaxPill.textContent = "Syntax: Valid";
      el.syntaxPill.className = "status-pill ok";
    } else {
      el.syntaxPill.textContent = `Syntax: ${data.syntax_errors.length} Error(s)`;
      el.syntaxPill.className = "status-pill err";
    }

    // Functions
    if (data.functions.length === 0) {
      el.listFunctions.innerHTML = `<li class="muted-item">None detected</li>`;
    } else {
      el.listFunctions.innerHTML = data.functions
        .map((fn) => {
          const rec = fn.is_recursive ? " · recursive" : "";
          const prefix = fn.class_name ? `${fn.class_name}.` : "";
          return `<li class="structure-item">
            <div class="structure-item-head"><span>${escapeHtml(prefix + fn.name)}()</span><span>L${fn.start_line}-${fn.end_line}</span></div>
            <div class="structure-item-sub">CC: ${fn.cyclomatic_complexity} · Depth: ${fn.max_nesting_depth}${rec}</div>
          </li>`;
        })
        .join("");
    }

    // Classes
    if (data.classes.length === 0) {
      el.listClasses.innerHTML = `<li class="muted-item">None detected</li>`;
    } else {
      el.listClasses.innerHTML = data.classes
        .map(
          (cls) => `<li class="structure-item">
            <div class="structure-item-head"><span>${escapeHtml(cls.name)}</span><span>L${cls.start_line}-${cls.end_line}</span></div>
            <div class="structure-item-sub">Methods: ${cls.methods.length ? escapeHtml(cls.methods.join(", ")) : "none"}</div>
          </li>`
        )
        .join("");
    }

    // Loops & Branches
    const cfItems = [
      ...data.loops.map((l) => ({ tag: `loop:${l.kind}`, line: l.start_line, depth: l.nesting_depth, text: l.condition })),
      ...data.branches.map((b) => ({ tag: `branch:${b.kind}`, line: b.start_line, depth: b.nesting_depth, text: b.condition })),
    ].sort((a, b) => a.line - b.line);

    if (cfItems.length === 0) {
      el.listControlFlow.innerHTML = `<li class="muted-item">None detected</li>`;
    } else {
      el.listControlFlow.innerHTML = cfItems
        .slice(0, 14)
        .map(
          (item) => `<li class="structure-item">
            <div class="structure-item-head"><span>${escapeHtml(item.tag)}</span><span>L${item.line} · D${item.depth}</span></div>
            <div class="structure-item-sub mono">${escapeHtml(item.text || "--")}</div>
          </li>`
        )
        .join("");
    }

    // Algorithmic Signals
    if (data.algorithmic_signals.length === 0) {
      el.listSignals.innerHTML = `<li class="muted-item">No specialized algorithmic signals</li>`;
    } else {
      el.listSignals.innerHTML = data.algorithmic_signals
        .map(
          (s) => `<li class="structure-item">
            <div class="structure-item-head"><span>${escapeHtml(s.kind.replace(/_/g, " "))}</span><span>L${s.line}</span></div>
            <div class="structure-item-sub">${escapeHtml(s.detail)}</div>
          </li>`
        )
        .join("");
    }

    renderAnalysisReportTab(data, state.lastGeneration);
  }

  function renderAnalysisReportTab(data, genData) {
    const targetsRows = data.comment_targets.length
      ? data.comment_targets
          .map(
            (t) => `<tr>
              <td class="mono">L${t.line_number}-${t.end_line}</td>
              <td>${escapeHtml(t.target_type)}</td>
              <td class="mono">${escapeHtml(t.name)}</td>
              <td>${escapeHtml(t.priority.toUpperCase())} (${t.score})</td>
              <td>${escapeHtml(t.reasons.join("; "))}</td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted-item">No targets identified.</td></tr>`;

    let redundancyHtml = "";
    if (genData) {
      const rej = genData.rejected_redundant || [];
      redundancyHtml = `<div class="report-section">
        <h4>Comment Filtering Summary (${genData.suggestions_applied} applied, ${rej.length} filtered as redundant)</h4>
        ${
          rej.length
            ? `<table class="report-table">
                <thead><tr><th>Line</th><th>Filtered Comment</th><th>Reason</th></tr></thead>
                <tbody>${rej
                  .map(
                    (r) => `<tr><td class="mono">L${r.line}</td><td class="mono">${escapeHtml(r.text)}</td><td>${escapeHtml(r.reason)}</td></tr>`
                  )
                  .join("")}</tbody>
              </table>`
            : `<p class="muted-item">All AI suggestions passed the redundancy filter.</p>`
        }
      </div>`;
    }

    const syntaxSection = !data.syntax_valid
      ? `<div class="report-section">
          <h4>Syntax Errors</h4>
          <ul>${data.syntax_errors
            .map((e) => `<li class="error-text mono">Line ${e.line}:${e.column} — ${escapeHtml(e.message)}</li>`)
            .join("")}</ul>
        </div>`
      : "";

    el.analysisReportContent.innerHTML = `
      <div class="report-section">
        <h4>Structural Summary</h4>
        <p>${escapeHtml(data.summary)}</p>
      </div>
      ${syntaxSection}
      <div class="report-section">
        <h4>Comment-Need Scoring Targets</h4>
        <table class="report-table">
          <thead><tr><th>Span</th><th>Kind</th><th>Symbol</th><th>Priority</th><th>Structural &amp; Algorithmic Reasons</th></tr></thead>
          <tbody>${targetsRows}</tbody>
        </table>
      </div>
      ${redundancyHtml}
    `;
  }

  function renderValidationTab(validation) {
    state.lastValidation = validation;
    const statusLabel = validation.valid ? "VERIFIED PASS" : "VALIDATION FAILED";
    el.statusIntegrity.textContent = validation.valid
      ? `Integrity: Verified (${validation.original_token_count} tokens)`
      : "Integrity: FAILED";

    const checksHtml = (validation.checks || [])
      .map(
        (c) => `<tr>
          <td>${escapeHtml(c.name)}</td>
          <td>${c.passed ? "PASS" : "FAIL"}</td>
          <td>${escapeHtml(c.detail)}</td>
        </tr>`
      )
      .join("");

    const errorsHtml = (validation.errors || []).length
      ? `<div class="report-section"><h4>Errors</h4><ul>${validation.errors
          .map((e) => `<li class="error-text">${escapeHtml(e)}</li>`)
          .join("")}</ul></div>`
      : "";

    const warningsHtml = (validation.warnings || []).length
      ? `<div class="report-section"><h4>Warnings</h4><ul>${validation.warnings
          .map((w) => `<li>${escapeHtml(w)}</li>`)
          .join("")}</ul></div>`
      : "";

    el.validationContent.innerHTML = `
      <div class="report-section">
        <h4>Integrity Status: ${statusLabel}</h4>
        <p>Language: <span class="mono">${escapeHtml(validation.language)}</span> · Syntax Valid: <strong>${validation.syntax_valid}</strong> · Executable Integrity: <strong>${validation.integrity_valid}</strong> · Tokens: ${validation.original_token_count} original / ${validation.generated_token_count} generated</p>
        <p class="setting-hint" style="margin-top:6px;">${escapeHtml(validation.notes || "")}</p>
      </div>
      ${errorsHtml}
      ${warningsHtml}
      <div class="report-section">
        <h4>Validation Checks</h4>
        <table class="report-table">
          <thead><tr><th>Check</th><th>Result</th><th>Detail</th></tr></thead>
          <tbody>${checksHtml}</tbody>
        </table>
      </div>
    `;
  }

  function renderCommentedCodeOutput(genData) {
    state.lastGeneration = genData;
    el.outputEmptyState.classList.add("hidden");
    el.toggleDiffBtn.disabled = false;
    el.revalidateBtn.disabled = false;
    el.copyOutputBtn.disabled = false;
    el.downloadOutputBtn.disabled = false;

    const monacoLang = MONACO_LANG_MAP[genData.language] || "plaintext";

    if (state.monacoReady) {
      if (state.outputEditor) {
        const outModel = state.outputEditor.getModel();
        if (outModel) monaco.editor.setModelLanguage(outModel, monacoLang);
        state.outputEditor.setValue(genData.commented_code);
      }
      if (state.diffEditor) {
        state.diffEditor.setModel({
          original: monaco.editor.createModel(genData.original_code, monacoLang),
          modified: monaco.editor.createModel(genData.commented_code, monacoLang),
        });
      }
      updateOutputViewMode();
    } else {
      el.outputEditorContainer.classList.remove("hidden");
      el.outputEditorContainer.innerHTML = `<pre class="fallback-editor" style="overflow:auto;">${escapeHtml(genData.commented_code)}</pre>`;
    }

    if (genData.analysis) renderAnalysisPanel(genData.analysis);
    if (genData.validation) renderValidationTab(genData.validation);

    showBanner(
      `Generated ${genData.suggestions_applied} comment(s) with ${genData.model} (${genData.style} style). ${genData.rejected_redundant.length} redundant suggestion(s) filtered. Code integrity verified.`
    );
  }

  function updateOutputViewMode() {
    if (!state.monacoReady || !state.lastGeneration) return;
    if (state.diffMode) {
      el.outputEditorContainer.classList.add("hidden");
      el.diffEditorContainer.classList.remove("hidden");
      state.diffEditor.layout();
    } else {
      el.diffEditorContainer.classList.add("hidden");
      el.outputEditorContainer.classList.remove("hidden");
      state.outputEditor.layout();
    }
  }

  async function runAnalyze() {
    const code = getEditorCode();
    if (!code.trim()) {
      showBanner("Editor is empty. Paste or open a source file to analyze.", true);
      return;
    }
    const explicitLang = el.languageSelect.value === "auto" ? null : el.languageSelect.value;
    const res = await window.JovacAPI.analyze({
      code,
      filename: state.activeFilename,
      language: explicitLang,
    });
    if (!res.ok) {
      showBanner(res.data.error || "Analysis failed.", true);
      return;
    }
    showBanner(null);
    renderAnalysisPanel(res.data);
  }

  async function runGenerate() {
    const code = getEditorCode();
    if (!code.trim()) {
      showBanner("Editor is empty. Provide source code before generating comments.", true);
      return;
    }

    el.generateBtn.disabled = true;
    el.analyzeBtn.disabled = true;
    el.generateSpinner.classList.remove("hidden");
    el.generateBtnLabel.textContent = "Generating...";
    showBanner(`Querying local Ollama (${state.settings.model})...`);

    try {
      const explicitLang = el.languageSelect.value === "auto" ? null : el.languageSelect.value;
      const res = await window.JovacAPI.generateComments({
        code,
        filename: state.activeFilename,
        language: explicitLang,
        style: el.styleSelect.value,
        model: state.settings.model,
      });

      if (!res.ok) {
        if (res.data && res.data.validation) {
          renderValidationTab(res.data.validation);
          switchBottomTab("validation");
        }
        const pullHint = res.data && res.data.pull_command ? ` Run: ${res.data.pull_command}` : "";
        showBanner((res.data.error || "Comment generation failed.") + pullHint, true);
        return;
      }

      renderCommentedCodeOutput(res.data);
      switchBottomTab("commented");
    } finally {
      el.generateBtn.disabled = false;
      el.analyzeBtn.disabled = false;
      el.generateSpinner.classList.add("hidden");
      el.generateBtnLabel.textContent = "Generate Comments";
    }
  }

  async function runRevalidate() {
    if (!state.lastGeneration) return;
    const explicitLang = el.languageSelect.value === "auto" ? null : el.languageSelect.value;
    const res = await window.JovacAPI.validate({
      original_code: state.lastGeneration.original_code,
      generated_code: state.lastGeneration.commented_code,
      language: explicitLang || state.lastGeneration.language,
      filename: state.activeFilename,
      allow_docstrings: state.lastGeneration.style === "docstring",
    });
    if (!res.ok) {
      showBanner(res.data.error || "Validation failed.", true);
      return;
    }
    renderValidationTab(res.data);
    switchBottomTab("validation");
  }

  async function refreshOllamaStatus() {
    const res = await window.JovacAPI.modelStatus(state.settings.model);
    if (!res.ok) {
      el.ollamaStatusDot.className = "dot dot-err";
      el.ollamaStatusText.textContent = "Backend unreachable";
      return;
    }
    const st = res.data;
    el.modalEndpoint.textContent = st.endpoint || "http://localhost:11434";
    el.modalConnection.textContent = st.ollama_reachable ? "Connected" : "Not Running";
    el.modalModelReady.textContent = st.model_available ? `Installed (${st.configured_model})` : `Missing (${st.configured_model})`;

    if (st.error) {
      el.modalModelError.textContent = st.error;
      el.modalModelError.classList.remove("hidden");
    } else {
      el.modalModelError.classList.add("hidden");
    }

    if (!st.ollama_reachable) {
      el.ollamaStatusDot.className = "dot dot-err";
      el.ollamaStatusText.textContent = `Ollama offline (${st.endpoint})`;
    } else if (!st.model_available) {
      el.ollamaStatusDot.className = "dot dot-warn";
      el.ollamaStatusText.textContent = `Model missing: ${st.configured_model}`;
    } else {
      el.ollamaStatusDot.className = "dot dot-ok";
      el.ollamaStatusText.textContent = `Ollama ready · ${st.configured_model}`;
    }
  }

  function openSettingsModal() {
    el.settingModel.value = state.settings.model;
    el.settingFontSize.value = String(state.settings.fontSize);
    el.settingWordWrap.checked = state.settings.wordWrap;
    el.settingsModal.classList.remove("hidden");
    refreshOllamaStatus();
  }

  function applySettings() {
    const newModel = el.settingModel.value.trim() || "qwen2.5-coder:3b";
    const newFontSize = Math.min(22, Math.max(11, parseInt(el.settingFontSize.value, 10) || 13));
    const newWordWrap = el.settingWordWrap.checked;

    state.settings.model = newModel;
    state.settings.fontSize = newFontSize;
    state.settings.wordWrap = newWordWrap;

    if (state.monacoReady) {
      const opts = { fontSize: newFontSize, wordWrap: newWordWrap ? "on" : "off" };
      if (state.editor) state.editor.updateOptions(opts);
      if (state.outputEditor) state.outputEditor.updateOptions(opts);
    }

    el.settingsModal.classList.add("hidden");
    refreshOllamaStatus();
  }

  function initMonaco() {
    if (typeof window.require === "undefined") {
      el.monacoContainer.classList.add("hidden");
      el.fallbackEditor.classList.remove("hidden");
      el.fallbackEditor.value = state.code;
      return;
    }

    window.require.config({
      paths: { vs: "https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs" },
    });

    window.require(["vs/editor/editor.main"], () => {
      monaco.editor.defineTheme("jovac-dark", {
        base: "vs-dark",
        inherit: true,
        rules: [
          { token: "comment", foreground: "737373", fontStyle: "italic" },
          { token: "keyword", foreground: "E5E5E5", fontStyle: "bold" },
          { token: "string", foreground: "B8B8B8" },
          { token: "number", foreground: "D4D4D4" },
          { token: "type", foreground: "D4D4D4" },
          { token: "identifier", foreground: "F5F5F5" },
        ],
        colors: {
          "editor.background": "#101010",
          "editor.foreground": "#F5F5F5",
          "editorLineNumber.foreground": "#737373",
          "editorLineNumber.activeForeground": "#F5F5F5",
          "editor.lineHighlightBackground": "#171717",
          "editorCursor.foreground": "#F5F5F5",
          "editor.selectionBackground": "#2E2E2E",
          "editorGutter.background": "#101010",
        },
      });

      state.editor = monaco.editor.create(el.monacoContainer, {
        value: state.code,
        language: "python",
        theme: "jovac-dark",
        automaticLayout: true,
        minimap: { enabled: false },
        fontSize: state.settings.fontSize,
        lineNumbers: "on",
        scrollBeyondLastLine: false,
        wordWrap: state.settings.wordWrap ? "on" : "off",
      });

      state.editor.onDidChangeCursorPosition((e) => {
        el.cursorPosition.textContent = `Ln ${e.position.lineNumber}, Col ${e.position.column}`;
      });

      state.outputEditor = monaco.editor.create(el.outputEditorContainer, {
        value: "",
        language: "python",
        theme: "jovac-dark",
        readOnly: true,
        automaticLayout: true,
        minimap: { enabled: false },
        fontSize: state.settings.fontSize,
        lineNumbers: "on",
        scrollBeyondLastLine: false,
      });

      state.diffEditor = monaco.editor.createDiffEditor(el.diffEditorContainer, {
        theme: "jovac-dark",
        readOnly: true,
        automaticLayout: true,
        renderSideBySide: true,
        scrollBeyondLastLine: false,
      });

      state.monacoReady = true;
      runAnalyze();
    });
  }

  function wireEvents() {
    el.analyzeBtn.addEventListener("click", runAnalyze);
    el.generateBtn.addEventListener("click", runGenerate);
    el.revalidateBtn.addEventListener("click", runRevalidate);

    el.toggleDiffBtn.addEventListener("click", () => {
      if (!state.lastGeneration) return;
      state.diffMode = !state.diffMode;
      el.toggleDiffBtn.classList.toggle("active", state.diffMode);
      updateOutputViewMode();
    });

    el.copyOutputBtn.addEventListener("click", async () => {
      if (!state.lastGeneration) return;
      try {
        await navigator.clipboard.writeText(state.lastGeneration.commented_code);
        showBanner("Commented code copied to clipboard.");
      } catch {
        showBanner("Clipboard write was blocked by the browser.", true);
      }
    });

    el.downloadOutputBtn.addEventListener("click", () => {
      if (!state.lastGeneration) return;
      const ext = EXT_MAP[state.lastGeneration.language] || ".txt";
      const base = state.activeFilename.replace(/\.[^.]+$/, "") || "commented_code";
      const downloadName = `${base}_commented${ext}`;
      const blob = new Blob([state.lastGeneration.commented_code], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = downloadName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    });

    el.languageSelect.addEventListener("change", () => {
      const val = el.languageSelect.value;
      if (val !== "auto") updateEditorLanguage(val);
      runAnalyze();
    });

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchBottomTab(btn.dataset.tab));
    });

    el.actExplorer.addEventListener("click", () => {
      el.explorerPanel.classList.toggle("hidden");
      el.actExplorer.classList.toggle("active", !el.explorerPanel.classList.contains("hidden"));
    });

    el.actAnalysis.addEventListener("click", () => {
      el.analysisPanel.classList.toggle("hidden");
      el.actAnalysis.classList.toggle("active", !el.analysisPanel.classList.contains("hidden"));
    });

    el.actSettings.addEventListener("click", openSettingsModal);
    el.settingsTopBtn.addEventListener("click", openSettingsModal);
    el.closeSettingsBtn.addEventListener("click", () => el.settingsModal.classList.add("hidden"));
    el.saveSettingsBtn.addEventListener("click", applySettings);
    el.refreshOllamaBtn.addEventListener("click", refreshOllamaStatus);

    el.newFileBtn.addEventListener("click", () => {
      const lang = el.languageSelect.value === "auto" ? "python" : el.languageSelect.value;
      const ext = EXT_MAP[lang] || ".py";
      const name = `untitled_${state.files.length + 1}${ext}`;
      state.files.unshift({ filename: name, language: lang, code: "" });
      selectFile(name);
    });

    el.uploadFileBtn.addEventListener("click", () => el.fileUploadInput.click());
    el.fileUploadInput.addEventListener("change", (ev) => {
      const file = ev.target.files && ev.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        const content = String(reader.result || "");
        const existingIdx = state.files.findIndex((f) => f.filename === file.name);
        const entry = { filename: file.name, language: "", code: content };
        if (existingIdx >= 0) state.files[existingIdx] = entry;
        else state.files.unshift(entry);
        selectFile(file.name);
      };
      reader.readAsText(file);
      ev.target.value = "";
    });
  }

  function bootstrap() {
    renderFileList();
    wireEvents();
    initMonaco();
    refreshOllamaStatus();
  }

  bootstrap();
})();
