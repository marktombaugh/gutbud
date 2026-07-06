document.addEventListener("DOMContentLoaded", () => {
    const logForm = document.getElementById("log-form");
    const rawTextInput = document.getElementById("raw-text-input");
    const submitBtn = document.getElementById("submit-btn");
    const logsContainer = document.getElementById("logs-container");
    const fastingInput = document.getElementById("fasting-hours-input");
    const fastingDisplay = document.getElementById("fasting-hours-display");
    const saveFastingBtn = document.getElementById("save-fasting-btn");

    // Initialize progress wheel and stats
    updateUIWithStats(window.initialStats);

    // Fasting slider listener
    if (fastingInput && fastingDisplay) {
        fastingInput.addEventListener("input", (e) => {
            fastingDisplay.textContent = `${e.target.value}h`;
        });
    }

    // Save fasting hours
    if (saveFastingBtn) {
        saveFastingBtn.addEventListener("click", async () => {
            const hours = parseFloat(fastingInput.value);
            const todayStr = new Date().toISOString().split('T')[0];
            try {
                saveFastingBtn.disabled = true;
                saveFastingBtn.textContent = "Saving...";
                const res = await fetch("/api/fasting", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ date: todayStr, fasting_hours: hours })
                });
                const data = await res.json();
                if (data.success) {
                    updateUIWithStats(data.stats);
                    showToast("Gut Rest Fasting window saved!", "success");
                }
            } catch (err) {
                showToast("Failed to save fasting hours.", "error");
            } finally {
                saveFastingBtn.disabled = false;
                saveFastingBtn.textContent = "Log Fast";
            }
        });
    }

    // Submit natural language food log
    if (logForm) {
        logForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const text = rawTextInput.value.strip ? rawTextInput.value.strip() : rawTextInput.value.trim();
            if (!text) return;

            setLoading(true);
            try {
                const res = await fetch("/api/log", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ raw_text: text })
                });
                const data = await res.json();

                if (data.success) {
                    rawTextInput.value = "";
                    updateUIWithStats(data.stats);
                    renderNewLog(data.log);
                    showToast("Food entry analyzed & audited!", "success");
                } else {
                    showToast(data.detail || "Error logging entry.", "error");
                }
            } catch (err) {
                showToast("Network error parsing log.", "error");
            } finally {
                setLoading(false);
            }
        });
    }

    // Quick suggestion chips
    document.querySelectorAll(".quick-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            rawTextInput.value = chip.dataset.text;
            rawTextInput.focus();
        });
    });
});

function setLoading(isLoading) {
    const submitBtn = document.getElementById("submit-btn");
    const btnText = document.getElementById("btn-text");
    const btnSpinner = document.getElementById("btn-spinner");

    if (isLoading) {
        submitBtn.disabled = true;
        btnText.textContent = "AI Auditing...";
        btnSpinner.classList.remove("hidden");
    } else {
        submitBtn.disabled = false;
        btnText.textContent = "Audit Food Log";
        btnSpinner.classList.add("hidden");
    }
}

