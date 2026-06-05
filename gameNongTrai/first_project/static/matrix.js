window.updateMatrixLanguage = window.updateMatrixLanguage || function (lang) {
  window.__pendingMatrixLanguage = lang || null;
};

window.onload = function () {
  const canvas = document.getElementById("gameCanvas");
  if (!canvas) return;

  function normalizeLanguage(value) {
    const lang = String(value || "").toLowerCase();

    if (lang === "en" || lang === "english") {
      return "en";
    }

    return "vi";
  }

  function getMatrixLanguage() {
    if (window.getAppLanguage) {
      return normalizeLanguage(window.getAppLanguage());
    }

    const savedLang =
      localStorage.getItem("appLanguage") ||
      localStorage.getItem("language") ||
      localStorage.getItem("lang") ||
      localStorage.getItem("selectedLanguage");

    return normalizeLanguage(savedLang);
  }

  let currentLanguage = getMatrixLanguage();

  const MATRIX_TEXT = {
    vi: {
      collected_trash: "Rác đã thu thập",
      truck_coming_after: "Xe thu gom rác xuất hiện sau:",
      choose_day_title: "Chọn thứ và xe rác đến thu gom",
      confirm: "Xác nhận",

      sunday: "Chủ nhật",
      monday: "Thứ 2",
      tuesday: "Thứ 3",
      wednesday: "Thứ 4",
      thursday: "Thứ 5",
      friday: "Thứ 6",
      saturday: "Thứ 7",

      garbage_truck_prefix: "Xe rác",
      no_day_selected: "chưa chọn thứ",
      no_trash_for_type: "Không có rác loại này để thu gom",
      no_truck_enabled: "Không có xe rác nào được bật",
      load_error: "Lỗi tải dữ liệu rác",
      server_error: "Lỗi server!"
    },
    en: {
      collected_trash: "Collected trash",
      truck_coming_after: "Garbage truck arrives in:",
      choose_day_title: "Choose a day for garbage collection",
      confirm: "Confirm",

      sunday: "Sunday",
      monday: "Monday",
      tuesday: "Tuesday",
      wednesday: "Wednesday",
      thursday: "Thursday",
      friday: "Friday",
      saturday: "Saturday",

      garbage_truck_prefix: "Garbage truck",
      no_day_selected: "no day selected",
      no_trash_for_type: "There is no trash of this type to collect",
      no_truck_enabled: "No garbage truck is enabled",
      load_error: "Failed to load trash data",
      server_error: "Server error!"
    }
  };

  function matrixText(key) {
    const lang = getMatrixLanguage();
    return MATRIX_TEXT[lang]?.[key] || MATRIX_TEXT.vi[key] || key;
  }

  const DEFAULT_TYPES = [
    {
      key: "organic",
      label_vi: "RÁC HỮU CƠ",
      label_en: "ORGANIC WASTE",
      short_label_vi: "Hữu cơ",
      short_label_en: "Organic waste",
      color: "#4caf50",
      truck_id: "truck_huuco",
      truck_img: "/static/img/xe_huuco.png",
      collection_days: ["2", "5"]
    },
    {
      key: "recycle",
      label_vi: "RÁC TÁI CHẾ",
      label_en: "RECYCLABLE WASTE",
      short_label_vi: "Tái chế",
      short_label_en: "Recyclable waste",
      color: "#2196f3",
      truck_id: "truck_taiche",
      truck_img: "/static/img/xe_taiche.png",
      collection_days: ["7"]
    },
    {
      key: "hazard",
      label_vi: "RÁC NGUY HẠI",
      label_en: "HAZARDOUS WASTE",
      short_label_vi: "Nguy hại",
      short_label_en: "Hazardous waste",
      color: "#b71c1c",
      truck_id: "truck_nguyhai",
      truck_img: "/static/img/xe_nguyhai.png",
      collection_days: ["3", "6"]
    },
    {
      key: "other",
      label_vi: "RÁC KHÁC",
      label_en: "OTHER WASTE",
      short_label_vi: "Khác",
      short_label_en: "Other waste",
      color: "#ff9800",
      truck_id: "truck_khac",
      truck_img: "/static/img/xe_khac.png",
      collection_days: ["1", "4"]
    }
  ];

  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  const trashLayer = document.getElementById("trashLayer");

function getCanvasScale() {
  const rect = canvas.getBoundingClientRect();
  return rect.width > 0 ? rect.width / W : 1;
}

function syncTrashLayerScale() {
  if (!trashLayer) return;

  const scale = getCanvasScale();
  trashLayer.style.width = W + "px";
  trashLayer.style.height = H + "px";
  trashLayer.style.transform = "scale(" + scale + ")";
}

function canvasPointToPage(x, y) {
  const rect = canvas.getBoundingClientRect();
  const scale = getCanvasScale();

  return {
    x: rect.left + window.scrollX + x * scale,
    y: rect.top + window.scrollY + y * scale
  };
}

  const padding = 28;
  const topArea = 180;
  const rows = 4;

  const frameSize = Math.min(W - padding * 2, H - padding - topArea - 20);
  const frameX = (W - frameSize) / 2;
  const frameY = topArea + 20;

  const coinCounter = document.getElementById("coinCounter");
  const daySelect = document.getElementById("daySelect");
  const truckLayer = document.getElementById("truckLayer") || document.body;

  let currentMatrix = [];
  let coins = 0;
  let lastAddedCoin = 0;
  let activeTypes = readConfigTypes();

  const DAY_KEY_BY_VALUE = {
    "1": "sunday",
    "2": "monday",
    "3": "tuesday",
    "4": "wednesday",
    "5": "thursday",
    "6": "friday",
    "7": "saturday"
  };

  function removeTrashPrefix(label) {
    return String(label || "")
      .replace(/^RÁC\s+/i, "")
      .replace(/^Rác\s+/i, "")
      .trim();
  }

  function normalizeType(rawType) {
    const rawKey = rawType.key || rawType.trash_type || "";
    const defaultType = DEFAULT_TYPES.find(d => d.key === rawKey) || {};

    const key = rawKey || defaultType.key || "";

    const labelVi =
      rawType.label_vi ||
      rawType.label ||
      rawType.name_vi ||
      defaultType.label_vi ||
      key;

    const labelEn =
      rawType.label_en ||
      rawType.labelEn ||
      rawType.name_en ||
      defaultType.label_en ||
      "";

    const shortLabelVi =
      rawType.short_label_vi ||
      rawType.short_label ||
      rawType.shortLabelVi ||
      defaultType.short_label_vi ||
      removeTrashPrefix(labelVi) ||
      key;

    const shortLabelEn =
      rawType.short_label_en ||
      rawType.shortLabelEn ||
      defaultType.short_label_en ||
      labelEn ||
      shortLabelVi ||
      key;

    return {
      ...defaultType,
      ...rawType,
      key: key,
      label_vi: labelVi,
      label_en: labelEn,
      short_label_vi: shortLabelVi,
      short_label_en: shortLabelEn
    };
  }

  function getBinDisplayLabel(type) {
    const lang = getMatrixLanguage();

    if (lang === "en") {
      return (
        type.label_en ||
        type.short_label_en ||
        type.label_vi ||
        type.short_label_vi ||
        type.key ||
        ""
      ).toUpperCase();
    }

    const viLabel =
      type.label_vi ||
      type.label ||
      type.short_label_vi ||
      type.short_label ||
      type.key ||
      "";

    return viLabel.toUpperCase().startsWith("RÁC")
      ? viLabel.toUpperCase()
      : "RÁC " + viLabel.toUpperCase();
  }

  function getTruckLabel(type) {
    const lang = getMatrixLanguage();

    if (lang === "en") {
      return (
        type.short_label_en ||
        type.label_en ||
        type.short_label_vi ||
        removeTrashPrefix(type.label_vi) ||
        type.key ||
        ""
      );
    }

    return (
      type.short_label_vi ||
      type.short_label ||
      removeTrashPrefix(type.label_vi || type.label) ||
      type.key ||
      ""
    );
  }

  function normalizeDays(value) {
    if (!value) return [];

    const rawItems = Array.isArray(value)
      ? value
      : String(value).replace(/;/g, ",").replace(/\s+/g, ",").split(",");

    const days = [];

    rawItems.forEach(raw => {
      const day = String(raw).trim();

      if (DAY_KEY_BY_VALUE[day] && !days.includes(day)) {
        days.push(day);
      }
    });

    return days;
  }

  function getDayLabel(day) {
    const key = DAY_KEY_BY_VALUE[String(day)];
    return key ? matrixText(key) : "";
  }

  function readConfigTypes() {
    const tag = document.getElementById("trash-type-config");
    if (!tag) return DEFAULT_TYPES.map(normalizeType);

    try {
      const parsed = JSON.parse(tag.textContent || "{}");
      const types = Array.isArray(parsed) ? parsed : parsed.types;

      if (!Array.isArray(types) || types.length === 0) {
        return DEFAULT_TYPES.map(normalizeType);
      }

      return types.map(normalizeType).filter(t => t.key);
    } catch (e) {
      return DEFAULT_TYPES.map(normalizeType);
    }
  }

  function syncTypesFromServer(payload) {
    if (!payload || !Array.isArray(payload.types) || payload.types.length === 0) return;

    activeTypes = payload.types.map(normalizeType).filter(t => t.key);

    renderTrucks();
    renderTruckOptions();
    redraw();
  }

  function cols() {
    return Math.max(1, activeTypes.length);
  }

  function cellSize() {
    return frameSize / Math.max(rows, cols());
  }

  function gridWidth() {
    return cellSize() * cols();
  }

  function gridX() {
    return frameX + (frameSize - gridWidth()) / 2;
  }

  function randomColor() {
    const colors = ["#ff5252", "#ffd740", "#69f0ae", "#40c4ff", "#b388ff"];
    return colors[Math.floor(Math.random() * colors.length)];
  }

  function showWinEffect() {
    const bgMusic = document.getElementById("bgMusic");
    if (bgMusic) bgMusic.volume = 0.2;

    const winMusic = new Audio("/static/audio/win.mp3");
    winMusic.volume = 0.6;
    winMusic.play().catch(() => {});

    for (let i = 0; i < 50; i++) {
      const c = document.createElement("div");
      c.className = "confetti";
      c.style.left = Math.random() * 100 + "vw";
      c.style.backgroundColor = randomColor();
      c.style.animationDelay = Math.random() * 0.5 + "s";
      document.body.appendChild(c);
      setTimeout(() => c.remove(), 2500);
    }

    for (let i = 0; i < 12; i++) {
      setTimeout(() => {
        const h = document.createElement("div");
        h.className = "heart";
        h.innerHTML = "❤️";
        h.style.left = 45 + Math.random() * 10 + "vw";
        h.style.bottom = "120px";
        document.body.appendChild(h);
        setTimeout(() => h.remove(), 1200);
      }, i * 150);
    }
  }

  const bgMusic = document.getElementById("bgMusic");
  if (bgMusic) bgMusic.volume = 0.4;

  function startMusicOnce() {
    if (bgMusic) bgMusic.play().catch(() => {});
    document.removeEventListener("click", startMusicOnce);
  }

  document.addEventListener("click", startMusicOnce);

  let musicOn = true;
  const musicBtn = document.getElementById("musicBtn");

  if (musicBtn) {
    musicBtn.onclick = () => {
      if (musicOn) {
        if (bgMusic) bgMusic.pause();
        musicBtn.innerHTML = "🔇";
      } else {
        if (bgMusic) bgMusic.play();
        musicBtn.innerHTML = "🔊";
      }

      musicOn = !musicOn;
    };
  }

  function shadeColor(col, percent) {
    const num = parseInt(col.slice(1), 16);
    const amt = Math.round(2.55 * percent);

    const R = (num >> 16) + amt;
    const G = ((num >> 8) & 0x00ff) + amt;
    const B = (num & 0x0000ff) + amt;

    return "#" + (
      0x1000000 +
      (Math.max(0, Math.min(255, R)) << 16) +
      (Math.max(0, Math.min(255, G)) << 8) +
      Math.max(0, Math.min(255, B))
    ).toString(16).slice(1);
  }

  function roundRect(ctx, x, y, w, h, r, fill, stroke) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();

    if (fill) ctx.fill();
    if (stroke) ctx.stroke();
  }

  function drawGrid() {
    ctx.clearRect(0, 0, W, H);

    const cSize = cellSize();
    const gX = gridX();
    const gW = gridWidth();
    const gH = cSize * rows;

    ctx.fillStyle = "rgba(255,255,255,0.85)";
    ctx.strokeStyle = "#2f2f2f";
    ctx.lineWidth = 3;

    ctx.fillRect(gX, frameY, gW, gH);
    ctx.strokeRect(gX, frameY, gW, gH);

    ctx.lineWidth = 1.5;
    ctx.strokeStyle = "#bdbdbd";

    for (let i = 1; i < cols(); i++) {
      const x = gX + i * cSize;

      ctx.beginPath();
      ctx.moveTo(x, frameY);
      ctx.lineTo(x, frameY + gH);
      ctx.stroke();
    }

    for (let i = 1; i < rows; i++) {
      const y = frameY + i * cSize;

      ctx.beginPath();
      ctx.moveTo(gX, y);
      ctx.lineTo(gX + gW, y);
      ctx.stroke();
    }
  }

  function drawBins() {
    if (activeTypes.length === 0) return;

    const totalWidth = frameSize * 0.9;
    const spacing = totalWidth / activeTypes.length;
    const startX = frameX + (frameSize - totalWidth) / 2;

    activeTypes.forEach((type, i) => {
      drawSingleBin(
        startX + i * spacing + spacing / 2,
        36,
        Math.min(88, spacing * 0.72),
        110,
        type.color || "#4caf50",
        getBinDisplayLabel(type)
      );
    });
  }

  function drawSingleBin(cx, topY, width, height, color, label) {
    const left = cx - width / 2;
    const lidH = 16;

    ctx.beginPath();
    ctx.ellipse(cx, topY + height + 6, width * 0.45, 10, 0, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(0,0,0,0.15)";
    ctx.fill();

    ctx.fillStyle = color;
    ctx.strokeStyle = shadeColor(color, -20);
    ctx.lineWidth = 2;
    roundRect(ctx, left, topY, width, height, 8, true, true);

    ctx.fillStyle = shadeColor(color, 8);
    ctx.strokeStyle = shadeColor(color, -30);
    roundRect(
      ctx,
      left - 8,
      topY - lidH + 6,
      width + 16,
      lidH,
      8,
      true,
      true
    );

    ctx.fillStyle = "#000";
    ctx.font = "bold 12px Arial";
    ctx.textAlign = "center";
    ctx.fillText(label, cx, topY + height + 28);
  }

  function redraw() {
    drawGrid();
    drawBins();
  }
 function getTrashMergeKey(cell, colIndex) {
  if (!cell) return "";

  const type =
    cell.trash_type ||
    cell.type ||
    cell.key ||
    cell.category ||
    colIndex;

  const img = cell.img || "";

  return type + "|" + img;
}

function mergeTrashMatrix(matrix) {
  if (!Array.isArray(matrix)) return [];

  const merged = matrix.map(row => Array.isArray(row) ? row.map(cell => cell ? { ...cell } : null) : []);
  const seen = {};

  for (let r = 0; r < merged.length; r++) {
    for (let c = 0; c < merged[r].length; c++) {
      const cell = merged[r][c];
      if (!cell) continue;

      const key = getTrashMergeKey(cell, c);
      const count = Number(cell.count || 1);

      if (!seen[key]) {
        cell.count = count;
        seen[key] = cell;
      } else {
        seen[key].count = Number(seen[key].count || 1) + count;
        merged[r][c] = null;
      }
    }
  }

  return merged;
}
function renderFromDB(matrix) {
  const layer = trashLayer;
  if (!layer) return;
  matrix = mergeTrashMatrix(matrix);
  syncTrashLayerScale();
  layer.innerHTML = "";

    const cSize = cellSize();
    const gX = gridX();

    matrix.forEach((row, r) => {
      row.forEach((cell, c) => {
        if (!cell) return;

        const div = document.createElement("div");
        div.style.position = "absolute";
        div.style.left = gX + c * cSize + cSize / 2 - 20 + "px";
        div.style.top = frameY + r * cSize + cSize / 2 - 20 + "px";

        const img = document.createElement("img");
        img.src = cell.img;
        img.style.width = "40px";

        div.appendChild(img);

        if (cell.count && cell.count > 1) {
          const badge = document.createElement("div");
          badge.innerText = "x" + cell.count;

          badge.style.position = "absolute";
          badge.style.top = "-10px";
          badge.style.right = "-10px";
          badge.style.background = "red";
          badge.style.color = "white";
          badge.style.fontSize = "12px";
          badge.style.borderRadius = "50%";
          badge.style.padding = "2px 6px";

          div.appendChild(badge);
        }

        layer.appendChild(div);
      });
    });
  }

  function renderTrucks() {
    truckLayer.querySelectorAll(".truck[data-trash-type]").forEach(el => el.remove());

    activeTypes.forEach(type => {
      const img = document.createElement("img");

      img.src = type.truck_img || DEFAULT_TYPES.find(d => d.key === type.key)?.truck_img || "";
      img.id = type.truck_id || ("truck_" + type.key);
      img.dataset.trashType = type.key;
      img.className = "truck";
      img.style.display = "none";

      truckLayer.appendChild(img);
    });
  }

  function getDaySortValue(day) {
    const order = {
      "2": 1,
      "3": 2,
      "4": 3,
      "5": 4,
      "6": 5,
      "7": 6,
      "1": 7
    };

    return order[String(day)] || 99;
  }

  function getTruckOptionText(type, day) {
    const lang = getMatrixLanguage();
    const truckLabel = getTruckLabel(type);

    if (!day) {
      if (lang === "en") {
        return `${truckLabel} truck (${matrixText("no_day_selected")})`;
      }

      return `${matrixText("garbage_truck_prefix")} ${truckLabel} (${matrixText("no_day_selected")})`;
    }

    if (lang === "en") {
      return `${getDayLabel(day)} - ${truckLabel} truck`;
    }

    return `${getDayLabel(day)} - ${matrixText("garbage_truck_prefix")} ${truckLabel}`;
  }

  function renderTruckOptions() {
    if (!daySelect) return;

    daySelect.innerHTML = "";

    const options = [];

    activeTypes.forEach(type => {
      const days = normalizeDays(type.collection_days);

      if (days.length === 0) {
        options.push({
          sortDay: 99,
          value: type.key,
          trashType: type.key,
          day: "",
          text: getTruckOptionText(type, "")
        });

        return;
      }

      days.forEach(day => {
        options.push({
          sortDay: getDaySortValue(day),
          value: type.key + "|" + day,
          trashType: type.key,
          day: day,
          text: getTruckOptionText(type, day)
        });
      });
    });

    options.sort((a, b) => {
      if (a.sortDay !== b.sortDay) {
        return a.sortDay - b.sortDay;
      }

      return a.text.localeCompare(b.text, getMatrixLanguage() === "en" ? "en" : "vi");
    });

    options.forEach(item => {
      const opt = document.createElement("option");

      opt.value = item.value;
      opt.dataset.trashType = item.trashType;
      opt.dataset.day = item.day;
      opt.textContent = item.text;

      daySelect.appendChild(opt);
    });
  }

  function getTruckByType(typeKey) {
    const config = activeTypes.find(t => t.key === typeKey);
    if (!config) return null;

    return document.getElementById(config.truck_id || ("truck_" + config.key));
  }

  function randomSeconds() {
    return Math.floor(Math.random() * 20) + 5;
  }

  function startRandomCountdown() {
    const box = document.getElementById("countdownBox");
    const numberEl = document.getElementById("countdownNumber");

    if (!box || !numberEl) return;

    let timeLeft = randomSeconds();

    box.style.display = "block";
    numberEl.textContent = timeLeft;

    const timer = setInterval(() => {
      timeLeft--;
      numberEl.textContent = timeLeft;

      if (timeLeft <= 0) {
        clearInterval(timer);
        box.style.display = "none";

        const modal = document.getElementById("dayModal");
        if (modal) modal.style.display = "flex";

        setTimeout(startRandomCountdown, 3000);
      }
    }, 1000);
  }

  function showToast(message, type = "success") {
    const toast = document.getElementById("toast");
    if (!toast) return;

    toast.className = "toast " + type;
    toast.innerText = message;
    toast.style.display = "block";

    setTimeout(() => {
      toast.style.display = "none";
    }, 2000);
  }

  function getRemovedTrash(oldM, newM) {
    const list = [];
    const cSize = cellSize();
    const gX = gridX();

    for (let r = 0; r < oldM.length; r++) {
      for (let c = 0; c < oldM[r].length; c++) {
        if (oldM[r][c] && (!newM[r] || !newM[r][c])) {
          const point = canvasPointToPage(
             gX + c * cSize + cSize / 2,
             frameY + r * cSize + cSize / 2
          );

          list.push({
             r: r,
             c: c,
             x: point.x,
             y: point.y
           });
        }
      }
    }

    return list;
  }

  function runTruckCollect(typeKey, oldMatrix, newMatrix) {
    const truck = getTruckByType(typeKey);
    const worker = document.getElementById("worker");

    if (!truck || !worker) return;

    const trashList = getRemovedTrash(oldMatrix, newMatrix);

    if (trashList.length === 0) {
      showToast(matrixText("no_trash_for_type"), "error");
      return;
    }

    let i = 0;

    truck.style.display = "block";
    truck.style.transition = "none";
    truck.style.left = "-400px";

    setTimeout(moveTruckToFirst, 100);

    function moveTruckToFirst() {
      const first = trashList[0];

      truck.style.transition = "left 1.2s linear";
      truck.style.left = (first.x - 100) + "px";

      setTimeout(startWorker, 1200);
    }

    function startWorker() {
      const rect = canvas.getBoundingClientRect();
      worker.style.display = "block";
      worker.style.left = truck.style.left;
      worker.style.top = (rect.top + window.scrollY + 40) + "px";
      moveWorker();
    }

    function moveWorker() {
      if (i >= trashList.length) {
        const rect = canvas.getBoundingClientRect();
        worker.style.left = truck.style.left;
        worker.style.top = (rect.top + window.scrollY + 40) + "px";

        setTimeout(() => {
          currentMatrix = newMatrix;

          redraw();
          renderFromDB(currentMatrix);

          const rect = worker.getBoundingClientRect();

          spawnCoin(
            rect.left + window.scrollX + 40,
            rect.top + window.scrollY,
            lastAddedCoin
          );

          if (coinCounter) {
            coinCounter.innerHTML = coins + " 💰";
          }

          worker.style.display = "none";

          truck.style.transition = "left 4s linear";
          truck.style.left = "1500px";

          setTimeout(() => {
            truck.style.display = "none";
          }, 3000);
        }, 1200);

        return;
      }

      const target = trashList[i];

      worker.style.left = target.x + "px";
      worker.style.top = target.y + "px";

      setTimeout(() => {
        oldMatrix[target.r][target.c] = null;

        redraw();
        renderFromDB(oldMatrix);

        i++;
        moveWorker();
      }, 600);
    }
  }

  function spawnCoin(x, y, amount = 1) {
    const coin = document.createElement("div");

    coin.innerText = "+" + amount + " 💰";
    coin.style.position = "absolute";
    coin.style.left = x + "px";
    coin.style.top = y + "px";
    coin.style.color = "#FFD700";
    coin.style.fontWeight = "bold";
    coin.style.fontSize = "22px";
    coin.style.textShadow = "0 0 8px gold";
    coin.style.zIndex = "9999";
    coin.style.pointerEvents = "none";
    coin.style.transition = "all 0.8s ease-out";
    coin.style.opacity = "1";

    document.body.appendChild(coin);

    setTimeout(() => {
      coin.style.top = (y - 60) + "px";
      coin.style.opacity = "0";
    }, 50);

    setTimeout(() => {
      coin.remove();
    }, 900);
  }

  function updateTextNodeBeforeSpan(parent, text) {
    if (!parent) return;

    const textNode = Array.from(parent.childNodes).find(node => {
      return node.nodeType === Node.TEXT_NODE && node.textContent.trim().length > 0;
    });

    if (textNode) {
      textNode.nodeValue = text + " ";
    } else {
      parent.insertBefore(document.createTextNode(text + " "), parent.firstChild);
    }
  }

  function applyStaticLanguage() {
    document.querySelectorAll("[data-i18n]").forEach(el => {
      const key = el.dataset.i18n;
      el.textContent = matrixText(key);
    });

    const collectedBtn =
      document.getElementById("collectedTrashBtn") ||
      Array.from(document.querySelectorAll("button")).find(btn => {
        const text = btn.textContent.trim();
        return text.includes("Rác đã thu thập") || text.includes("Collected trash");
      });

    if (collectedBtn) {
      collectedBtn.innerHTML = "🗑️ " + matrixText("collected_trash");
    }

    const dayTitle = document.querySelector("#dayModal .sell-box h3");
    if (dayTitle) {
      dayTitle.textContent = matrixText("choose_day_title");
    }

    const confirmDayBtn = document.getElementById("confirmDay");
    if (confirmDayBtn) {
      confirmDayBtn.textContent = matrixText("confirm");
    }
  }

  function applyLanguageUI() {
    applyStaticLanguage();
    renderTruckOptions();
    redraw();
  }

  window.updateMatrixLanguage = function (lang) {
    if (lang) {
      localStorage.setItem("appLanguage", normalizeLanguage(lang));
    }

    currentLanguage = getMatrixLanguage();
    applyLanguageUI();
  };

  window.addEventListener("appLanguageChanged", function () {
    currentLanguage = getMatrixLanguage();
    applyLanguageUI();
  });

  window.addEventListener("storage", function () {
    currentLanguage = getMatrixLanguage();
    applyLanguageUI();
  });
window.addEventListener("appLanguageChanged", function () {
  currentLanguage = getMatrixLanguage();
  applyLanguageUI();
});

window.addEventListener("storage", function (event) {
  if (event.key === "appLanguage") {
    currentLanguage = getMatrixLanguage();
    applyLanguageUI();
  }
});

  function rerenderResponsiveMatrix() {
  syncTrashLayerScale();
  currentMatrix = mergeTrashMatrix(currentMatrix);
  redraw();
  renderFromDB(currentMatrix);
  }
  window.addEventListener("resize", rerenderResponsiveMatrix);
  window.addEventListener("orientationchange", function () {
    setTimeout(rerenderResponsiveMatrix, 250);
  });
  syncTrashLayerScale();
  renderTrucks();
  renderTruckOptions();
  redraw();
  applyStaticLanguage();

  Promise.all([
    fetch("/accounts/trash-matrix/").then(r => r.json()),
    fetch("/accounts/player-data/").then(r => r.json())
  ])
    .then(([trashData, playerData]) => {
      syncTypesFromServer(trashData);
      redraw();

      coins = playerData.coin || 0;

      if (coinCounter) {
        coinCounter.innerHTML = coins + " 💰";
      }

      currentMatrix = mergeTrashMatrix(trashData.matrix || []);
      renderFromDB(currentMatrix);
      applyLanguageUI();
    })
    .catch(() => {
      showToast(matrixText("load_error"), "error");
    });

  startRandomCountdown();

  const confirmDayBtn = document.getElementById("confirmDay");

  if (confirmDayBtn) {
    confirmDayBtn.onclick = function () {
      const selectedOption = daySelect?.selectedOptions?.[0];
      const trashType = selectedOption?.dataset.trashType || "";
      const selectedDay = selectedOption?.dataset.day || "";

      if (!trashType) {
        showToast(matrixText("no_truck_enabled"), "error");
        return;
      }

      const modal = document.getElementById("dayModal");
      if (modal) modal.style.display = "none";

      const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]")?.value;

      fetch("/collect-trash/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken
        },
        body: JSON.stringify({
          trash_type: trashType,
          day: selectedDay
        })
      })
        .then(res => {
          if (!res.ok) throw new Error("collect failed");
          return res.json();
        })
        .then(data => {
          syncTypesFromServer(data);

          coins = data.coin;
          lastAddedCoin = data.added;

          const newMatrix = mergeTrashMatrix(data.matrix || []);
          const oldMatrix = JSON.parse(JSON.stringify(currentMatrix));

          runTruckCollect(trashType, oldMatrix, newMatrix);
        })
        .catch(() => {
          showToast(matrixText("server_error"), "error");
        });
    };
  }
};

