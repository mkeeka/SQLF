const table = document.querySelector(".standings")
const headers = table.tHead.rows[0].cells;
const body = table.tBodies[0];

for (const header of headers) {
    header.querySelector("button").addEventListener("click", () => {
       const ascending = header.getAttribute("aria-sort") !== "ascending";
       const column = header.cellIndex;
       const rows = Array.from(body.rows);

       rows.sort((a, b) => {
          const left = a.cells[column].dataset.sort;
          const right = b.cells[column].dataset.sort;
          const order = header.dataset.type === "text"
              ? left.localeCompare(right)
              : Number(left) - Number(right);
          return ascending ? order : -order;
       });

       body.append(...rows);
       for (const cell of headers) cell.removeAttribute("aria-sort");
       header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    });
}