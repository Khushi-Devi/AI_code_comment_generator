document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const ollamaStatusBadge = document.getElementById('ollama-status-badge');
    const ollamaStatusText = document.getElementById('ollama-status-text');
    const languageSelect = document.getElementById('language-select');
    const sourceEditor = document.getElementById('source-editor');
    const outputCode = document.getElementById('output-code');
    const fileUploadInput = document.getElementById('file-upload-input');
    const uploadBtn = document.getElementById('upload-btn');
    const exampleBtn = document.getElementById('example-btn');
    const clearBtn = document.getElementById('clear-btn');
    const analyzeBtn = document.getElementById('analyze-btn');
    const generateBtn = document.getElementById('generate-btn');
    const copyBtn = document.getElementById('copy-btn');
    const downloadBtn = document.getElementById('download-btn');
    const regenerateBtn = document.getElementById('regenerate-btn');
    const pipelineStatus = document.getElementById('pipeline-status');

    // Pipeline steps
    const stepAnalyzing = document.getElementById('step-analyzing');
    const stepBuilding = document.getElementById('step-building');
    const stepGenerating = document.getElementById('step-generating');
    const stepValidating = document.getElementById('step-validating');

    // Metrics DOM elements
    const metricLanguage = document.getElementById('metric-language');
    const metricFunctions = document.getElementById('metric-functions');
    const metricVariables = document.getElementById('metric-variables');
    const metricLoops = document.getElementById('metric-loops');
    const metricConditions = document.getElementById('metric-conditions');
    const metricReturns = document.getElementById('metric-returns');
    const metricNesting = document.getElementById('metric-nesting');
    const metricComplexity = document.getElementById('metric-complexity');
    const metricCommentNeed = document.getElementById('metric-comment-need');
    const analysisStatusPill = document.getElementById('analysis-status-pill');
    const commentTargetsList = document.getElementById('comment-targets-list');
    const targetsUl = document.getElementById('targets-ul');
    const toast = document.getElementById('toast');

    let currentFilename = "source_code.py";

    // Sample Code from Synopsis Section 23
    const SAMPLE_PYTHON = `def find_max(numbers):
    if not numbers:
        return None

    max_val = numbers[0]

    for n in numbers[1:]:
        if n > max_val:
            max_val = n

    return max_val`;

    // 1. Health Check & Poll
    async function checkHealth() {
        try {
            const res = await fetch('/api/health');
            const data = await res.json();
            if (data.ollama) {
                ollamaStatusBadge.className = 'status-badge connected';
                ollamaStatusText.textContent = `Ollama: Connected (${data.model})`;
            } else {
                ollamaStatusBadge.className = 'status-badge disconnected';
                ollamaStatusText.textContent = `Ollama: Disconnected (${data.model})`;
            }
        } catch (err) {
            ollamaStatusBadge.className = 'status-badge disconnected';
            ollamaStatusText.textContent = 'Ollama: Service Unreachable';
        }
    }

    checkHealth();
    setInterval(checkHealth, 10000);

    // 2. Load Sample Code
    exampleBtn.addEventListener('click', () => {
        languageSelect.value = 'auto';
        sourceEditor.value = SAMPLE_PYTHON;
        currentFilename = "find_max.py";
        showToast("Sample code loaded", "success");
        runAnalysis();
    });

    // 3. Clear Editor
    clearBtn.addEventListener('click', () => {
        sourceEditor.value = '';
        outputCode.textContent = '# Your commented code will appear here after generation...';
        if (window.hljs) { delete outputCode.dataset.highlighted; hljs.highlightElement(outputCode); }
        resetMetrics();
        showToast("Cleared code editor", "success");
    });

    // 4. File Upload
    uploadBtn.addEventListener('click', () => fileUploadInput.click());

    fileUploadInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const ext = file.name.split('.').pop().toLowerCase();
        if (!['py','java','c','h','cpp','cc','cxx','hpp','js','mjs'].includes(ext)) {
            showToast("Choose a Python, Java, C, C++ or JavaScript source file.", "error");
            fileUploadInput.value = '';
            return;
        }

        currentFilename = file.name;
        languageSelect.value = 'auto';

        const reader = new FileReader();
        reader.onload = (evt) => {
            sourceEditor.value = evt.target.result;
            showToast(`Loaded ${file.name}`, "success");
            runAnalysis();
        };
        reader.readAsText(file);
    });

    // Language selection is user-controlled; pasted code never changes it automatically.

    let detectTimer;
    let revision = 0;
    sourceEditor.addEventListener('input', () => {
        revision++;
        clearTimeout(detectTimer);
        resetMetrics();
        if (sourceEditor.value.trim()) detectTimer = setTimeout(() => runAnalysis(true), 650);
    });

    // 5. Code Analysis
    analyzeBtn.addEventListener('click', () => runAnalysis());

    async function runAnalysis(silent = false) {
        const requestRevision = revision;
        const code = sourceEditor.value;
        const language = languageSelect.value;


        if (!code.trim()) {
            showToast("Please enter source code to analyze.", "error");
            return;
        }

        analysisStatusPill.textContent = "Analyzing AST...";

        try {
            const res = await fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ code, language })
            });

            const data = await res.json();
            if (requestRevision !== revision || code !== sourceEditor.value) return;
            if (data.success) {
                updateMetrics(data);
                if (!silent) showToast("AST analysis complete", "success");
            } else {
                if (!silent) showToast(`Analysis Error: ${data.parse_error || data.error || 'Syntax error'}`, "error");
                resetMetrics();
                analysisStatusPill.textContent = 'Detection / syntax error';
            }
        } catch (err) {
            showToast("Failed to perform AST analysis.", "error");
        }
    }

    function updateMetrics(data) {
        metricLanguage.textContent = ({python:'Python',java:'Java',c:'C',cpp:'C++',javascript:'JavaScript'})[data.language] || '—';
        document.getElementById('detected-language').textContent = '● ' + metricLanguage.textContent + (data.detection?.ambiguous ? ' (shared syntax)' : '');
        document.getElementById('detected-language').title = data.detection?.note || 'Language detected by parser';
        metricFunctions.textContent = data.functions ? data.functions.length : 0;
        metricVariables.textContent = data.variables ? data.variables.length : 0;
        metricLoops.textContent = data.loops ? data.loops.length : 0;
        metricConditions.textContent = data.conditions ? data.conditions.length : 0;
        metricReturns.textContent = data.returns ? data.returns.length : 0;

        const comp = data.complexity || {};
        metricNesting.textContent = comp.max_nesting_depth || 0;
        metricComplexity.innerHTML = `${comp.cyclomatic_complexity || 1} <small>(${comp.rating || 'Low'})</small>`;
        metricCommentNeed.textContent = data.comment_need_level || 'Low';

        analysisStatusPill.textContent = "AST Analyzed";

        // Display targets list
        const targets = data.comment_targets || [];
        if (targets.length > 0) {
            targetsUl.innerHTML = '';
            targets.forEach(t => {
                const li = document.createElement('li');
                li.textContent = `[Line ${t.line_number}] ${t.type.toUpperCase()}: ${t.reason}`;
                targetsUl.appendChild(li);
            });
            commentTargetsList.classList.remove('hidden');
        } else {
            commentTargetsList.classList.add('hidden');
        }
    }

    function resetMetrics() {
        metricLanguage.textContent = '—';
        document.getElementById('detected-language').textContent = '◎ Auto detect';
        metricFunctions.textContent = '0';
        metricVariables.textContent = '0';
        metricLoops.textContent = '0';
        metricConditions.textContent = '0';
        metricReturns.textContent = '0';
        metricNesting.textContent = '0';
        metricComplexity.innerHTML = '0 <small>(Low)</small>';
        metricCommentNeed.textContent = 'Low';
        analysisStatusPill.textContent = 'Awaiting Code Analysis';
        commentTargetsList.classList.add('hidden');
    }

    // 6. Generate Comments Pipeline
    generateBtn.addEventListener('click', generateComments);
    regenerateBtn.addEventListener('click', generateComments);

    async function generateComments() {
        const code = sourceEditor.value;
        const language = languageSelect.value;
        const selectedStyleEl = document.querySelector('input[name="comment-style"]:checked');

        const commentStyle = selectedStyleEl ? selectedStyleEl.value : 'detailed';

        if (!code.trim()) {
            showToast("Please enter source code first.", "error");
            return;
        }

        // Show loading steps
        pipelineStatus.classList.remove('hidden');
        resetSteps();

        try {
            // Step 1: Analyzing
            setStepActive(stepAnalyzing);
            await sleep(300);

            // Step 2: Building Context
            setStepDone(stepAnalyzing);
            setStepActive(stepBuilding);
            await sleep(300);

            // Step 3: Generating via Ollama
            setStepDone(stepBuilding);
            setStepActive(stepGenerating);

            const res = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ code, language, comment_style: commentStyle })
            });

            const data = await res.json();

            // Step 4: Validating
            setStepDone(stepGenerating);
            setStepActive(stepValidating);
            await sleep(300);
            setStepDone(stepValidating);

            if (code !== sourceEditor.value) { showToast("Source changed; generate again.", "info"); return; }
            if (data.success && data.commented_code) {
                outputCode.textContent = data.commented_code;
                outputCode.className = data.analysis?.language || 'plaintext';
                if (window.hljs) { delete outputCode.dataset.highlighted; hljs.highlightElement(outputCode); }

                if (data.analysis) {
                    updateMetrics({...data.analysis, detection:data.detection});
                }
                showToast("Comments generated and validated successfully!", "success");
            } else {
                const errMsg = data.error || "Generation failed.";
                showToast(errMsg, "error");
                resetMetrics();
                outputCode.textContent = code;
                outputCode.className = 'plaintext';
                if (window.hljs) { delete outputCode.dataset.highlighted; hljs.highlightElement(outputCode); }
            }
        } catch (err) {
            showToast("Network error or server unreachable during comment generation.", "error");
        } finally {
            setTimeout(() => {
                pipelineStatus.classList.add('hidden');
            }, 1000);
        }
    }

    function resetSteps() {
        [stepAnalyzing, stepBuilding, stepGenerating, stepValidating].forEach(s => {
            s.className = 'step';
        });
    }

    function setStepActive(el) {
        el.className = 'step active';
    }

    function setStepDone(el) {
        el.className = 'step done';
    }

    function sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    // 7. Copy Output
    copyBtn.addEventListener('click', () => {
        const text = outputCode.textContent;
        if (!text || text.startsWith('# Your commented code will appear')) {
            showToast("Nothing to copy yet.", "error");
            return;
        }
        navigator.clipboard.writeText(text).then(() => {
            showToast("Code copied to clipboard!", "success");
        });
    });

    // 8. Download File
    downloadBtn.addEventListener('click', () => {
        const text = outputCode.textContent;
        if (!text || text.startsWith('# Your commented code will appear')) {
            showToast("Nothing to download yet.", "error");
            return;
        }
        const ext = ({python:'py',java:'java',c:'c',cpp:'cpp',javascript:'js'})[outputCode.className.split(' ')[0]] || 'txt';
        const downloadName = `commented_${currentFilename.replace(/\.[^.]+$/, '')}.${ext}`;
        const blob = new Blob([text], { type: 'text/plain' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = downloadName;
        a.click();
        URL.revokeObjectURL(a.href);
        showToast(`Downloaded ${downloadName}`, "success");
    });

    // 9. Toast Helper
    function showToast(message, type = "success") {
        toast.textContent = message;
        toast.className = `toast ${type}`;
        setTimeout(() => {
            toast.className = 'toast hidden';
        }, 3500);
    }
});
