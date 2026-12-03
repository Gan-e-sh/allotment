const studentRows = document.getElementById("studentRows");
const hallRows = document.getElementById("hallRows");
let latestResults = null;

function addStudent(id="", name="", subject="") {
  const tr = document.createElement("tr");
  tr.innerHTML = `<td><input aria-label="Student ID" placeholder="S${studentRows.children.length+1}" value="${escapeAttr(id)}"></td>
    <td><input aria-label="Student name" placeholder="Student name" value="${escapeAttr(name)}"></td>
    <td><input aria-label="Subject" placeholder="e.g. Mathematics" value="${escapeAttr(subject)}"></td>
    <td><button class="button delete" type="button">Remove</button></td>`;
  tr.querySelector("button").onclick = () => tr.remove();
  studentRows.appendChild(tr);
}
function addHall(name="", capacity="") {
  const tr = document.createElement("tr");
  tr.innerHTML = `<td><input aria-label="Hall name" placeholder="Hall ${hallRows.children.length+1}" value="${escapeAttr(name)}"></td>
    <td><input aria-label="Capacity" type="number" min="1" placeholder="e.g. 40" value="${escapeAttr(capacity)}"></td>
    <td><button class="button delete" type="button">Remove</button></td>`;
  tr.querySelector("button").onclick = () => tr.remove();
  hallRows.appendChild(tr);
}
function escapeAttr(value) {
  return String(value).replaceAll("&","&amp;").replaceAll('"',"&quot;").replaceAll("<","&lt;");
}
function readRows() {
  const students = [...studentRows.querySelectorAll("tr")].map(tr => {
    const v = [...tr.querySelectorAll("input")].map(x => x.value.trim());
    return {id:v[0], name:v[1], subject:v[2]};
  }).filter(x => x.id || x.name || x.subject);
  const halls = [...hallRows.querySelectorAll("tr")].map(tr => {
    const v = [...tr.querySelectorAll("input")].map(x => x.value.trim());
    return {name:v[0], capacity:Number(v[1])};
  }).filter(x => x.name || x.capacity);
  return {students, halls};
}
document.getElementById("addStudent").onclick = () => addStudent();
document.getElementById("addHall").onclick = () => addHall();
document.getElementById("sampleBtn").onclick = () => {
  studentRows.innerHTML = ""; hallRows.innerHTML = "";
  [
    ["S1","Aarav","Mathematics"],["S2","Diya","Mathematics"],
    ["S3","Kabir","Physics"],["S4","Meera","Physics"],
    ["S5","Ishaan","Chemistry"],["S6","Anaya","Chemistry"],
    ["S7","Rohan","Mathematics"],["S8","Sara","Physics"],
    ["S9","Arjun","Chemistry"],["S10","Tara","Mathematics"],
    ["S11","Vihaan","Physics"],["S12","Maya","Chemistry"]
  ].forEach(x => addStudent(...x));
  [["Hall A",5],["Hall B",4],["Hall C",3]].forEach(x => addHall(...x));
  document.getElementById("status").textContent = "Sample data loaded. You can edit it before generating.";
};
function renderCards(results) {
  const labels = {greedy:"Greedy",brute:"Brute Force",dp:"Dynamic Programming"};
  const badges = {
    valid: ["", "Valid arrangement"],
    timeout: ["warn", "Did not finish in time"],
    no_solution: ["fail", "No solution found"],
    skipped: ["fail", "Skipped"],
    invalid: ["fail", "Failed validation"]
  };
  document.getElementById("algorithmCards").innerHTML = ["greedy","brute","dp"].map(key => {
    const r = results[key];
    const [cls, text] = badges[r.status] || badges.invalid;
    const time = r.elapsed_ms === null ? "Not run" : `${r.elapsed_ms} ms`;
    const nodes = r.nodes ? `<div class="algo-meta">${r.nodes.toLocaleString()} search steps</div>` : "";
    return `<article class="algo-card"><h3>${labels[key]}</h3><div class="algo-label">Execution time</div>
      <div class="algo-time">${time}</div>${nodes}<p><span class="status ${cls}">${text}</span></p>
      <p>${escapeHTML(r.note || "")}</p></article>`;
  }).join("");
}
function escapeHTML(s) { return String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;"); }
function bestKey(results) {
  return ["greedy","dp","brute"].find(k => results[k] && results[k].success) || null;
}
function renderPlans(results) {
  const root = document.getElementById("seatingPlans");
  const key = bestKey(results);
  document.querySelectorAll(".download-bar button").forEach(b => b.disabled = !key);
  if (!key) {
    root.innerHTML = `<div class="note-box">No valid seating plan was found by the available methods. Try changing the data or increasing hall capacity.</div>`;
    return;
  }
  const r = results[key];
  root.innerHTML = `<p class="muted">Showing the ${r.method} arrangement. Each hall is a separate row.</p>` + r.halls.map(h => `
    <div class="hall-plan"><div class="hall-title"><h3>${escapeHTML(h.name)}</h3><span>${h.occupied} / ${h.capacity} seats used · ${h.empty} empty</span></div>
    <div class="seats">${Array.from({length:h.capacity},(_,i) => {
      const s = h.seats.find(x => x.seat === i+1);
      return s ? `<div class="seat"><b>${escapeHTML(s.id)} · ${escapeHTML(s.name)}</b><small>${escapeHTML(s.subject)}</small></div>` :
        `<div class="seat empty-seat"><b>Seat ${i+1}</b><small>Empty</small></div>`;
    }).join("")}</div></div>`).join("");
}
document.getElementById("runBtn").onclick = async () => {
  const status = document.getElementById("status");
  const payload = readRows();
  if (!payload.students.length || !payload.halls.length) { status.textContent = "Please add student and hall information."; return; }
  status.textContent = "Running algorithms…";
  const btn = document.getElementById("runBtn"); btn.disabled = true;
  try {
    const response = await fetch("/api/allocate", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not generate allocation.");
    latestResults = result;
    renderCards(result); renderPlans(result);
    document.getElementById("projectNote").textContent = result.project_note;
    document.getElementById("results").classList.remove("hidden");
    status.textContent = "Algorithm comparison completed.";
    document.getElementById("results").scrollIntoView({behavior:"smooth"});
  } catch (err) { status.textContent = err.message; }
  finally { btn.disabled = false; }
};
function csvCell(v) {
  let t = String(v ?? "");
  if (/^[=+\-@]/.test(t)) t = "'" + t;          // stop spreadsheet formula injection
  return `"${t.replaceAll('"','""')}"`;
}
function downloadCSV(rows, filename) {
  const csv = "\uFEFF" + rows.map(r => r.map(csvCell).join(",")).join("\r\n");   // BOM: Excel opens UTF-8 correctly
  const url = URL.createObjectURL(new Blob([csv], {type:"text/csv;charset=utf-8"}));
  const a = document.createElement("a");
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
document.getElementById("downloadBtn").onclick = () => {
  const key = latestResults && bestKey(latestResults);
  if (!key) return;
  const rows = [["Hall","Seat","Student ID","Student name","Subject"]];
  latestResults[key].halls.forEach(h => {
    for (let seat = 1; seat <= h.capacity; seat++) {
      const s = h.seats.find(x => x.seat === seat);
      rows.push(s ? [h.name, seat, s.id, s.name, s.subject] : [h.name, seat, "", "(empty)", ""]);
    }
  });
  downloadCSV(rows, "exam_seating_plan.csv");
};
document.getElementById("downloadCompareBtn").onclick = () => {
  if (!latestResults) return;
  const rows = [["Algorithm","Status","Execution time (ms)","Search steps","Students seated","Note"]];
  ["greedy","brute","dp"].forEach(k => {
    const r = latestResults[k];
    rows.push([r.method, r.status, r.elapsed_ms ?? "not run", r.nodes, r.assigned, r.note]);
  });
  downloadCSV(rows, "algorithm_comparison.csv");
};
document.getElementById("printBtn").onclick = () => window.print();

// Read CSV files in the browser (no extra Python package required).
function parseCSV(text) {
  const rows = [];
  let row = [], field = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i], next = text[i + 1];
    if (ch === '"' && quoted && next === '"') { field += '"'; i++; }
    else if (ch === '"') { quoted = !quoted; }
    else if (ch === "," && !quoted) { row.push(field.trim()); field = ""; }
    else if ((ch === "\n" || ch === "\r") && !quoted) {
      if (ch === "\r" && next === "\n") i++;
      row.push(field.trim());
      if (row.some(value => value !== "")) rows.push(row);
      row = []; field = "";
    } else field += ch;
  }
  row.push(field.trim());
  if (row.some(value => value !== "")) rows.push(row);
  if (!rows.length) throw new Error("The CSV file is empty.");
  const headers = rows.shift().map(h => h.trim().toLowerCase().replace(/^\uFEFF/, ""));
  return rows.map(values => {
    const obj = {};
    headers.forEach((header, index) => obj[header] = values[index] || "");
    return obj;
  });
}
function normalizeHeader(row, aliases) {
  const result = {};
  for (const [target, choices] of Object.entries(aliases)) {
    const found = choices.find(key => Object.prototype.hasOwnProperty.call(row, key));
    result[target] = found ? row[found] : "";
  }
  return result;
}
async function loadCSV(input, kind) {
  const file = input.files && input.files[0];
  if (!file) return;
  try {
    const rows = parseCSV(await file.text());
    if (kind === "students") {
      const parsed = rows.map(row => normalizeHeader(row, {
        id: ["id", "student_id", "student id"],
        name: ["name", "student_name", "student name"],
        subject: ["subject", "exam_subject", "exam subject"]
      }));
      if (parsed.some(x => !x.id || !x.name || !x.subject))
        throw new Error("Student CSV needs columns id, name and subject, with values in every row.");
      studentRows.innerHTML = "";
      parsed.forEach(x => addStudent(x.id, x.name, x.subject));
      document.getElementById("status").textContent = `${parsed.length} students loaded from ${file.name}.`;
    } else {
      const parsed = rows.map(row => normalizeHeader(row, {
        name: ["name", "hall_name", "hall name"],
        capacity: ["capacity", "seats", "seat_capacity", "seat capacity"]
      }));
      if (parsed.some(x => !x.name || !Number.isInteger(Number(x.capacity)) || Number(x.capacity) < 1))
        throw new Error("Hall CSV needs columns name and capacity. Capacity must be a positive whole number.");
      hallRows.innerHTML = "";
      parsed.forEach(x => addHall(x.name, Number(x.capacity)));
      document.getElementById("status").textContent = `${parsed.length} halls loaded from ${file.name}.`;
    }
  } catch (error) {
    document.getElementById("status").textContent = error.message;
  }
  input.value = "";
}
document.getElementById("studentCsv").addEventListener("change", function () {
  loadCSV(this, "students");
});
document.getElementById("hallCsv").addEventListener("change", function () {
  loadCSV(this, "halls");
});

for (let i=1;i<=5;i++) addStudent(`S${i}`,"","");
addHall("Hall A",30); addHall("Hall B",30);