function updateUIWithStats(stats) {
    if (!stats) return;

    // 1. Plant Biodiversity Wheel
    const plantCountElem = document.getElementById("plant-count-display");
    const plantPercentElem = document.getElementById("plant-percent-display");
    const plantRing = document.getElementById("plant-progress-ring");

    if (plantCountElem && stats.rolling_plants) {
        plantCountElem.textContent = stats.rolling_plants.count;
        if (plantPercentElem) plantPercentElem.textContent = `${stats.rolling_plants.percentage}%`;
        
        if (plantRing) {
            const radius = plantRing.r.baseVal.value;
            const circumference = 2 * Math.PI * radius;
            plantRing.style.strokeDasharray = `${circumference} ${circumference}`;
            const offset = circumference - (stats.rolling_plants.percentage / 100) * circumference;
            plantRing.style.strokeDashoffset = offset;
        }

        // Render plant badges list
        const plantTagsContainer = document.getElementById("unique-plant-tags");
        if (plantTagsContainer && stats.rolling_plants.items) {
            plantTagsContainer.innerHTML = stats.rolling_plants.items.map(item => `
                <span class="px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 inline-flex items-center gap-1">
                    🌿 ${escapeHtml(item)}
                </span>
            `).join('');
        }
    }

    // 2. Probiotic Daily Tracker
    const probCountElem = document.getElementById("probiotic-count-display");
    const probBar = document.getElementById("probiotic-progress-bar");
    if (probCountElem && stats.today_probiotics) {
        probCountElem.textContent = `${stats.today_probiotics.count} / 3`;
        if (probBar) {
            probBar.style.width = `${stats.today_probiotics.percentage}%`;
        }
        
        const probBadgeList = document.getElementById("probiotic-badges-list");
        if (probBadgeList) {
            if (stats.today_probiotics.items && stats.today_probiotics.items.length > 0) {
                probBadgeList.innerHTML = stats.today_probiotics.items.map(item => `
                    <span class="px-2.5 py-1 rounded-full text-xs font-medium bg-purple-500/15 text-purple-300 border border-purple-500/30 inline-flex items-center gap-1">
                        🧪 ${escapeHtml(item)}
                    </span>
                `).join('');
            } else {
                probBadgeList.innerHTML = `<span class="text-xs text-slate-400 italic">No fermented foods logged yet today</span>`;
            }
        }
    }

    // 3. Protein Diversity Tracker
    const protCountElem = document.getElementById("protein-count-display");
    if (protCountElem && stats.today_proteins) {
        protCountElem.textContent = `${stats.today_proteins.count} Sources`;
        const protBadgeList = document.getElementById("protein-badges-list");
        if (protBadgeList) {
            if (stats.today_proteins.items && stats.today_proteins.items.length > 0) {
                protBadgeList.innerHTML = stats.today_proteins.items.map(item => `
                    <span class="px-2.5 py-1 rounded-full text-xs font-medium bg-sky-500/15 text-sky-300 border border-sky-500/30 inline-flex items-center gap-1">
                        💪 ${escapeHtml(item)}
                    </span>
                `).join('');
            } else {
                protBadgeList.innerHTML = `<span class="text-xs text-slate-400 italic">No protein sources logged today</span>`;
            }
        }
    }

    // 4. UPF Counter
    const upfCountElem = document.getElementById("upf-count-display");
    if (upfCountElem) {
        upfCountElem.textContent = stats.today_upf_count;
        const upfBox = document.getElementById("upf-alert-box");
        if (stats.today_upf_count > 0 && upfBox) {
            upfBox.classList.remove("hidden");
        }
    }

    // 5. Fasting
    if (stats.today_fasting) {
        const fastingBadge = document.getElementById("fasting-status-badge");
        if (fastingBadge) {
            if (stats.today_fasting.is_achieved) {
                fastingBadge.className = "px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40";
                fastingBadge.textContent = `🎯 Fasting Goal Achieved (${stats.today_fasting.fasting_hours}h)`;
            } else if (stats.today_fasting.fasting_hours > 0) {
                fastingBadge.className = "px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/40";
                fastingBadge.textContent = `⏳ ${stats.today_fasting.fasting_hours}h Fast Logged`;
            }
        }
    }

    // 6. Weekly Polyphenols
    const polyCountElem = document.getElementById("weekly-poly-count");
    const polyScoreElem = document.getElementById("polyphenols-count-display");
    if (stats.weekly_polyphenols) {
        if (polyCountElem) polyCountElem.textContent = stats.weekly_polyphenols.count;
        if (polyScoreElem) polyScoreElem.textContent = `${stats.weekly_polyphenols.total_score} pts`;
    }

    // 7. Weekly Vegetables (Sunday to Sunday)
    const vegCountElem = document.getElementById("weekly-veg-count");
    const vegListElem = document.getElementById("weekly-veg-list");
    if (stats.weekly_vegetables) {
        if (vegCountElem) vegCountElem.textContent = `${stats.weekly_vegetables.count} consumed`;
        if (vegListElem) {
            if (stats.weekly_vegetables.items && stats.weekly_vegetables.items.length > 0) {
                vegListElem.innerHTML = stats.weekly_vegetables.items.map(item => `
                    <span class="px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 inline-flex items-center gap-1">
                        🥦 ${escapeHtml(item)}
                    </span>
                `).join('');
            } else {
                vegListElem.innerHTML = `<span class="text-xs text-slate-500 italic">No vegetables logged this week (Sun-Sun)</span>`;
            }
        }
    }
}

