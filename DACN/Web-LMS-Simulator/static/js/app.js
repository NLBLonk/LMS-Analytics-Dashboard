"use strict";
const $ = (s) => document.querySelector(s),
  all = (s) => [...document.querySelectorAll(s)];
const esc = (v) =>
  String(v ?? "—").replace(
    /[&<>"']/g,
    (x) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[x],
  );
const fmt = (v) => Number(v).toLocaleString("vi-VN", { maximumFractionDigits: 2 });
const icon = (n) => `<i data-lucide="${n}"></i>`,
  icons = () => lucide.createIcons();
const button = (id, text, i, cls = "") =>
  `<button type="button" id="${id}" class="${cls}">${i ? icon(i) : ""}${text}</button>`;
const badge = (t, cls = "") => `<span class="badge ${cls}">${esc(t)}</span>`;
const pretty = (obj) => `<pre>${esc(JSON.stringify(obj, null, 2))}</pre>`;
const head = (title, right = "") => `<div class="panel-head"><h2>${title}</h2>${right}</div>`;
const panel = (title, body, right = "") =>
  `<section class="panel">${head(title, right)}${body}</section>`;
const field = (label, name, type = "number", val = "", extra = "") =>
  `<label>${label}<input name="${name}" type="${type}" value="${esc(val)}" ${extra}></label>`;
const select = (label, name, opts, extra = "") =>
  `<label>${label}<select name="${name}" ${extra}>${opts}</select></label>`;
const opts = (list, choice) =>
  list
    .map(([v, t]) => `<option value="${esc(v)}" ${v == choice ? "selected" : ""}>${esc(t)}</option>`)
    .join("");
const formData = (form) => Object.fromEntries(new FormData(form));
const kinds = ["GhiDanh", "NopBai", "LanLamQuiz", "Diem"];
const names = ["Ghi danh", "Nộp bài", "Làm Quiz", "Điểm số"];
const createKinds = ["TaoLop", "TaoGiangVien", "TaoSinhVien", "TaoQuiz", "TaoBaiTap"];
const palette = ["#1679c4", "#11a99b", "#8462dc", "#f5a524", "#365880", "#b9528b", "#138453", "#a16638", "#5272d6"];
const labels = {
  GhiDanh: "Ghi danh",
  NopBai: "Nộp bài",
  LanLamQuiz: "Làm Quiz",
  Diem: "Điểm số",
  BoSung: "Bổ sung",
  HoanTac: "Hoàn tác",
  idle: "Sẵn sàng",
  running: "Đang chạy",
  paused: "Tạm dừng",
  stopping: "Đang dừng",
  finished: "Đã hoàn thành",
  stopped: "Đã dừng",
  error: "Lỗi",
  undone: "Đã hoàn tác",
  ok: "Thành công",
  skip: "Bỏ qua",
  fail: "Thất bại",
  TaoLop: "Tạo lớp học phần",
  TaoGiangVien: "Tạo giảng viên",
  TaoSinhVien: "Tạo sinh viên",
  TaoQuiz: "Tạo Quiz",
  TaoBaiTap: "Tạo bài tập",
  BUILD: "Tạo dữ liệu mới",
  AUTO: "Tự động",
  BATCH: "Hàng loạt",
  DEMO: "Trình diễn",
  MANUAL: "Thủ công",
  SAMPLE: "Mẫu",
  IMPUTE: "Bổ sung",
};
const pages = [
  ["dashboard", "Tổng quan", "layout-dashboard", "Theo dõi dữ liệu LMS và điều khiển phiên mô phỏng"],
  ["enrollments", "Ghi danh", "user-round-plus", "Ghi danh sinh viên vào lớp học phần"],
  ["submissions", "Bài tập", "notebook-pen", "Quản lý bản nháp và các lần nộp bài cá nhân"],
  ["quiz", "Quiz", "list-checks", "Mô phỏng lượt làm bài và kết quả Quiz"],
  ["grades", "Điểm số", "graduation-cap", "Chấm bài và cập nhật kết quả học tập"],
  ["students", "Sinh viên", "users-round", "Danh sách loại trừ tài khoản có vai trò giảng viên ở bất kỳ lớp nào."],
  ["lecturers", "Giảng viên", "presentation", "Tra cứu giảng viên và các lớp phụ trách"],
  ["classes", "Lớp học phần", "library-big", "Tra cứu lớp, danh sách thành viên và hoạt động học tập"],
  ["simulation", "Mô phỏng sự kiện", "bot", "Ghi danh, nộp bài, làm Quiz và chấm điểm trên dữ liệu đã có"],
  ["create", "Tạo dữ liệu mới", "folder-plus", "Chọn một hoặc nhiều loại dữ liệu và nhập số lượng cho từng loại"],
  ["quality", "Chất lượng dữ liệu", "database-zap", "Rà soát dữ liệu thiếu và tính toàn vẹn của bảng"],
  ["erd", "Sơ đồ dữ liệu", "network", "Chọn một bảng để xem các cột, kiểu dữ liệu và quan hệ khóa ngoại."],
  ["settings", "Cấu hình hệ thống", "settings", "Kiểm tra kết nối và cấu hình mặc định"],
];
let page = "",
  version = 0,
  health = {},
  defaults = {},
  charts = [],
  dashboardData,
  chartMode = "history",
  period = 84,
  timer,
  busy = false;
const content = $("#content"),
  tools = $("#tools"),
  dry = $("#dry"),
  modal = $("#popup");
const sections = {
  dashboard: "Điều hành",
  enrollments: "Nghiệp vụ LMS",
  students: "Danh bạ",
  simulation: "Mô phỏng & dữ liệu",
  settings: "Hệ thống",
};
$("#nav").innerHTML = pages
  .map(
    ([id, t, i]) =>
      (sections[id] ? `<p>${sections[id]}</p>` : "") + `<a href="#${id}">${icon(i)}${t}</a>`,
  )
  .join("");
$("#menu").onclick = () => document.body.classList.toggle("fold");
$("#shade").onclick = () => document.body.classList.remove("fold");
$("#close").onclick = () => modal.close();
function toast(t, err = false) {
  const box = $("#toast");
  box.textContent = t;
  box.hidden = false;
  box.className = err ? "err" : "";
  clearTimeout(timer);
  timer = setTimeout(() => (box.hidden = true), 4500);
}
function dialog(title, body, action = "", callback = null) {
  $("#dialogtitle").textContent = title;
  $("#body").innerHTML = body;
  $("#foot").innerHTML =
    button("cancel", action ? "Hủy" : "Đóng") +
    (action ? button("confirm", action, "check", "primary") : "");
  $("#cancel").onclick = () => modal.close();
  if (callback)
    $("#confirm").onclick = () => {
      modal.close();
      attempt(callback);
    };
  if (!modal.open) modal.showModal();
  icons();
}
const confirmAction = (t, body, fn) => dialog(t, body, "Xác nhận", fn);
function attempt(fn) {
  return Promise.resolve()
    .then(fn)
    .catch((e) => {
      toast(e.message, true);
      console.error(e);
    });
}
async function api(path, data) {
  const config = data
    ? {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": $("meta[name=csrf]").content,
          "Idempotency-Key": Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-"),
        },
        body: JSON.stringify(data),
      }
    : {};
  const r = await fetch("/api/" + path, config);
  if (r.status === 401) throw Error("Cần đăng nhập lại.");
  const j = await r.json();
  if (!j.ok) throw Error(j.error);
  return j.data;
}
async function mutate(path, p, done) {
  if (busy) return;
  busy = true;
  document.body.setAttribute("aria-busy", "true");
  const btns = all("main button:not(:disabled)");
  btns.forEach((b) => (b.disabled = true));
  toast("Đang xử lý yêu cầu…");
  try {
    const result = await api(path, { ...p, dry: dry.checked, confirm: !dry.checked });
    toast("Đã thực hiện thành công");
    if (done) await done(result);
  } catch (e) {
    dialog("Không thể thực hiện", esc(e.message));
  } finally {
    busy = false;
    document.body.removeAttribute("aria-busy");
    btns.forEach((b) => (b.disabled = false));
  }
}
dry.onchange = () => {
  if (!dry.checked) {
    dry.checked = true;
    confirmAction(
      "Bật chế độ ghi",
      `Mọi thay đổi được xác nhận sẽ lưu vào <b>${esc(health.database)}</b>. Dữ liệu nguồn vẫn được bảo toàn.`,
      () => {
        dry.checked = false;
        refreshStatus();
        if (page === "dashboard") attempt(dashboard);
      },
    );
  } else {
    refreshStatus();
    if (page === "dashboard") attempt(dashboard);
  }
};
function table(headers, rows, empty = "Chưa có dữ liệu.") {
  return rows.length
    ? `<div class="tablewrap"><table><thead><tr>${headers.map((h) => "<th>" + h + "</th>").join("")}</tr></thead><tbody>${rows.map((row) => "<tr>" + row.map((x) => "<td>" + x + "</td>").join("") + "</tr>").join("")}</tbody></table></div>`
    : `<div class="empty">${empty}</div>`;
}
const stateBadge = (s) =>
  badge(
    labels[s] || s,
    {
      running: "green",
      ok: "green",
      finished: "green",
      paused: "amber",
      skip: "amber",
      error: "red",
      fail: "red",
      idle: "blue",
    }[s],
  );
