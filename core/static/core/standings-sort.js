const table = document.querySelector(".standings-scroll .fpl-table");
const control = document.querySelector(".standings-order");
const body = table.tBodies[0];
const sortHeaders = table.querySelectorAll("th[data-order]");

function sortStandings() {
    const order = control.querySelector("input:checked").value;
    const pointsKey = order === "week" ? "weekPoints" : "totalPoints";
    const rows = Array.from(body.rows);

    rows.sort((a, b) => {
        const points = Number(b.dataset[pointsKey]) - Number(a.dataset[pointsKey]);
        return points || Number(a.dataset.rank) - Number(b.dataset.rank);
    });

    if (rows.some((row, index) => row !== body.rows[index])) {
        body.append(...rows);
    }
    for (const header of sortHeaders) {
        if (header.dataset.order === order) {
            header.setAttribute("aria-sort", "descending");
        } else {
            header.removeAttribute("aria-sort");
        }
    }
}

control.addEventListener("change", sortStandings);
sortStandings();