function renderNewLog(log) {
    const logsContainer = document.getElementById("logs-container");
    const emptyState = document.getElementById("empty-logs-state");
    if (emptyState) emptyState.remove();

    const logEl = document.createElement("div");
    logEl.id = `log-card-${log.id}`;
    logEl.className = "glass-card rounded-2xl p-4 sm:p-5 border border-slate-800 transition-all duration-300";
    
    const itemsHtml = log.items.map(item => {
        let categoryClass = "badge-plant";
        let icon = "🌱";
        if (item.category === "probiotic") { categoryClass = "badge-probiotic"; icon = "🧪"; }
        else if (item.is_upf) { categoryClass = "badge-upf"; icon = "⚠️"; }
        else if (item.is_polyphenol_rich) { categoryClass = "badge-polyphenol"; icon = "🫐"; }

        return `
            <div class="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-xl bg-slate-900/50 border border-slate-800/80">
                <div class="flex items-center gap-2">
                    <span class="px-2 py-0.5 rounded-md text-xs font-semibold ${categoryClass}">
                        ${icon} ${escapeHtml(item.food_name)}
                    </span>
                    ${item.sub_category ? `<span class="text-xs text-slate-400">(${escapeHtml(item.sub_category)})</span>` : ''}
                </div>
                <div class="flex flex-wrap items-center gap-1.5">
                    ${item.is_protein ? `<span class="text-xs text-sky-300 font-medium bg-sky-500/10 px-2 py-0.5 rounded border border-sky-500/20">💪 Protein ${item.protein_type ? '(' + escapeHtml(item.protein_type) + ')' : ''}</span>` : ''}
                    ${item.is_polyphenol_rich ? `<span class="text-xs text-amber-400 font-medium bg-amber-400/10 px-2 py-0.5 rounded border border-amber-400/20">Polyphenol ⭐${item.polyphenol_score}</span>` : ''}
                    ${item.is_upf ? `<span class="text-xs text-red-400 font-medium bg-red-400/10 px-2 py-0.5 rounded border border-red-400/20" title="${escapeHtml(item.upf_reasons)}">UPF Warning</span>` : ''}
                </div>
            </div>
        `;
    }).join('');

    logEl.innerHTML = `
        <div class="flex items-start justify-between gap-3 mb-3">
            <div>
                <p class="text-sm font-semibold text-slate-200">"${escapeHtml(log.raw_text)}"</p>
                <span class="text-xs text-slate-400">${new Date(log.timestamp).toLocaleString()}</span>
            </div>
            <button onclick="deleteLog(${log.id})" class="text-slate-500 hover:text-red-400 p-1 rounded transition-colors" title="Delete entry">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>
            </button>
        </div>
        <div class="space-y-2">
            ${itemsHtml}
        </div>
        ${log.summary_notes ? `<p class="mt-3 text-xs text-emerald-400/90 italic bg-emerald-950/20 p-2 rounded-lg border border-emerald-500/10">💡 ${escapeHtml(log.summary_notes)}</p>` : ''}
    `;

    logsContainer.prepend(logEl);
}

async function deleteLog(logId) {
    if (!confirm("Are you sure you want to delete this food log?")) return;
    try {
        const res = await fetch(`/api/log/${logId}`, { method: "DELETE" });
        const data = await res.json();
        if (data.success) {
            const card = document.getElementById(`log-card-${logId}`);
            if (card) {
                card.style.opacity = "0";
                card.style.transform = "scale(0.95)";
                setTimeout(() => card.remove(), 250);
            }
            updateUIWithStats(data.stats);
            showToast("Log entry deleted.", "info");
        }
    } catch (err) {
        showToast("Failed to delete log.", "error");
    }
}

function showToast(message, type = "info") {
    const toast = document.createElement("div");
    let bg = "bg-slate-800 text-slate-200 border-slate-700";
    if (type === "success") bg = "bg-emerald-950 text-emerald-200 border-emerald-500/40";
    if (type === "error") bg = "bg-red-950 text-red-200 border-red-500/40";

    toast.className = `fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl border shadow-2xl text-sm font-medium transition-all transform translate-y-2 opacity-0 ${bg}`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.classList.remove("translate-y-2", "opacity-0");
    }, 10);

    setTimeout(() => {
        toast.classList.add("translate-y-2", "opacity-0");
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}