function eventsTable(rows, empty = "Chưa có sự kiện. Bắt đầu mô phỏng để xem kết quả tại đây.") {
  return table(
    ["Thời gian", "Nghiệp vụ", "Người dùng", "Lớp", "Trạng thái", "Nội dung"],
    rows.map((r) => [
      esc(r.ts),
      esc(labels[r.kind] || r.kind),
      r.uid ? (r.kind === "TaoGiangVien" ? "GV " : "SV ") + r.uid : "—",
      esc(r.course),
      stateBadge(r.status),
      esc(r.message),
    ]),
    empty,
  );
}
function metrics(data) {
  return (
    '<div class="metrics">' +
    data
      .map(
        ([title, value, i, tone, note]) =>
          `<div class="metric"><div class="tile" style="--tone:${tone};--wash:${tone}16">${icon(i)}</div><div><div class="label">${title}</div><div class="value">${value}</div>${note ? "<small>" + note + "</small>" : ""}</div></div>`,
      )
      .join("") +
    "</div>"
  );
}
function duration(s) {
  return [Math.floor(s / 3600), Math.floor(s / 60) % 60, Math.floor(s) % 60]
    .map((n) => ("0" + n).slice(-2))
    .join(":");
}
function controls(e) {
  const active = ["running", "paused", "stopping"].includes(e.state);
  tools.innerHTML =
    button("start", e.state === "paused" ? "Tiếp tục" : page === "create" ? "Bắt đầu tạo" : "Bắt đầu", "play", "primary") +
    button("pause", "Tạm dừng", "pause") +
    button("stop", "Dừng", "square", active ? "danger" : "");
  $("#start").disabled = active ? e.state !== "paused" : $("#auto")?.dataset.valid === "false";
  $("#pause").disabled = e.state !== "running";
  $("#stop").disabled = !active || e.state === "stopping";
  dry.disabled = active;
  $("#start").onclick = () => (e.state === "paused" ? command("resume") : launch());
  $("#pause").onclick = () => command("pause");
  $("#stop").onclick = () => command("stop");
}
function command(cmd, p = {}) {
  if (cmd === "start" && $("#live"))
    $("#live").innerHTML = '<div class="empty">Đang chuẩn bị phiên…</div>';
  return mutate("simulation/" + cmd, p, (e) => {
    showEngine(e);
    toast((e.mode === "BUILD" ? "Tạo dữ liệu" : "Mô phỏng") + " · " + labels[e.state]);
  });
}
function rosterSummary(plan) {
  const teachers = plan.existingLecturers?.length || 0;
  const students = plan.existingStudents?.length || 0;
  if (!teachers && !students) return "";
  return " Thêm " + [teachers && fmt(teachers) + " giảng viên", students && fmt(students) + " sinh viên"]
    .filter(Boolean).join(" và ") + " có sẵn vào " + (plan.counts.TaoLop > 1 ? "từng lớp mới." : "lớp mới.");
}
function launch(custom) {
  try {
    const p = custom || ($("#auto") ? readOptions($("#auto")) : { ...defaults, mode: "AUTO" });
    const run = () => command("start", p);
    const buildNote = p.mode === "BUILD" ? "<p>"+(p.courses.length ? "Lớp #"+p.courses[0]+" · " : p.counts.TaoLop ? "" : "Chưa gắn vào lớp · ")+
      createKinds.filter(k=>p.counts[k]).map(k=>labels[k]+" × "+fmt(p.counts[k])).join(" · ") + (p.questionCount ? " · " + fmt(p.questionCount) + " câu/Quiz" : "") + "." + rosterSummary(p) + "</p>" : "";
    if (dry.checked) run();
    else
      confirmAction(
        "Bắt đầu ghi dữ liệu",
        `Chế độ ${labels[p.mode]} · tối đa ${p.mode === "DEMO" ? 4 : p.total} ${p.mode === "BUILD" ? "mục" : "sự kiện"} vào ${esc(health.database)}.` + buildNote,
        run,
      );
  } catch (e) {
    dialog("Cấu hình chưa hợp lệ", esc(e.message));
  }
}
const lastRun = {};
function showEngine(e) {
  const dest = $("#status");
  if (!dest) return;
  const route = e.mode === "BUILD" ? "create" : "simulation";
  const creating = page === "create";
  if (["finished", "stopped", "error"].includes(e.state)) lastRun[route] = e;
  if (page !== "dashboard" && page !== route) {
    if (["running", "paused", "stopping"].includes(e.state)) {
      tools.innerHTML = "";
      dry.disabled = true;
      dest.dataset.state = "busy";
      dest.innerHTML = `${stateBadge(e.state)}<span>Đang có phiên khác. Chờ phiên kết thúc hoặc <a class="link" href="#${route}">mở ${creating ? "Mô phỏng sự kiện" : "Tạo dữ liệu mới"}</a> để điều khiển.</span>`;
      return;
    }
    e = lastRun[page] || { state: "idle", mode: creating ? "BUILD" : "AUTO", elapsed: 0,
      ok: 0, skip: 0, fail: 0, recent: [] };
  }
  if (!$("#start") || dest.dataset.state !== e.state) controls(e);
  dest.dataset.session = e.sid || "";
  dest.dataset.state = e.state;
  const n = e.ok + e.skip + e.fail;
  dest.innerHTML = `${stateBadge(e.state)}<span>${icon("sliders-horizontal")}${e.dry && e.sid ? "Chạy thử · " : ""}${labels[e.mode]}</span><i class="sep"></i><span>${icon("layers")}${e.sid ? "Phiên " + e.sid.slice(0, 8) : "Chưa có phiên"}</span><span>${icon("timer")}${duration(e.elapsed)}</span><div class="push"></div><span>${icon("refresh-cw")}Cập nhật ${new Date().toLocaleTimeString("vi-VN", { hour12: false })}</span>`;
  const unit = creating ? "mục" : "sự kiện";
  if ($("#progress"))
    $("#progress").innerHTML =
      `<div class="row"><b>${n} / ${e.total || "—"} ${unit}</b><div class="push"></div>${fmt(n / Math.max(1, e.elapsed))} ${unit}/giây</div><progress max="${e.total || 1}" value="${n}"></progress><div class="row">${badge(e.ok + " thành công", "green")}${badge(e.fail + " thất bại", "red")}${badge(e.skip + " bỏ qua", "amber")}</div>`;
  if ($("#live"))
    $("#live").innerHTML =
      (e.error ? `<p class="hint">${esc(e.error)}</p>` : "") + eventsTable(e.recent, creating ? "Chưa có dữ liệu mới." : undefined);
  if ($("#comparison")) {
    const counts = Object.entries(e.created || {}).map(([k,n]) => badge(labels[k]+" · "+fmt(n), "green")).join("");
    const ids=e.newCourses || [];
    const courses=ids.length ? '<div class="row" style="margin-bottom:12px;max-height:120px;overflow:auto"><b>Lớp mới</b>' +
      ids.map(id=>e.dry ? badge("#"+id,"blue") : '<a class="link" href="#classes/'+id+'">#'+id+'</a>').join("") + '</div>' : "";
    $("#comparison").innerHTML = courses + (counts ? `<div class="row" style="margin-bottom:12px">${counts}</div>` : "") +
      (e.result ? compare(e.baseline, e.result, creating) : e.sid ? "Chờ kết quả của phiên." : "Chưa có kết quả.");
  }
  icons();
}
const compare = (a, b, creating = false) =>
  table(
    ["Nghiệp vụ", "Trước", "Sau", "Thay đổi"],
    [...kinds, "NguoiDung", "LopHocPhan", "HoatDong", "MucDiem"]
      .filter(k => a[k] != null && b[k] != null && ((!creating && kinds.includes(k)) || a[k] !== b[k]))
      .map(k => [labels[k] || ({NguoiDung:"Tài khoản", LopHocPhan:"Lớp học phần", HoatDong:"Hoạt động (gồm tổng kết)", MucDiem:"Mục điểm"})[k],
        fmt(a[k]), fmt(b[k]), (b[k] >= a[k] ? "+" : "") + fmt(b[k] - a[k])]),
  );
