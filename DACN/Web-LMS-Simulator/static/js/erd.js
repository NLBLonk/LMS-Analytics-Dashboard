"use strict";

async function erd(token) {
  const { schema, counts, relations } = await api("settings?inspect=1");
  if (token !== version) return;

  // Cố định vị trí 10 bảng để các đường không cắt qua thẻ. Khóa và cột lấy từ CSDL.
  const layout = {
    NguoiDung: [304, 14, "#176db5", "HoTen"],
    Ngay: [896, 14, "#087e76", "NamThang"],
    GhiDanh: [156, 206, "#204b76"],
    NopBai: [452, 206, "#204b76"],
    LanLamQuiz: [748, 206, "#204b76"],
    Diem: [1044, 206, "#204b76"],
    LopHocPhan: [156, 422, "#6950b1", "TenLopHocPhan"],
    HoatDong: [452, 422, "#6950b1", "TenHoatDong"],
    MucDiem: [748, 422, "#6950b1"],
    ThongTinDuLieu: [1044, 422, "#526a82", "ChuDe"],
  };
  const tables = Object.keys(layout);
  const fields = {};
  for (const name of tables) {
    fields[name] = schema[name].map((r) => {
      const field = r.Field ?? r.name;
      const ref = relations.find((e) => e.child === name && e.field === field);
      const key = r.Key === "PRI" || r.pk ? "PK" : ref ? "FK" : "";
      return { field, key, ref, type: r.Type ?? r.type };
    });
  }
  const textAt = (x, y, value, attrs = "") =>
    `<text x="${x}" y="${y}" ${attrs}>${esc(value)}</text>`;
  function node(name) {
    const [x, y, color, example] = layout[name];
    const columns = fields[name].filter((r) => r.key);
    if (example) columns.push(fields[name].find((r) => r.field === example) || fields[name][1]);
    const height = 52 + 26 * columns.length;
    const body = columns.map(({ field, key }, i) => {
      const top = 46 + 26 * i;
      const tag = key === "PK" ? ["#fff0ce", "#945300"] : ["#dff2ff", "#1267a3"];
      return `<rect x="14" y="${top}" width="31" height="19" rx="5" fill="${key ? tag[0] : "#eef3f8"}"/>
        ${textAt(29.5, top + 14, key || "···", `font-size="12" font-weight="700" text-anchor="middle" fill="${key ? tag[1] : "#60768f"}"`)}
        ${textAt(55, top + 15, field)}`;
    }).join("");
    return `<g class="erd-node" data-name="${name}" transform="translate(${x - 122} ${y})"
        tabindex="0" role="button" aria-label="Xem bảng ${name}, ${fields[name].length} cột">
      <rect y="4" width="244" height="${height}" rx="12" fill="#164d7a" opacity=".06"/>
      <rect class="erd-card" width="244" height="${height}" rx="11" fill="white" stroke="#c7d9e9"/>
      <path fill="${color}" d="M0 39 V11 Q0 0 11 0 H233 Q244 0 244 11 V39 Z"/>
      ${textAt(14, 26, name, 'font-weight="700" font-size="17" fill="white"')}
      ${textAt(230, 25, fmt(counts[name]), 'text-anchor="end" font-size="14" fill="white"')}
      ${body}
    </g>`;
  }

  function edge({ parent, child, field, key }) {
    const [x, y, color] = layout[parent];
    const [to, top] = layout[child];
    let path, start, end;
    if (parent === "NguoiDung" || parent === "Ngay") {
      const lane = parent === "NguoiDung" ? 147 : 178;
      const dest = to + (parent === "NguoiDung" ? -54 : 54);
      path = `M${x} 118 V${lane} H${dest} V${top}`;
      start = [x - 12, 137];
      end = [dest - 13, top - 9];
    } else if (top === 206) {
      const from = x + (parent === "HoatDong" ? Math.sign(to - x) * 52 - 26 : 0);
      const dest = to + (parent === "HoatDong" ? -26 : 0);
      path = `M${from} ${y} V392 H${dest} V362`;
      start = [from - 12, y - 9];
      end = [dest - 13, 381];
    } else if (parent === "LopHocPhan" && child === "MucDiem") {
      path = `M${x} 526 V582 H${to} V552`;
      start = [x - 12, 545];
      end = [to - 13, 571];
    } else {
      path = `M${x + 122} 482 H${to - 122}`;
      start = [x + 134, 475];
      end = [to - 134, 475];
    }
    return `<g class="erd-edge" data-from="${parent}" data-to="${child}" fill="${color}" text-anchor="middle" font-weight="700">
      <title>${parent}.${esc(key)} (1) → ${child}.${esc(field)} (N)</title>
      <path d="${path}" fill="none" stroke="${color}" stroke-width="2.3"/>
      ${textAt(...start, "1")}${textAt(...end, "N")}
    </g>`;
  }

  const links = relations.filter((e) => e.parent !== "Ngay").map(edge);
  const dates = relations.filter((e) => e.parent === "Ngay");
  // Ngắt nét tại chỗ giao nhau để phân biệt hai nhánh người dùng và ngày.
  const bridges = dates.map(({child}) => `M896 118 V178 H${layout[child][0] + 54}`).join(" ");
  const graphic = `<svg id="erd-map" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 600"
      font-family="Segoe UI, Arial, sans-serif" font-size="15" fill="#243f5b" aria-label="Sơ đồ quan hệ dữ liệu LMS">
    <defs><pattern id="erd-grid" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="#dce8f3"/></pattern></defs>
    <rect width="1200" height="600" fill="#f8fbff"/><rect width="1200" height="600" fill="url(#erd-grid)"/>
    ${links.join("")}
    <path d="${bridges}" stroke="#f8fbff" stroke-width="9" fill="none"/>
    ${dates.map(edge).join("")}
    ${tables.map(node).join("")}
    </svg>`;
  tools.innerHTML = `<select id="erd-select" aria-label="Xem chi tiết bảng">${opts([["", "Chọn bảng…"], ...tables.map((t) => [t,t])])}</select>` +
    button("erd-save", "Tải SVG", "download", "primary");
  content.innerHTML = `<section class="panel erd">
    <div class="erd-bar">
      <strong>${tables.length} bảng <span>·</span> ${relations.length} quan hệ</strong>
      <div class="erd-legend"><b>PK</b> Khóa chính <b>FK</b> Khóa ngoại <b>1 – N</b> Một – nhiều</div>
      <div class="erd-zoom">
        <button id="erd-minus" aria-label="Thu nhỏ">${icon("minus")}</button>
        <output id="erd-scale"></output>
        <button id="erd-plus" aria-label="Phóng to">${icon("plus")}</button>
        <button id="erd-fit" aria-label="Vừa khung" title="Vừa khung">${icon("scan")}</button>
      </div>
    </div>
    <div class="erd-view" tabindex="0" aria-label="Vùng sơ đồ có thể cuộn">${graphic}</div>
    <div class="erd-note">Số cạnh tên bảng là số bản ghi. ThongTinDuLieu lưu mô tả dữ liệu và không có khóa ngoại.</div>
    </section>`;

  const svg = $("#erd-map"), view = $(".erd-view");
  function inspect(name) {
    const links = relations.filter((e) => e.parent === name || e.child === name);
    const rows = fields[name].map(({ field, type, key, ref }) => [
      esc(field), esc(type), key || "—", ref ? esc(ref.parent + "." + ref.key) : "—",
    ]);
    dialog(name + " · " + fields[name].length + " cột", `
      <p class="muted">${fmt(counts[name])} bản ghi · ${links.length} quan hệ</p>
      <div class="erd-fields">${table(["Tên cột", "Kiểu dữ liệu", "Khóa", "Tham chiếu"], rows)}</div>
      <h3>Quan hệ một – nhiều</h3>
      <div class="erd-relations">${links.map(({ parent, key, child, field }) =>
        `<button data-table="${parent === name ? child : parent}">${esc(parent + "." + key)} (1) → ${esc(child + "." + field)} (N)</button>`
      ).join("") || "Bảng này độc lập."}</div>`);
    modal.scrollTop = 0;
    for (const link of all(".erd-relations button")) {
      link.onclick = () => inspect(link.dataset.table);
    }
    $("#close").focus({preventScroll:true});
  }
  $("#erd-select").onchange = (e) => {
    if (e.target.value) inspect(e.target.value);
    e.target.value = "";
  };
  function highlight(name) {
    const near = new Set([name]);
    for (const edge of svg.querySelectorAll(".erd-edge")) {
      const { from, to } = edge.dataset;
      const match = from === name || to === name;
      if (match) near.add(from).add(to);
      edge.classList.toggle("erd-dim", !!name && !match);
    }
    for (const card of svg.querySelectorAll(".erd-node")) {
      card.classList.toggle("erd-dim", !!name && !near.has(card.dataset.name));
    }
  }
  for (const card of svg.querySelectorAll(".erd-node")) {
    card.onmouseenter = card.onfocus = () => highlight(card.dataset.name);
    card.onmouseleave = card.onblur = () => highlight();
    card.onclick = () => inspect(card.dataset.name);
    card.onkeydown = (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        inspect(card.dataset.name);
      }
    };
  }
  function zoom(pct) {
    const old = view.scrollLeft + view.clientWidth / 2;
    const ratio = old / view.scrollWidth;
    svg.style.width = pct + "%";
    view.classList.toggle("erd-enlarged", pct > 100);
    if (pct <= 100) view.scrollTop = 0;
    $("#erd-scale").value = pct + "%";
    $("#erd-minus").disabled = pct <= 75;
    $("#erd-plus").disabled = pct >= 400;
    view.scrollLeft = view.scrollWidth * ratio - view.clientWidth / 2;
  }
  $("#erd-plus").onclick = () => zoom(Math.min(400, parseInt(svg.style.width) + 25));
  $("#erd-minus").onclick = () => zoom(Math.max(75, parseInt(svg.style.width) - 25));
  $("#erd-fit").onclick = () => zoom(100);
  zoom(view.clientWidth < 700 ? 200 : 100);
  view.scrollLeft = 0;
  $("#erd-save").onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([graphic], { type:"image/svg+xml;charset=utf-8" }));
    link.download = "LMS-ERD.svg";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  };
}
