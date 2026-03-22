//file upload, scan requests, and saved scans

(() => {
    "use strict";

    const $ = (sel) => document.querySelector(sel);
    const $$ = (sel) => document.querySelectorAll(sel);

    const tabBtns = $$(".tab-btn");
    const uploadZone = $("#uploadZone");
    const fileInput = $("#fileInput");
    const previewContainer = $("#previewContainer");
    const previewImage = $("#previewImage");
    const clearImageBtn = $("#clearImage");
    const filterGrid = $("#filterGrid");
    const scanBtn = $("#scanBtn");
    const resultsCard = $("#resultsCard");
    const resultsBody = $("#resultsBody");
    const extractedText = $("#extractedText");
    const saveResultBtn = $("#saveResultBtn");
    const savedList = $("#savedList");
    const savedCount = $("#savedCount");
    const emptyState = $("#emptyState");
    const toastContainer = $("#toastContainer");

    let selectedFile = null;
    let currentResult = null;
    let selectedFilters = new Set(["allergens"]);



    async function init() {
        setupTabs();
        setupUpload();
        await loadFilters();
        setupScanButton();
        setupSaveButton();
        loadSavedScans();
    }



    function setupTabs() {
        tabBtns.forEach((btn) => {
            btn.addEventListener("click", () => {
                tabBtns.forEach((b) => b.classList.remove("active"));
                $$(".tab-panel").forEach((p) => p.classList.remove("active"));
                btn.classList.add("active");
                $(`#tab-${btn.dataset.tab}`).classList.add("active");

                if (btn.dataset.tab === "saved") {
                    loadSavedScans();
                }
            });
        });
    }

    //Upload

    function setupUpload() {
        uploadZone.addEventListener("click", () => fileInput.click());

        uploadZone.addEventListener("dragover", (e) => {
            e.preventDefault();
            uploadZone.classList.add("dragover");
        });

        uploadZone.addEventListener("dragleave", () => {
            uploadZone.classList.remove("dragover");
        });

        uploadZone.addEventListener("drop", (e) => {
            e.preventDefault();
            uploadZone.classList.remove("dragover");
            if (e.dataTransfer.files.length) {
                handleFile(e.dataTransfer.files[0]);
            }
        });

        fileInput.addEventListener("change", () => {
            if (fileInput.files.length) {
                handleFile(fileInput.files[0]);
            }
        });

        clearImageBtn.addEventListener("click", () => {
            clearFile();
        });
    }

    function handleFile(file) {
        if (!file.type.startsWith("image/")) {
            showToast("Please select an image file");
            return;
        }

        if (file.size > 16 * 1024 * 1024) {
            showToast("File too large (max 16MB)");
            return;
        }

        selectedFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImage.src = e.target.result;
            previewContainer.hidden = false;
            uploadZone.style.display = "none";
            updateScanButton();
        };
        reader.readAsDataURL(file);
    }

    function clearFile() {
        selectedFile = null;
        fileInput.value = "";
        previewContainer.hidden = true;
        uploadZone.style.display = "block";
        resultsCard.hidden = true;
        updateScanButton();
    }

    //Filters

    async function loadFilters() {
        try {
            const res = await fetch("/api/filters");
            const data = await res.json();
            renderFilters(data.filters);
        } catch {
            renderFilters([
                { id: "allergens", name: "Common Allergens", description: "FDA Big 9 + additional" },
                { id: "vegan", name: "Vegan", description: "Animal-derived ingredients" },
                { id: "vegetarian", name: "Vegetarian", description: "Meat and animal byproducts" },
                { id: "gluten_free", name: "Gluten-Free", description: "Gluten-containing grains" },
                { id: "keto", name: "Keto-Friendly", description: "High-carb/sugar ingredients" },
                { id: "halal", name: "Halal", description: "Non-halal ingredients" },
                { id: "kosher", name: "Kosher", description: "Non-kosher ingredients" },
            ]);
        }
    }

    function renderFilters(filters) {
        filterGrid.innerHTML = filters
            .map(
                (f) => `
            <label class="filter-item ${selectedFilters.has(f.id) ? "selected" : ""}" data-filter="${f.id}">
                <input type="checkbox" value="${f.id}" ${selectedFilters.has(f.id) ? "checked" : ""}>
                <div>
                    <div class="filter-label">${f.name}</div>
                    <div class="filter-desc">${f.description}</div>
                </div>
            </label>
        `
            )
            .join("");

        filterGrid.querySelectorAll(".filter-item").forEach((item) => {
            item.addEventListener("click", (e) => {
                if (e.target.tagName === "INPUT") return; // let checkbox handle itself
                const cb = item.querySelector("input");
                cb.checked = !cb.checked;
                cb.dispatchEvent(new Event("change"));
            });

            item.querySelector("input").addEventListener("change", (e) => {
                const id = e.target.value;
                if (e.target.checked) {
                    selectedFilters.add(id);
                    item.classList.add("selected");
                } else {
                    selectedFilters.delete(id);
                    item.classList.remove("selected");
                }
                updateScanButton();
            });
        });
    }

    function updateScanButton() {
        scanBtn.disabled = !selectedFile || selectedFilters.size === 0;
    }

    //Scan

    function setupScanButton() {
        scanBtn.addEventListener("click", performScan);
    }

    async function performScan() {
        if (!selectedFile || selectedFilters.size === 0) return;

        
        scanBtn.disabled = true;
        scanBtn.querySelector(".btn-label").textContent = "Scanning...";
        scanBtn.querySelector(".btn-spinner").hidden = false;
        resultsCard.hidden = true;

        const formData = new FormData();
        formData.append("image", selectedFile);
        selectedFilters.forEach((f) => formData.append("filters", f));

        try {
            const res = await fetch("/api/scan", { method: "POST", body: formData });
            const data = await res.json();

            if (!res.ok) {
                showToast(data.error || "Scan failed");
                return;
            }

            currentResult = data;
            renderResults(data);
            resultsCard.hidden = false;
        } catch (err) {
            showToast("Network error. Is the server running?");
            console.error(err);
        } finally {
            scanBtn.disabled = false;
            scanBtn.querySelector(".btn-label").textContent = "Scan Label";
            scanBtn.querySelector(".btn-spinner").hidden = true;
        }
    }

    //Results

    function renderResults(data) {
        resultsBody.innerHTML = "";
        const analysis = data.analysis;

        //Allergens
        if (analysis.allergens) {
            const a = analysis.allergens;
            const block = createResultBlock(
                "Allergens",
                a.safe
                    ? { text: "None Detected", class: "safe" }
                    : { text: `${a.count} Found`, class: "danger" },
                a.safe
                    ? "<p>No common allergens were detected in this label.</p>"
                    : renderAllergenTags(a.details)
            );
            resultsBody.appendChild(block);
        }

        //Vegan/kosher+more filters
        const dietaryMap = {
            vegan: "Vegan",
            vegetarian: "Vegetarian",
            gluten_free: "Gluten-Free",
            keto: "Keto-Friendly",
            halal: "Halal",
            kosher: "Kosher",
        };

        for (const [key, label] of Object.entries(dietaryMap)) {
            if (analysis[key]) {
                const d = analysis[key];
                const statusClass = d.compatible ? "safe" : "warning";
                const statusText = d.compatible ? "Compatible" : "Not Compatible";

                let bodyHTML = `<p>${d.status}</p>`;
                if (d.flagged_ingredients.length > 0) {
                    bodyHTML += `
                        <div class="flagged-list">
                            ${d.flagged_ingredients.map((i) => `<span class="flagged-item">${i}</span>`).join("")}
                        </div>
                    `;
                }

                const block = createResultBlock(
                    label,
                    { text: statusText, class: statusClass },
                    bodyHTML
                );
                resultsBody.appendChild(block);
            }
        }

        
        extractedText.textContent = data.extracted_text;
    }

    function createResultBlock(title, status, bodyHTML) {
        const block = document.createElement("div");
        block.className = "result-block";
        block.innerHTML = `
            <div class="result-block-header">
                <span class="result-block-title">${title}</span>
                <span class="result-status ${status.class}">
                    <span class="result-status-dot"></span>
                    ${status.text}
                </span>
            </div>
            <div class="result-block-body">
                ${bodyHTML}
            </div>
        `;
        return block;
    }

    function renderAllergenTags(details) {
        const formatName = (name) =>
            name
                .replace(/_/g, " ")
                .replace(/\b\w/g, (c) => c.toUpperCase());

        const tags = Object.entries(details)
            .map(
                ([name, info]) =>
                    `<span class="allergen-tag">${formatName(name)}</span>`
            )
            .join("");

        let html = `<div class="allergen-tags">${tags}</div>`;

        //Showing matched keywords
        const allKeywords = Object.values(details).flatMap(
            (d) => d.matched_keywords
        );
        if (allKeywords.length > 0) {
            html += `
                <div class="flagged-list" style="margin-top: 14px;">
                    ${allKeywords.map((k) => `<span class="flagged-item">${k}</span>`).join("")}
                </div>
            `;
        }

        return html;
    }



    function setupSaveButton() {
        saveResultBtn.addEventListener("click", async () => {
            if (!currentResult) return;

            try {
                const res = await fetch("/api/save", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(currentResult),
                });

                if (res.ok) {
                    showToast("Scan saved");
                    saveResultBtn.disabled = true;
                    saveResultBtn.textContent = "Saved";
                } else {
                    showToast("Failed to save");
                }
            } catch {
                showToast("Network error");
            }
        });
    }