function destroyCharts() {
  charts.forEach((c) => c.destroy());
  charts = [];
}
function plot(d) {
  charts.splice(0, 2).forEach((c) => c.destroy());
  let labelsX = d.history.labels,
    series = d.history.series;
  const sample = d.engine.dry && dry.checked ? d.engine.recent : [];
  const eventMode = chartMode !== "history";
  const eventKinds = chartMode === "create" ? createKinds : kinds;
  if (eventMode) {
    const logs = (sample.length
      ? sample.map((e) => ({ ...e, minute: e.ts.slice(0, 16), n: 1 }))
      : d.series).filter(r => eventKinds.includes(r.kind));
    const keys = [...new Set(logs.map((r) => r.minute))].sort().slice(-12);
    labelsX = keys.map((t) => t.slice(11));
    series = eventKinds.map((k) =>
      keys.map((t) => logs.filter((r) => r.kind === k && r.minute === t).reduce((s, r) => s + r.n, 0)),
    );
  }
  const chartNames = eventMode ? eventKinds.map(k => labels[k]) : names,
    data = eventMode ? series.map((a) => a.reduce((s, n) => s + n, 0)) : kinds.map((k) => d.counts[k]);
  const total = data.reduce((s, n) => s + n, 0);
  $("#ringLabel").innerHTML =
    `<strong>${fmt(total)}</strong><small>${chartMode === "events" ? "sự kiện" : "mục"}</small>`;
  $("#legend").innerHTML = chartNames
    .map(
      (n, i) =>
        `<span><i style="background:${palette[i]}"></i>${n}<b>${fmt(total ? Math.round((data[i] * 1000) / total) / 10 : 0)}%</b></span>`,
    )
    .join("");
  $("#period").hidden = eventMode;
  $("#chartNote").textContent = eventMode
    ? sample.length
      ? "Lọc trong 15 thao tác chạy thử gần nhất"
      : "Các phút phát sinh gần nhất"
    : "Theo ngày nghiệp vụ, bỏ qua điểm chưa chấm · đến " + d.last.split("-").reverse().join("/");
  $("#ringTitle").textContent = chartMode === "create" ? "Phân bố dữ liệu mới" : eventMode ? "Phân bố sự kiện" : "Cơ cấu hoạt động";
  $("#blank").hidden = !!labelsX.length;
  Chart.defaults.font.family = '"Segoe UI",Arial,sans-serif';
  Chart.defaults.color = "#687e97";
  const base = { responsive: true, maintainAspectRatio: false, animation: false };
  const ctx = $("#line").getContext("2d");
  const resultChart = charts.pop();
  charts.push(
    new Chart(ctx, {
      type: "line",
      data: {
        labels: labelsX,
        datasets: series.map((values, i) => {
          const g = ctx.createLinearGradient(0, 0, 0, 230);
          g.addColorStop(0, palette[i] + "25");
          g.addColorStop(1, palette[i] + "00");
          return {
            label: chartNames[i],
            data: values,
            tension: 0.32,
            fill: true,
            borderColor: palette[i],
            backgroundColor: g,
            pointBackgroundColor: "#fff",
            pointBorderColor: palette[i],
            pointRadius: values.length > 15 ? 1 : 3,
            borderWidth: 2.4,
            pointHoverRadius: 5,
          };
        }),
      },
      options: {
        ...base,
        interaction: { intersect: false, mode: "index" },
        plugins: {
          legend: {
            position: "bottom",
            align: "center",
            labels: {
              usePointStyle: true,
              pointStyle: "circle",
              boxHeight: 6,
              boxWidth: 6,
              padding: 16,
              font: { size: 12 },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            border: { display: false },
            ticks: { maxRotation: 0, maxTicksLimit: 9 },
          },
          y: {
            beginAtZero: true,
            border: { display: false },
            grid: { color: "#eaf0f6" },
            ticks: { precision: 0, maxTicksLimit: 6, padding: 7 },
          },
        },
      },
    }),
  );
  charts.push(
    new Chart($("#ring"), {
      type: "doughnut",
      data: {
        labels: chartNames,
        datasets: [{ data, backgroundColor: palette, borderWidth: 2, borderRadius: 3 }],
      },
      options: { ...base, cutout: "72%", plugins: { legend: { display: false } } },
    }),
  );
  if (resultChart) charts.push(resultChart);
}
async function dashboard() {
  const token = version,
    d = await api("dashboard?period=" + period);
  if (token !== version) return;
  dashboardData = d;
  const e = d.engine,
    counts = d.counts,
    preview = dry.checked && e.dry && e.sid;
  const total = preview ? e.ok + e.fail + e.skip : d.events.reduce((s, r) => s + r.n, 0);
  const ok = preview ? e.ok : d.events.filter((r) => r.status === "ok").reduce((s, r) => s + r.n, 0);
  const delta = Object.fromEntries(d.delta.map((r) => [r.target, r.n]));
  const cards = [
    ["Sinh viên", fmt(counts.NguoiDung), "users-round", "#1679c4"],
    ["Lớp học phần", fmt(counts.LopHocPhan), "book-open", "#785bd6"],
    ...kinds.map((k, i) => [
      ["Lượt ghi danh", "Lượt nộp bài", "Lượt làm Quiz", "Bản ghi điểm"][i],
      fmt(counts[k]),
      ["user-round-check", "file-up", "clipboard-check", "award"][i],
      ["#0e9e83", "#ef9320", "#4976d1", "#9354c7"][i],
      [delta[k] ? "+" + fmt(delta[k]) + " mô phỏng" : "", { GhiDanh: "không tính giảng viên", LanLamQuiz: "không tính điểm danh" }[k]].filter(Boolean).join(" · "),
    ]),
    [preview ? "Sự kiện chạy thử" : "Sự kiện mô phỏng", fmt(total), "activity", "#138dac"],
    ["Tỷ lệ thành công", total ? fmt((ok * 100) / total) + "%" : "—", "circle-check-big", "#16a34a"],
  ];
  if (!$("#metrics")) {
    content.innerHTML = `<div class="panel status" id="status"></div><div id="metrics"></div>
 <div class="pair">
 <section class="panel">${head(
   "Hoạt động theo thời gian",
   `<div class="row"><select id="source" aria-label="Nguồn biểu đồ"><option value="history">Dữ liệu LMS</option><option value="events">Sự kiện mô phỏng</option><option value="create">Tạo dữ liệu mới</option></select><select aria-label="Khoảng thời gian" id="period">${opts(
     [
       [84, "12 tuần"],
       [30, "30 ngày"],
       [14, "14 ngày"],
       [7, "7 ngày"],
     ],
     period,
   )}</select></div>`,
 )}
 <div class="canvas"><canvas id="line" aria-label="Hoạt động theo thời gian"></canvas><div id="blank" class="center muted" hidden>Chưa phát sinh sự kiện</div></div><p class="chartnote" id="chartNote"></p></section>
 <section class="panel">${head('<span id="ringTitle"></span>', icon("chart-pie"))}<div class="ring"><canvas id="ring" aria-label="Cơ cấu hoạt động"></canvas><div class="center" id="ringLabel"></div></div><div class="legend" id="legend"></div></section></div>
 <div id="recent"></div><div class="pair half"><div id="before"></div><div id="outcomes"></div></div>`;
    $("#source").value = chartMode;
    $("#source").onchange = (e) => {
      chartMode = e.target.value;
      plot(dashboardData);
    };
    $("#period").onchange = (event) => {
      period = +event.target.value;
      attempt(dashboard);
    };
  }
  $("#metrics").innerHTML = metrics(cards);
  $("#recent").innerHTML = panel(
    preview ? "Sự kiện chạy thử gần nhất" : "Sự kiện gần nhất",
    (e.error ? `<div class="hint">${esc(e.error)}</div>` : "") +
      eventsTable(preview ? e.recent : d.recent),
  );
  $("#before").innerHTML = panel(
    preview ? "Trước và sau chạy thử" : "Trước và sau mô phỏng",
    compare(preview && e.result ? e.baseline : d.base, preview && e.result ? e.result : d.tableCounts),
  );
  $("#outcomes").innerHTML = panel(
    "Kết quả sự kiện",
    '<div style="height:186px"><canvas id="result"></canvas></div>',
  );
  showEngine(e);
  destroyCharts();
  plot(d);
  const sums = ["ok", "skip", "fail"].map((k) =>
    preview ? e[k] : d.events.filter((r) => r.status === k).reduce((s, r) => s + r.n, 0),
  );
  charts.push(
    new Chart($("#result"), {
      type: "bar",
      data: {
        labels: ["Thành công", "Bỏ qua", "Thất bại"],
        datasets: [
          {
            data: sums,
            backgroundColor: ["#16a34a", "#f59e0b", "#dc2626"],
            borderRadius: 6,
            maxBarThickness: 28,
          },
        ],
      },
      options: {
        indexAxis: "y",
        animation: false,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
      },
    }),
  );
}
