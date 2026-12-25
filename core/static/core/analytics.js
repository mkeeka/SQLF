const season = document.querySelector(".captaincy-season");

if (season) {
    const button = season.querySelector("button");
    const status = season.querySelector("[role=status]");
    const table = season.querySelector("table");
    const weeks = JSON.parse(document.querySelector("#captaincy-weeks").textContent);
    const format = new Intl.NumberFormat(undefined, {
        maximumFractionDigits: 1,
        minimumFractionDigits: 1,
        signDisplay: "exceptZero",
    });
    const results = new Map();

    async function loadWeek(week) {
        const params = new URLSearchParams({manager: season.dataset.manager, gw: week});
        try {
            const response = await fetch(`${season.dataset.url}?${params}`);
            if (response.ok) {
                const {gap} = await response.json();
                results.set(week, gap);
            }
        } catch {
            // Leave failed weeks available for a retry.
        }
    }

    function renderResults() {
        let running = 0;
        let hasGap = false;
        table.tBodies[0].replaceChildren();
        for (const week of weeks) {
            const gap = results.get(week);
            if (gap === undefined) {
                hasGap = true;
            } else {
                running += gap;
            }
            const row = table.tBodies[0].insertRow();
            row.insertCell().textContent = week;
            row.insertCell().textContent = gap === undefined ? "-" : format.format(gap);
            row.insertCell().textContent = hasGap ? "-" : format.format(running);
        }
    }

    season.hidden = false;
    button.addEventListener("click", async () => {
        button.disabled = true;
        const pending = weeks.filter((week) => !results.has(week));
        for (const [index, week] of pending.entries()) {
            status.textContent = `Loading gameweek ${week} (${index + 1} of ${pending.length})...`;
            await loadWeek(week);
        }

        renderResults();
        table.hidden = false;
        const missing = weeks.length - results.size;
        status.textContent = missing
            ? `${missing} gameweek(s) unavailable. Running totals stop at the first missing week.`;
            : "Season-to-date extra captaincy points versus the average rival."
        button.hidden = missing === 0;
        button.disabled = false;
        button.textContent = "Retry missing weeks";
    });
}