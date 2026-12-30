"use strict";

const directoryNames = { students: "Sinh viên", lecturers: "Giảng viên", classes: "Lớp học phần" };
const personCode = (kind, id) => (kind === "students" ? "SV " : "GV ") + id;
const dateText = (day) => (day ? day.split("-").reverse().join("/") : "—");
const courseName = (r) =>
  `<a class="dir-name" href="#classes/${r.id}">${esc(r.label)}</a><small>${r.id} · ${esc(r.code)}</small>`;
const detailsLink = (kind, id) =>
  `<a class="link" href="#${kind}/${id}">Chi tiết ${icon("chevron-right")}</a>`;
const activeLabel = (active) =>
  active == null ? "—" : active ? badge("Có hiệu lực", "green") : badge("Tạm ngưng", "amber");

function directoryTable(kind, rows, filtered) {
  const empty = "Không có kết quả phù hợp. Thử đổi mã hoặc bỏ bộ lọc.";
  if (kind === "classes")
    return table(
      ["Lớp học phần", "Danh mục", "Sinh viên", "Giảng viên", "Bài tập", "Quiz", ""],
      rows.map((r) => [
        courseName(r),
        esc(r.category),
        fmt(r.students),
        fmt(r.lecturers),
        fmt(r.assignments),
        fmt(r.quizzes),
        detailsLink(kind, r.id),
      ]),
      empty,
    );
  const student = kind === "students";
  return table(
    [
      directoryNames[kind],
      student ? "Tổng lớp đã ghi danh" : "Tổng lớp giảng dạy",
      ...(student
        ? ["Lượt nộp bài", "Quiz hoàn thành"]
        : [filtered ? "Sinh viên tại lớp" : "Sinh viên phụ trách"]),
      filtered ? "Ngày ghi danh" : "Ghi danh gần nhất",
      filtered ? "Ghi danh tại lớp" : "Lớp có hiệu lực",
      "",
    ],
    rows.map((r) => [
      `<a class="person-id" href="#${kind}/${r.id}"><span class="role-icon ${student ? "student" : "lecturer"}">${icon(student ? "graduation-cap" : "presentation")}</span><span>${r.fullName ? `<span class="person-name">${esc(r.fullName)}</span><small>${personCode(kind, r.id)}</small>` : personCode(kind, r.id)}</span></a>`,
      fmt(r.totalCourses),
      ...(student ? [fmt(r.submitted), fmt(r.finished)] : [fmt(r.learners)]),
      dateText(r.joined),
      filtered ? activeLabel(r.activeCount) : fmt(r.activeCount),
      detailsLink(kind, r.id),
    ]),
    empty,
  );
}

