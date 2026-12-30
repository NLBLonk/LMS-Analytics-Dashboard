async function allRows(url, limit = 500) {
  let rows = [],
    n = 1,
    r;
  do {
    r = await api(url + (url.includes("?") ? "&" : "?") + "limit=" + limit + "&page=" + n++);
    rows.push(...r.rows);
  } while (r.more);
  return rows;
}
const buildTypes = [
  ["TaoSinhVien", "Sinh viên", 30],
  ["TaoGiangVien", "Giảng viên", 1],
  ["TaoLop", "Lớp học phần", 1],
  ["TaoQuiz", "Quiz", 2],
  ["TaoBaiTap", "Bài tập", 3],
];
const fold = (s) =>
  (s || "")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase()
    .replaceAll("đ", "d")
    .trim()
    .replace(/\s+/g, " ");
const rosterRoles = [
  ["existingLecturers", "Giảng viên", "GV"],
  ["existingStudents", "Sinh viên", "SV"],
];
function rosterFields() {
  return `<div class="wide" id="roster" hidden>
    <b>Thành viên có sẵn (tùy chọn)</b>
    <p id="rosterNote"></p>
    ${rosterRoles.map(([key, title, prefix]) => `<details class="picker" id="${key}Picker">
      <summary>${title} <span class="badge blue">Đã chọn 0</span></summary>
      <input type="hidden" name="${key}">
      <div class="picker-body">
        <input type="search" placeholder="Tìm tên hoặc mã ${prefix}" aria-label="Tìm ${title.toLowerCase()} có sẵn">
        <div class="picked" aria-label="${title} đã chọn"></div>
        <div class="candidates" role="group" aria-label="Danh sách ${title.toLowerCase()}"></div>
        <button class="more" type="button" hidden>Xem thêm</button>
      </div>
    </details>`).join("")}
  </div>`;
}
function setupPicker(form, [key, , prefix], update) {
  const box = form.querySelector("#" + key + "Picker");
  const search = box.querySelector('[type="search"]');
  const list = box.querySelector(".candidates");
  const picked = box.querySelector(".picked");
  const more = box.querySelector(".more");
  const selected = new Map();
  let people, loading = false, limit = 80;
  function render() {
    if (!people) return;
    const term = fold(search.value);
    const exact = term.match(/^(?:sv|gv)\s*(\d+)$/);
    const matches = people.filter(person => exact
      ? term.startsWith(prefix.toLowerCase()) && String(person.id) === exact[1]
      : person.term.includes(term));
    list.innerHTML = matches.slice(0, limit).map(({id, name}) =>
      `<label><input type="checkbox" value="${id}" ${selected.has(id) ? "checked" : ""}><span>${esc(name)}</span></label>`
    ).join("") || '<small>Không tìm thấy người phù hợp.</small>';
    more.hidden = matches.length <= limit;
  }
  function sync() {
    form.elements[key].value = [...selected.keys()].join(",");
    box.querySelector(".badge").textContent = "Đã chọn " + fmt(selected.size);
    picked.innerHTML = [...selected].map(([id, name]) =>
      `<button type="button" data-id="${id}" aria-label="Bỏ chọn ${esc(name)}">${esc(name)} ×</button>`
    ).join("");
    update();
  }
  box.ontoggle = async () => {
    if (!box.open || loading) return;
    loading = true;
    if (!people) list.textContent = "Đang tải danh bạ…";
    try {
      const rows = prefix === "GV" ? await allRows("directory/lecturers", 100) : await allRows("users");
      people = rows.map(({id, fullName}) => {
        const name = prefix + " " + id + (fullName ? " · " + fullName : "");
        return {id, name, term: fold(name)};
      });
      render();
    } catch (err) {
      list.textContent = err.message + " Đóng rồi mở lại để thử lại.";
    } finally { loading = false; }
  };
  search.oninput = () => { limit = 80; list.scrollTop = 0; render(); };
  search.onkeydown = e => { if (e.key === "Enter") e.preventDefault(); };
  more.onclick = () => { limit += 80; render(); };
  list.onchange = e => {
    const id = Number(e.target.value);
    if (e.target.checked) selected.set(id, e.target.nextElementSibling.textContent);
    else selected.delete(id);
    sync();
  };
  picked.onclick = e => {
    const id = e.target.dataset.id;
    if (!id) return;
    selected.delete(Number(id));
    sync();
    render();
  };
}
function buildFields() {
  return `<section id="buildFields" class="fields">
    <input type="hidden" name="mode" value="BUILD">
    <div class="wide">
      <div class="row"><b>Loại dữ liệu</b><div class="push"></div>
        <button type="button" id="selectKinds" class="link">Chọn tất cả</button>
      </div>
      <div class="build-kinds" role="group" aria-label="Loại dữ liệu muốn tạo">
        ${buildTypes.map(([key, title]) => `<label><input type="checkbox" data-kind="${key}" ${key === "TaoSinhVien" ? "checked" : ""}>${title}</label>`).join("")}
      </div>
    </div>
    ${buildTypes.map(([key, title, size]) => field("Số " + (title === "Quiz" ? title : title.toLowerCase()), key, "number", size, 'min="1" max="5000"')).join("")}
    <label class="wide" id="buildExisting"><span id="classLabel">Lớp học phần (tùy chọn)</span>
      <select name="targetClass"><option value="">Chưa gắn vào lớp</option></select>
    </label>
    <label class="wide" id="buildTitle" hidden>Tên lớp (tùy chọn)<input name="courseTitle" maxlength="120" placeholder="Tự đặt tên môn và thêm mã lớp duy nhất"></label>
    ${rosterFields()}
    ${field("Số câu mỗi Quiz", "questionCount", "number", 10, 'min="1" max="1000" step="1"')}
    ${field("Hạn nộp bài tập sau khi tạo (ngày)", "deadlineDays", "number", defaults.deadlineDays ?? 7, 'min="1" max="365"')}
    ${field("Hạt giống ngẫu nhiên", "seed", "number", defaults.seed)}
    <div class="wide hint" id="buildSummary" aria-live="polite"></div>
  </section>`;
}
function buildOptions(p) {
  const selected = createKinds.filter(k => k in p);
  if (!selected.length) throw Error("Chọn ít nhất một loại dữ liệu để tạo.");
  const counts = Object.fromEntries(selected.map(k => [k, Number(p[k])]));
  const total = Object.values(counts).reduce((s, n) => s + n, 0);
  if (Object.values(counts).some(n => !Number.isInteger(n) || n < 1) || total > 5000)
    throw Error("Nhập số nguyên từ 1 trở lên cho từng loại. Tổng tối đa 5.000 mục.");
  const courses = !counts.TaoLop && p.targetClass ? [Number(p.targetClass)] : [];
  if ((counts.TaoQuiz || counts.TaoBaiTap) && !counts.TaoLop && !courses.length)
    throw Error("Chọn lớp nhận bài hoặc tích Lớp học phần để tạo lớp mới.");
  const plan = {mode: "BUILD", counts, total, courses, seed: p.seed};
  if (counts.TaoLop) {
    plan.courseTitle = p.courseTitle.trim();
    for (const [key] of rosterRoles) plan[key] = p[key] ? p[key].split(",").map(Number) : [];
    if (total + counts.TaoLop * (plan.existingLecturers.length + plan.existingStudents.length) > 5000)
      throw Error("Tổng số mục mới và lượt thêm thành viên không được vượt 5.000.");
  }
  if (counts.TaoQuiz) {
    plan.questionCount = Number(p.questionCount);
    if (!Number.isInteger(plan.questionCount) || plan.questionCount < 1 || plan.questionCount > 1000)
      throw Error("Nhập số câu mỗi Quiz từ 1 đến 1.000.");
  }
  if (counts.TaoBaiTap) plan.deadlineDays = p.deadlineDays;
  return plan;
}
function fields(v, extra) {
  return `<div class="fields">
 ${
   extra
     ? select(
         "Chế độ",
         "mode",
         opts([
           ["AUTO", "Tự động theo chu kỳ"],
           ["BATCH", "Hàng loạt"],
           ["DEMO", "Trình diễn 4 bước"],
         ]),
       )
     : ""
 }
 ${field("Tổng sự kiện", "total", "number", v.total, 'min="1" max="5000"')}
 ${field("Chu kỳ (giây)", "interval", "number", v.interval)}
 ${field("Giới hạn chạy (giây, 0 = bỏ giới hạn)", "duration", "number", v.duration)}
 ${field("Tối thiểu mỗi chu kỳ", "minimum", "number", v.minimum)}
 ${field("Tối đa mỗi chu kỳ", "maximum", "number", v.maximum)}
 ${field("Mã lớp, cách nhau bằng dấu phẩy", "courses", "text", v.courses.join(","), 'placeholder="Tất cả lớp"')}
 ${field("Mã sinh viên, cách nhau bằng dấu phẩy", "students", "text", v.students.join(","), 'placeholder="Tất cả sinh viên"')}
 <section class="wide fields" id="ratios">
 <div class="wide"><h3>Tỷ lệ sự kiện · <span id="pct" aria-live="polite"></span></h3>
 <small>Ghi danh → Nộp bài → Làm Quiz → Điểm số. Nhập 0 để bỏ qua một bước.</small><br>
 <small id="ratioNote" aria-live="polite"></small></div>
 ${kinds.map((k,i) => field(labels[k]+" (%)", "w"+i, "number", v.weights[i], 'min="0" max="100"')).join("")}
 </section></div>`;
}
function readOptions(form) {
  const p = formData(form);
  if (p.mode === "BUILD") return buildOptions(p);
  p.seed = defaults.seed;
  if (p.mode === "DEMO") return { mode: p.mode, seed: p.seed };
  p.weights = kinds.map((k, i) => Number(p["w" + i]));
  for (const k of ["courses", "students"])
    p[k] = p[k].trim() ? p[k].split(",").map((s) => Number(s.trim())) : [];
  const sum = p.weights.reduce((a, b) => a + b, 0);
  if (!(sum > 0 && sum <= 100)) throw Error("Tổng tỷ lệ phải từ 1% đến 100%.");
  return p;
}
function percent(form) {
  const inputs = kinds.map((_, i) => form.elements["w" + i]);
  function update(changed) {
    const sumExcept = (except) => inputs.reduce((s, el) => s + (el === except ? 0 : Number(el.value)), 0);
    if (changed && changed.value !== "") {
      const limit = 100 - sumExcept(changed);
      changed.value = Math.max(0, Math.min(limit, Math.trunc(Number(changed.value))));
    }
    const sum = sumExcept();
    $("#pct").textContent = sum + "%";
    $("#pct").style.color = sum ? "#15834f" : "#bf3434";
    $("#ratioNote").textContent = sum === 0 ? "Nhập ít nhất một tỷ lệ lớn hơn 0%."
      : sum < 100 ? "Còn " + (100 - sum) + "%. Hệ thống vẫn chia đủ số lượt theo tỷ lệ đã nhập."
      : "Tổng tối đa 100%. Giảm một ô trước khi tăng ô khác.";
    const valid = sum > 0 || form.elements.mode?.value === "DEMO";
    form.dataset.valid = String(valid);
    if ($("#save")) $("#save").disabled = !valid;
    if ($("#start") && !["running", "paused", "stopping"].includes($("#status")?.dataset.state))
      $("#start").disabled = !valid;
  }
  for (const input of inputs) {
    input.oninput = () => update(input);
    input.onblur = () => { if (!input.value) input.value = "0"; };
  }
  form.elements.mode?.addEventListener("change", () => update());
  update();
}
function setupCreation(form) {
  const types = all("#buildFields [data-kind]");
  const fields = form.elements;
  const list = fields.targetClass;
  const selectAll = $("#selectKinds");
  const note = $("#buildSummary");
  function toggle(input, visible) {
    input.disabled = !visible;
    input.closest("label").hidden = !visible;
  }
  function updateBuild() {
    for (const box of types) toggle(fields[box.dataset.kind], box.checked);
    const newClass = !fields.TaoLop.disabled;
    const activity = !fields.TaoQuiz.disabled || !fields.TaoBaiTap.disabled;
    const people = !fields.TaoSinhVien.disabled || !fields.TaoGiangVien.disabled;
    selectAll.textContent = types.every(box => box.checked) ? "Bỏ chọn tất cả" : "Chọn tất cả";
    toggle(fields.courseTitle, newClass);
    $("#roster").hidden = !newClass;
    $("#rosterNote").textContent = Number(fields.TaoLop.value) > 1
      ? "Mỗi lớp mới sẽ nhận toàn bộ người đã chọn. Tài khoản mới được chia đều giữa các lớp."
      : "Chọn người trong danh bạ. Chỉ tích Sinh viên hoặc Giảng viên ở trên nếu cần tạo thêm tài khoản mới.";
    toggle(list, !newClass && (activity || people));
    toggle(fields.deadlineDays, !fields.TaoBaiTap.disabled);
    toggle(fields.questionCount, !fields.TaoQuiz.disabled);
    list.required = !newClass && activity;
    $("#classLabel").textContent = activity ? "Lớp nhận bài (bắt buộc)" : "Lớp học phần (tùy chọn)";
    list.options[0].text = activity ? "Chọn lớp học phần" : "Chưa gắn vào lớp";
    try {
      const plan = buildOptions(formData(form));
      const summary = buildTypes.filter(([k]) => plan.counts[k])
        .map(([k, title]) => fmt(plan.counts[k]) + " " +
          (k === "TaoQuiz" ? "Quiz (" + fmt(plan.questionCount) + " câu/Quiz)" : title.toLowerCase()));
      const target = newClass ? (summary.length > 1 ? "Phân bổ vào lớp mới." : "")
        : list.value ? "Gắn vào lớp " + list.options[list.selectedIndex].text + "."
        : "Chỉ tạo tài khoản, chưa gắn vào lớp.";
      note.textContent = "Sẽ tạo " + summary.join(", ") + ". " + target + rosterSummary(plan);
      form.dataset.valid = "true";
    } catch (err) {
      note.textContent = err.message;
      form.dataset.valid = "false";
    }
    const start = $("#start");
    if (start && !["running", "paused", "stopping"].includes($("#status").dataset.state))
      start.disabled = form.dataset.valid !== "true";
    $("#modeNote").textContent = activity
      ? "Quiz và bài tập cần có lớp và dùng thang điểm 10, ngưỡng đạt 5."
      : newClass ? "Mỗi lớp mới có một mục điểm tổng kết."
      : "Để trống lớp nếu chỉ cần tài khoản. Sinh viên có thể ghi danh sau ở trang Ghi danh.";
  }
  selectAll.onclick = () => {
    defaultStudents = false;
    const checked = !types.every(box => box.checked);
    for (const box of types) box.checked = checked;
    updateBuild();
  };
  for (const role of rosterRoles) setupPicker(form, role, updateBuild);
  let defaultStudents = true;
  form.oninput = e => {
    if (e.target.closest(".picker")) return;
    // The initial student preset should not create 30 extra accounts for a new class.
    if (defaultStudents && e.target.dataset.kind === "TaoLop" && e.target.checked)
      form.querySelector("[data-kind=TaoSinhVien]").checked = false;
    if (e.target.dataset.kind || e.target.name === "TaoSinhVien") defaultStudents = false;
    updateBuild();
  };
  updateBuild();
  allRows("courses").then(classes => {
    if (!form.isConnected) return;
    for (const c of classes) list.add(new Option(c.id + " · " + c.label, c.id));
  }).catch(err => { if (form.isConnected) toast(err.message, "red"); });
}
function setupEvents(form) {
  percent(form);
  const mode = form.elements.mode;
  mode.onchange = () => {
    $("#ratios").hidden = mode.value === "DEMO";
    $("#modeNote").textContent = {
      AUTO: "Mỗi sự kiện được ghi theo giờ Việt Nam (UTC+7). Thời gian tạm dừng không tính vào giới hạn chạy.",
      BATCH: "Tạo tối đa 5.000 sự kiện theo giờ thực. Nhiều sự kiện có thể diễn ra trong cùng một giây.",
      DEMO: "Hệ thống tự chọn một sinh viên và một lớp, sau đó ghi danh, nộp bài, làm Quiz và chấm điểm theo giờ thực.",
    }[mode.value];
    for (const el of form.elements)
      el.readOnly =
        (mode.value === "DEMO" && el.name !== "mode") ||
        (mode.value === "BATCH" && ["interval", "minimum", "maximum"].includes(el.name));
  };
  mode.onchange();
}
async function simulation() {
  const create = page === "create";
  const behavior = create ? "" : panel("Nhóm hành vi giả lập", '<p class="muted">Tích cực, trung bình, ít tham gia, thường nộp trễ, kết quả tốt và có nguy cơ không đạt. Phân nhóm chỉ dùng để sinh dữ liệu, không đánh giá sinh viên thực tế.</p>');
  content.innerHTML = `<div id="status" class="panel status"></div><div class="pair half">
    ${panel(create ? "Chọn dữ liệu cần tạo" : "Kịch bản mô phỏng", `<form id="auto">${create ? buildFields() : fields(defaults, true)}</form>`)}
    <div class="stack" style="align-content:start">
      ${panel("Tiến trình", '<div class="stack" id="progress"></div><div class="hint" id="modeNote" style="margin-top:16px"></div>')}
      ${panel(create ? "Kết quả tạo dữ liệu" : "Thay đổi theo phiên", '<div id="comparison" class="muted">Chưa có kết quả.</div>')}
      ${behavior}
    </div></div>
    ${panel(create ? "Dữ liệu vừa tạo" : "Sự kiện trực tiếp", '<div id="live"></div>')}`;
  const form = $("#auto");
  if (create) setupCreation(form);
  else setupEvents(form);
  const state = await api("simulation/status");
  if (form.isConnected) showEngine(state);
}
async function manual(n) {
  const token = version,
    kind = kinds[n],
    courses = await allRows("courses");
  if (token !== version) return;
  const courseOptions = opts(courses.map((r) => [r.id, r.id + " · " + r.label]));
  const actions = [
    [],
    [
      ["submit", "Nộp bài ngay"],
      ["draft", "Lưu bản nháp"],
      ["ontime", "Nộp đúng hạn"],
      ["late", "Nộp trễ"],
      ["resubmit", "Nộp lại"],
    ],
    [
      ["start", "Bắt đầu làm Quiz"],
      ["finish", "Hoàn thành Quiz"],
      ["retry", "Làm lại Quiz"],
    ],
    [],
  ];
  content.innerHTML = `<div class="pair"><section class="panel stack">${head("Thông tin " + names[n].toLowerCase(), badge("Thủ công", "blue"))}
 <form class="fields" id="manual">
 <label class="wide">Lớp học phần<select name="course">${courseOptions}</select></label>
 ${field("Tìm theo tên hoặc mã sinh viên", "query", "search", "", 'placeholder="Nhập họ tên, 56 hoặc SV 56"')}
 ${select(n ? "Sinh viên đã ghi danh" : "Sinh viên chưa ghi danh", "uid", "")}
 ${n ? select(n === 3 ? "Mục điểm" : "Hoạt động", n === 3 ? "item" : "activity", "") : ""}
 ${actions[n].length ? select("Thao tác", "action", opts(actions[n])) : ""}
 ${n >= 2 ? field(n === 3 ? "Điểm chính thức" : "Điểm thô khi hoàn thành", "score", "number", "", 'step="any" placeholder="Tự sinh nếu bỏ trống"') : ""}
 <div id="info" class="hint wide"></div>
 <div class="actions wide">${button("preview", "Xem trước", "eye")}${button("submit", names[n] === "Điểm số" ? "Cập nhật điểm" : n === 2 ? "Thực hiện Quiz" : names[n], "check", "primary")}</div></form></section>
 <div class="stack" style="align-content:start">${panel(
   "Sinh dữ liệu nhanh",
   `<div class="stack"><p class="muted">Tự chọn sinh viên và lớp phù hợp cho nghiệp vụ này.</p>${field("Số sự kiện", "size", "number", 100, 'min="1" max="5000"')}
 ${button("random", "Sinh 1 sự kiện ngẫu nhiên", "shuffle")}${button("batch", "Sinh hàng loạt", "layers", "primary")}</div>`,
 )}
 ${panel("Kết quả", '<div id="output" class="muted">Chưa có thao tác.</div>')}</div></div>
 ${panel("Lịch sử " + names[n].toLowerCase(), '<div id="recent"></div>')}`;
  const f = $("#manual"),
    els = f.elements,
    activitySelect = els.namedItem(n === 3 ? "item" : "activity");
  let users = [],
    acts = [];
  const fillUsers = () => {
    const q = els.query.value.trim();
    const label = /^sv\s*(\d+)$/i.exec(q);
    const term = fold(q);
    const matches = users.filter((r) =>
      label
        ? String(r.id) === label[1]
        : /^\d*$/.test(q)
          ? String(r.id).includes(q)
          : fold(r.fullName).includes(term),
    );
    els.uid.innerHTML =
      opts(matches.map((r) => [r.id, "SV " + r.id + (r.fullName ? " · " + r.fullName : "")])) ||
      '<option value="">Không có sinh viên phù hợp</option>';
    $("#preview").disabled = $("#submit").disabled = !els.uid.value;
  };
  fillUsers();
  const info = () => {
    const a = acts.find((r) => r.id === +activitySelect?.value);
    $("#info").textContent = !n
      ? "Chỉ hiển thị sinh viên chưa ghi danh lớp này."
      : !a
        ? "Lớp này không có hoạt động phù hợp. Hãy chọn lớp khác."
        : n === 1
          ? "Hạn nộp gốc · " +
            (a.due
              ? new Date(a.due * 1000).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" })
              : "Không đặt hạn")
          : n === 2
            ? fmt(a.questions) + " câu · Chọn hoàn thành cho lượt đang làm. Bắt đầu trước khi nhập điểm."
            : `Hoạt động #${a.activity} · Điểm từ ${a.lo} đến ${a.hi} · Thang 10: ${els.score.value ? fmt(((+els.score.value - a.lo) * 10) / (a.hi - a.lo)) : "—"}`;
  };
  async function reload() {
    const course = els.course.value;
    let [group, list] = await Promise.all([
      allRows("users?course=" + course),
      n
        ? allRows(
            (n === 3 ? "grade-items?" : "activities?type=" + (n === 1 ? "assign" : "quiz") + "&") +
              "course=" +
              course,
          )
        : Promise.resolve([]),
    ]);
    if (!n) {
      const used = new Set(group.map((r) => r.id));
      group = (await allRows("users")).filter((r) => !used.has(r.id));
    }
    if (course !== els.course.value || token !== version) return;
    users = group;
    acts = list;
    fillUsers();
    if (n)
      activitySelect.innerHTML = opts(
        acts.map((r) => [r.id, r.id + " · " + (r.label || "Hoạt động") +
          (n === 2 && r.questions ? " · " + fmt(r.questions) + " câu" + (r.questionSource === "GiaLap" ? " (giả lập)" : "") : "")]),
      );
    info();
  }
  els.course.onchange = () => {
    users = [];
    fillUsers();
    if (n) activitySelect.innerHTML = "";
    attempt(reload);
  };
  els.query.oninput = fillUsers;
  f.oninput = info;
  f.onsubmit = (e) => e.preventDefault();
  const recent = async () => {
    const r = await api("logs?kind=" + kind + "&limit=10");
    if (token === version) $("#recent").innerHTML = eventsTable(r.rows);
  };
  function go(preview, random = false) {
    if (!random && !els.uid.value) return toast("Hãy chọn sinh viên phù hợp.", true);
    const p = random ? { random: true, seed: Math.floor(Math.random() * 1e8) } : formData(f);
    delete p.query;
    const url = n === 2 ? "quiz/" + (p.action === "finish" || random ? "finish" : "start") : page;
    if (n === 3 && !random) p.activity = acts.find((r) => r.id == p.item)?.activity;
    const render = async (r) => {
      if (token !== version) return;
      $("#output").innerHTML =
        badge(r.dry ? "Xem trước · chưa ghi" : "Đã lưu", "green") +
        "<p>" +
        esc(r.event.message) +
        (r.fullName ? " · " + esc(r.fullName) + " (SV " + esc(r.event.uid) + ")" : "") +
        "</p>" +
        pretty(r.row);
      if (!r.dry) {
        await recent();
        await reload();
      }
    };
    if (preview || dry.checked) {
      if (busy) return;
      busy = true;
      $("#output").textContent = "Đang kiểm tra dữ liệu…";
      api(url, { ...p, dry: true })
        .then(render)
        .catch((e) => {
          $("#output").textContent = e.message;
          toast(e.message, true);
        })
        .finally(() => (busy = false));
    } else
      confirmAction(
        "Ghi " + names[n].toLowerCase(),
        random
          ? "Tạo một sự kiện hợp lệ trên bản mô phỏng."
          : `${esc(els.uid.selectedOptions[0].text)} · Lớp ${esc(p.course)} · Ghi theo giờ Việt Nam khi xác nhận`,
        () => mutate(url, p, render),
      );
  }
  $("#preview").onclick = () => go(true);
  $("#submit").onclick = () => go(false);
  $("#random").onclick = () => go(false, true);
  $("#batch").onclick = () => {
    const p = {
      ...defaults,
      mode: "BATCH",
      weights: kinds.map((k, j) => (j === n ? 100 : 0)),
      total: $("[name=size]").value,
    };
    const run = () => mutate("simulation/start", p, () => (location.hash = "simulation"));
    if (dry.checked) run();
    else
      confirmAction(
        "Sinh hàng loạt",
        esc(p.total) + " sự kiện " + names[n].toLowerCase() + " trên bản mô phỏng.",
        run,
      );
  };
  icons();
  await Promise.all([reload(), recent()]);
}
function qualityTable(data) {
  const sources = data.gradeSources || {};
  const problems = { ...data.errors, ...data.invalid };
  const errors = Object.values(problems).reduce((s, n) => s + n, 0),
    dup = Object.values(data.duplicates).reduce((s, n) => s + n, 0);
  return `<div class="stack">${metrics([
    ["Ô thiếu dữ liệu", fmt(data.tables.reduce((s, r) => s + r.total, 0)), "database", "#1679c4"],
    ["Nhóm trùng lặp", fmt(dup), "copy", "#d38b16"],
    ["Lỗi dữ liệu", fmt(errors), "unlink", "#d34949"],
    ["Ngày bị thiếu", fmt(data.gaps), "calendar-days", "#109369"],
  ])}
 ${panel(
   "Kết quả quét",
   table(
     ["Bảng", "Bản ghi", "Ô NULL", "Tỷ lệ ô thiếu", "Trường có dữ liệu thiếu"],
     data.tables.map((r) => [
       r.table,
       fmt(r.n),
       fmt(r.total),
       fmt(r.rate) + "%",
       Object.entries(r.missing)
         .map(([k, v]) => k + " · " + fmt(v))
         .join(", ") || "—",
     ]),
   ) + (dup || errors ? pretty({ ...problems, ...data.duplicates }) : ""),
 )}
 ${Object.keys(sources).length ? panel("Nguồn điểm", table(
   ["Phân loại", "Số bản ghi", "Ý nghĩa"],
   [
     ["Điểm LMS", fmt(sources.LMS || 0), "Đã có điểm trong dữ liệu ban đầu"],
     ["Điểm giả lập", fmt(sources.GiaLap || 0), "Bổ sung khi chuẩn bị dữ liệu cho dashboard"],
     ["Điểm mô phỏng", fmt(sources.MoPhong || 0), "Được chấm qua các phiên trên web"],
     ["Chưa chấm", fmt(sources.ChuaCham || 0), "Loại khỏi điểm trung bình, có thể chấm khi đủ điều kiện"],
   ],
 )) : ""}</div>`;
}
async function quality() {
  tools.innerHTML =
    button("scan", "Quét lại", "scan-search") + button("plan", "Xem trước", "eye", "primary");
  content.innerHTML = `<div class="panel row">${field("Hạt giống ngẫu nhiên", "seed", "number", 42)}</div>
 <div class="hint">Dữ liệu phục vụ mô phỏng. Điểm chưa chấm được loại khỏi trung bình. Mã nhóm 0 là bài cá nhân, hạn 0 là không đặt hạn. Chỉ tính điểm Quiz đã hoàn thành.</div><div id="report" class="empty">Đang quét…</div><div id="scanResult"></div>`;
  const render = (r) => {
    if (page !== "quality") return;
    const missing = (data) => data.tables.reduce((s, t) => s + t.total, 0);
    const after = r.after || r.before;
    $("#scanResult").innerHTML = qualityTable(after);
    $("#report").className = "panel";
    $("#report").innerHTML =
      head("Phương án bổ sung", button("apply", "Bổ sung dữ liệu", "wand-sparkles", "primary")) +
      `<p>Đề xuất ${fmt(r.count)} bản ghi · Đã xử lý ${fmt(r.processed)} · Số ô NULL trước / sau: ${fmt(missing(r.before))} / ${fmt(missing(after))}</p>` +
      table(
        ["Giữ nguyên theo nghiệp vụ", "Số bản ghi"],
        Object.entries(r.held).map(([k, v]) => [esc(k), fmt(v)]),
      ) +
      table(
        ["Bảng", "Mã", "Giá trị đề xuất", "Phương pháp"],
        r.proposals.map(([t, id, v, m]) => [t, esc(id), esc(JSON.stringify(v)), esc(m)]),
        "Không phát hiện giá trị có thể bổ sung an toàn.",
      );
    $("#apply").disabled = !r.count || !!r.processed;
    $("#apply").onclick = () =>
      dry.checked
        ? toast("Tắt chạy thử trước khi áp dụng.", true)
        : confirmAction("Áp dụng phương án", "Chỉ bổ sung trên bản mô phỏng và lưu lại lịch sử.", () =>
            mutate("data-quality/impute", { seed: r.seed }, render),
          );
    icons();
  };
  $("#scan").onclick = () => navigate();
  $("#plan").onclick = () => mutate("data-quality/preview", { seed: $("[name=seed]").value }, render);
  icons();
  const r = await api("data-quality");
  if (page === "quality") {
    $("#report").innerHTML = "";
    $("#report").className = "";
    $("#scanResult").innerHTML = qualityTable(r);
    icons();
  }
}
function pager(d, load) {
  $("#pager").innerHTML =
    button("prev", "Trước", "chevron-left") +
    " Trang " +
    d.page +
    " " +
    button("next", "Sau", "chevron-right");
  $("#prev").disabled = d.page === 1;
  $("#next").disabled = !d.more;
  $("#prev").onclick = () => attempt(() => load(d.page - 1));
  $("#next").onclick = () => attempt(() => load(d.page + 1));
  icons();
}
async function settings() {
  tools.innerHTML =
    button("check", "Kiểm tra kết nối", "plug") + button("inspect", "Kiểm tra cấu trúc", "database");
  $("#check").onclick = () =>
    attempt(async () => {
      await check();
      toast("Đã kết nối " + health.database);
    });
  $("#inspect").onclick = () =>
    attempt(async () => {
      const r = await api("settings?inspect=1");
      dialog(
        "Cấu trúc 10 bảng",
        Object.entries(r.schema)
          .map(
            ([name, rows]) =>
              `<details><summary>${name} · ${rows.length} cột</summary>${pretty(rows)}</details>`,
          )
          .join(""),
      );
    });
  const r = await api("settings");
  defaults = r.defaults;
  if (page !== "settings") return;
  content.innerHTML = `<div class="pair half"><div class="stack" style="align-content:start">
 ${panel(
   "Hệ thống",
   table(
     ["Thuộc tính", "Giá trị"],
     [
       ["Kết nối", esc(health.database)],
       ["Cổng", esc(health.port)],
       ["Phiên bản", health.version],
       ["Múi giờ", health.zone],
       ["Khoảng dữ liệu", r.first + " – " + r.last],
     ],
   ),
 )}
 ${panel(
   "Số bản ghi",
   table(
     ["Bảng", "Bản ghi"],
     Object.entries(r.counts).map(([k, v]) => [k, fmt(v)]),
   ),
 )}</div>
 ${panel("Mặc định mô phỏng", `<form id="config" class="stack">${fields(defaults, false)}<div class="actions">${button("save", "Lưu cấu hình", "save", "primary")}${button("reset", "Khôi phục mặc định", "rotate-ccw")}</div></form>`)}</div>`;
  percent($("#config"));
  for (const id of ["save", "reset"])
    $("#" + id).onclick = () =>
      confirmAction(
        "Lưu cấu hình mô phỏng",
        id === "save"
          ? "Áp dụng thông số này cho các lần chạy tiếp theo."
          : "Khôi phục thông số ban đầu.",
        () =>
          mutate("settings", id === "reset" ? { reset: true } : readOptions($("#config")), (v) => {
            defaults = v;
            return settings().then(icons);
          }),
      );
}
async function check() {
  try {
    health = await api("health");
    $("#connection").textContent = health.maria ? "MariaDB đã kết nối" : "DEMO · SQLite";
    $("#connection").className = "badge " + (health.maria ? "green" : "amber");
    $("#notice").hidden = true;
  } catch (e) {
    $("#connection").textContent = "Mất kết nối";
    $("#connection").className = "badge red";
    $("#notice").hidden = false;
    $("#notice").textContent = "Không thể kết nối dữ liệu. Đã ngừng ghi. Hệ thống sẽ kiểm tra lại.";
    throw e;
  }
}
async function navigate() {
  const token = ++version;
  destroyCharts();
  if (innerWidth <= 1080) document.body.classList.remove("fold");
  const [route, detailId] = location.hash.slice(1).split("?")[0].split("/");
  let i = pages.findIndex((p) => p[0] === route);
  if (i < 0) {
    i = 0;
    if (route) history.replaceState(null, "", "#dashboard");
  }
  const [key, title, ic, sub] = pages[i];
  page = key;
  dry.disabled = false;
  $("#title").textContent = title;
  $("#where").textContent = title;
  $("#subtitle").textContent = sub;
  document.title = title + " · Web LMS Simulator";
  all("nav a").forEach((a, j) => {
    a.classList.toggle("active", i === j);
    if (i === j) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  tools.innerHTML = "";
  content.innerHTML = '<div class="empty">Đang tải dữ liệu…</div>';
  window.scrollTo(0, 0);
  icons();
  try {
    if (!health.online || !defaults.weights) {
      await check();
      defaults = (await api("settings")).defaults;
    }
    if (token !== version) return;
    if (directoryNames[page]) await directory(page, /^\d+$/.test(detailId) ? detailId : null, token);
    else if (i > 0 && i < 5) await manual(i - 1);
    else if (key === "erd") await erd(token);
    else await { dashboard, simulation, create: simulation, quality, settings }[page]();
    icons();
  } catch (e) {
    if (token === version) {
      content.innerHTML =
        '<div class="panel empty">' +
        esc(e.message) +
        " " +
        button("retry", "Thử lại", "refresh-cw") +
        "</div>";
      $("#retry").onclick = navigate;
      icons();
    }
  }
}
let polling = false,
  prev = "";
async function refreshStatus() {
  if (polling || document.hidden || modal.open || busy) return;
  polling = true;
  try {
    if (["dashboard", "simulation", "create"].includes(page)) {
      const e = await api("simulation/status");
      const signature = [e.sid, e.state, e.ok, e.fail, e.skip].join("/");
      if (page === "dashboard" && signature !== prev && $("#metrics")) await dashboard();
      else showEngine(e);
      prev = signature;
    }
  } catch (e) {
    $("#notice").hidden = false;
    $("#notice").textContent = e.message;
  } finally {
    polling = false;
  }
}
window.addEventListener("hashchange", navigate);
setInterval(refreshStatus, 1800);
setInterval(async () => {
  if (!document.hidden) {
    try {
      await check();
      if ($("#retry")) navigate();
      else if (page === "dashboard" && !busy && !modal.open) await dashboard();
    } catch {}
  }
}, 15000);
navigate();