//Saved Scans

    async function loadSavedScans() {
        try {
            const res = await fetch("/api/saved");
            const data = await res.json();
            renderSavedScans(data.scans);
        } catch {
            renderSavedScans([]);
        }
    }

    function renderSavedScans(scans) {
        savedCount.textContent = `${scans.length} scan${scans.length !== 1 ? "s" : ""}`;

        if (scans.length === 0) {
            savedList.innerHTML = "";
            savedList.appendChild(emptyState);
            emptyState.style.display = "block";
            return;
        }

        emptyState.style.display = "none";
        savedList.innerHTML = scans
            .map(
                (scan) => `
            <div class="saved-card" data-id="${scan.id}">
                <div class="saved-card-top">
                    <span class="saved-card-meta">${formatDate(scan.saved_at)}</span>
                    <button class="btn btn-ghost btn-sm delete-scan-btn" data-id="${scan.id}">Delete</button>
                </div>
                <div class="saved-card-filters">
                    ${(scan.filters_applied || []).map((f) => `<span class="saved-filter-tag">${formatFilterName(f)}</span>`).join("")}
                </div>
                <div class="saved-card-summary">${generateSummary(scan.analysis)}</div>
            </div>
        `
            )
            .join("");

        //Remove
        savedList.querySelectorAll(".delete-scan-btn").forEach((btn) => {
            btn.addEventListener("click", async (e) => {
                e.stopPropagation();
                const id = btn.dataset.id;
                try {
                    await fetch(`/api/saved/${id}`, { method: "DELETE" });
                    showToast("Scan deleted");
                    loadSavedScans();
                } catch {
                    showToast("Failed to delete");
                }
            });
        });
    }

    function generateSummary(analysis) {
        if (!analysis) return "No analysis data";

        const parts = [];

        if (analysis.allergens) {
            const a = analysis.allergens;
            if (a.safe) {
                parts.push("No allergens detected");
            } else {
                const names = a.allergens_found
                    .map((n) => n.replace(/_/g, " "))
                    .join(", ");
                parts.push(`Allergens: ${names}`);
            }
        }

        const dietaryMap = {
            vegan: "Vegan",
            vegetarian: "Vegetarian",
            gluten_free: "Gluten-free",
            keto: "Keto",
            halal: "Halal",
            kosher: "Kosher",
        };

        for (const [key, label] of Object.entries(dietaryMap)) {
            if (analysis[key]) {
                parts.push(
                    analysis[key].compatible
                        ? `${label} compatible`
                        : `Not ${label.toLowerCase()}`
                );
            }
        }

        return parts.join(" &middot; ");
    }

    function formatFilterName(id) {
        const map = {
            allergens: "Allergens",
            vegan: "Vegan",
            vegetarian: "Vegetarian",
            gluten_free: "Gluten-Free",
            keto: "Keto",
            halal: "Halal",
            kosher: "Kosher",
        };
        return map[id] || id;
    }

    function formatDate(iso) {
        try {
            return new Date(iso).toLocaleDateString("en-US", {
                month: "short",
                day: "numeric",
                year: "numeric",
                hour: "numeric",
                minute: "2-digit",
            });
        } catch {
            return iso;
        }
    }


    function showToast(message) {
        const toast = document.createElement("div");
        toast.className = "toast";
        toast.textContent = message;
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }

    init();
})();