async function directory(kind, id, token) {
  const params = new URLSearchParams(location.hash.split("?")[1]);
  const base = "directory/" + kind;
  if (id) {
    const record = await api(base + "/" + id);
    if (token !== version) return;
    tools.innerHTML = `<a class="btn" href="#${kind}">${icon("arrow-left")}Danh sách ${directoryNames[kind].toLowerCase()}</a>`;
    if (kind !== "classes") {
      personPage(kind, record);
      return;
    }
    $("#title").textContent = record.label;
    $("#subtitle").textContent = [record.id, record.code, record.category].filter(Boolean).join(" · ");
    content.innerHTML =
      metrics([
        ["Sinh viên", fmt(record.students), "graduation-cap", "#1679c4"],
        ["Giảng viên", fmt(record.lecturers), "presentation", "#785bd6"],
        ["Bài tập", fmt(record.assignments), "notebook-pen", "#0e9e83"],
        ["Quiz", fmt(record.quizzes), "list-checks", "#df8b17"],
      ]) +
      `<div class="panel stack directory">
    <div class="dir-tabs">${["students", "lecturers"].map((k) => `<a href="#classes/${id}?role=${k}" data-role="${k}">${directoryNames[k]} · ${fmt(record[k])}</a>`).join("")}</div>
    <div id="directory-list"></div></div>`;
    kind = params.get("role") === "lecturers" ? "lecturers" : "students";
    $('[data-role="' + kind + '"]').setAttribute("aria-current", "page");
  } else {
    content.innerHTML = '<section class="panel directory" id="directory-list"></section>';
  }
  const classes = kind === "classes";
  const courses = classes || id ? [] : await allRows("courses");
  if (token !== version) return;
  const name = directoryNames[kind].toLowerCase();
  const filterField = classes ? "category" : "course";
  const placeholder = classes
    ? "Mã lớp, tên lớp hoặc tên viết tắt"
    : kind === "students"
      ? "Họ tên hoặc mã sinh viên (SV 56)"
      : "Họ tên hoặc mã giảng viên (GV 3)";
  const list = $("#directory-list");
  list.innerHTML = `<form class="dir-filters" id="dir-filter">
  <label class="dir-query">${icon("search")}<input type="search" name="q" maxlength="120" aria-label="Tìm ${name}" placeholder="${placeholder}"></label>
  ${id ? "" : `<select name="${filterField}" aria-label="${classes ? "Danh mục" : "Lớp học phần"}"></select>`}
  <button class="primary">${icon("search")}Tìm kiếm</button>
  ${button("dir-reset", "Đặt lại", "rotate-ccw")}</form>
  <div class="panel-head"><h2>Danh sách ${name} <span id="dir-count"></span></h2><small id="dir-info"></small></div>
  <div id="dir-rows" class="stack"></div>
  <div class="row" id="pager"></div>`;
  const form = $("#dir-filter"),
    search = form.elements.q,
    selectField = form.elements[filterField];
  search.value = history.state?.personQuery || params.get("q") || "";
  if (!classes && !id)
    selectField.innerHTML = opts(
      [["", "Tất cả lớp học phần"], ...courses.map((r) => [r.id, r.id + " · " + r.label])],
      params.get("course"),
    );
  let seq = 0,
    delay;
  async function load(n = 1) {
    if (token !== version) return;
    clearTimeout(delay);
    const current = ++seq;
    const filters = new URLSearchParams(new FormData(form));
    if (classes && !selectField.options.length && params.get("category"))
      filters.set("category", params.get("category"));
    filters.set("page", n);
    if (id) filters.set("role", kind);
    for (const k of ["q", "course", "category"]) if (!filters.get(k)) filters.delete(k);
    const visible = new URLSearchParams(filters);
    if (!classes) visible.delete("q");
    const url = "#" + page + (id ? "/" + id : "") + "?" + visible;
    if (id) filters.set("course", id);
    $("#dir-info").textContent = "Đang tải…";
    const d = await api("directory/" + kind + "?" + filters);
    if (current !== seq || token !== version) return;
    history.replaceState(classes ? null : { personQuery: search.value }, "", url);
    if (classes && !selectField.options.length)
      selectField.innerHTML = opts(
        [
          ["", "Tất cả danh mục"],
          ...d.categories.map((r) => [r.id, r.id + " · " + (r.label || "Chưa đặt tên")]),
        ],
        filters.get("category"),
      );
    $("#dir-count").textContent = fmt(d.total);
    const filtered = filters.has("course");
    $("#dir-info").textContent = classes
      ? "Số liệu theo từng lớp"
      : filtered
        ? kind === "students"
          ? "Lượt nộp bài và Quiz chỉ tính trong lớp đã chọn"
          : "Sĩ số của lớp đã chọn"
        : "Theo vai trò ghi danh";
    $("#dir-rows").innerHTML = directoryTable(kind, d.rows, filtered);
    pager(d, async (next) => {
      await load(next);
      if (token === version) list.scrollIntoView({ block: "start" });
    });
    $("#pager").hidden = d.total <= 20;
    icons();
  }
  form.onsubmit = (e) => {
    e.preventDefault();
    attempt(() => load());
  };
  search.oninput = () => {
    ++seq;
    clearTimeout(delay);
    delay = setTimeout(() => attempt(() => load()), 300);
  };
  if (selectField) selectField.onchange = () => attempt(() => load());
  $("#dir-reset").onclick = () => {
    search.value = "";
    if (selectField) selectField.value = "";
    attempt(() => load());
  };
  const first = Number(params.get("page"));
  await load(Number.isInteger(first) && first > 0 && first <= 1000000 ? first : 1);
}

function personPage(kind, record) {
  const student = kind === "students",
    rows = record.courses;
  const sum = (key) => fmt(rows.reduce((s, r) => s + Number(r[key] || 0), 0));
  $("#title").textContent =
    (record.fullName || directoryNames[kind]) + " · " + personCode(kind, record.id);
  $("#subtitle").textContent = student
    ? "Hoạt động học tập theo từng lớp học phần"
    : "Các lớp học phần được phân công giảng dạy";
  const cards = [
    [student ? "Lớp đã ghi danh" : "Lớp giảng dạy", fmt(rows.length), "book-open", "#1679c4"],
    ["Ghi danh có hiệu lực", sum("active"), "circle-check", "#0e9e83"],
    [
      student ? "Lượt nộp bài" : "Bài tập",
      sum(student ? "submitted" : "assignments"),
      "file-up",
      "#ef9320",
    ],
    [
      student ? "Quiz hoàn thành" : "Quiz",
      sum(student ? "finished" : "quizzes"),
      "list-checks",
      "#785bd6",
    ],
  ];
  const list = table(
    [
      "Lớp học phần",
      "Ngày ghi danh",
      "Trạng thái",
      ...(student ? ["Lượt nộp", "Quiz hoàn thành", "Điểm TB / 10"] : ["Sinh viên", "Bài tập", "Quiz"]),
    ],
    rows.map((r) => [
      courseName(r),
      dateText(r.joined),
      activeLabel(r.active),
      ...(student
        ? [r.submitted, r.finished, r.meanScore == null ? "—" : fmt(r.meanScore)]
        : [r.students, r.assignments, r.quizzes]),
    ]),
  );
  const note = student
    ? "Điểm tổng mô phỏng là trung bình các điểm hợp lệ trên thang 10. Bỏ qua điểm danh, mục chưa chấm, điểm ẩn và bị loại. Dấu — cho biết chưa có điểm phù hợp."
    : "Số sinh viên và hoạt động tính riêng cho từng lớp. Chọn tên lớp để xem danh sách thành viên.";
  content.innerHTML =
    metrics(cards) +
    panel(student ? "Lớp đã ghi danh" : "Lớp giảng dạy", list + `<p class="chartnote">${note}</p>`);
}
