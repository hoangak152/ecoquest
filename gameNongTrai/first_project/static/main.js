const STORAGE_KEY = `trashGrid_user_${USER_ID}`;
window.TRASH_SIZE = 60;
function normalizeMainLanguage(value) {
    const lang = String(value || "").toLowerCase();

    if (lang === "en" || lang === "english") {
        return "en";
    }

    return "vi";
}

function getMainLanguage() {
    if (typeof window.getAppLanguage === "function") {
        return normalizeMainLanguage(window.getAppLanguage());
    }

    const savedLang =
        localStorage.getItem("appLanguage") ||
        localStorage.getItem("language") ||
        localStorage.getItem("lang") ||
        localStorage.getItem("selectedLanguage");

    return normalizeMainLanguage(savedLang);
}

const MAIN_TEXT = {
    vi: {
        wrong: [
            "Sai rồi, thử lại thôi!",
            "Chưa đúng rồi!",
            "Rác này không thuộc thùng đó!",
            "Ôi không, chọn nhầm thùng rồi!",
            "Không đúng loại rác nha!",
            "Gần đúng rồi, thử thùng khác nhé!",
            "Chưa phải thùng này đâu!",
            "Bạn bỏ nhầm thùng rồi!",
            "Rác này cần phân loại lại!",
            "Thử lại nào!"
        ],
        logout_confirm: "Bạn có chắc chắn muốn đăng xuất không?",
        harvest_error: "Lỗi thu hoạch! Xem console",
        harvest_success: "Thu hoạch thành công!",
        total: "Tổng",
        coin: "xu"
    },
    en: {
        wrong: [
            "That’s not correct!",
            "Not the right bin!",
            "This trash doesn’t belong there!",
            "Oops, wrong bin!",
            "Wrong category!",
            "Almost, try another bin!",
            "Not this bin!",
            "You dropped it in the wrong bin!",
            "This needs a different bin!",
            "Try again!"
        ],
        logout_confirm: "Are you sure you want to log out?",
        harvest_error: "Harvest failed! Check console",
        harvest_success: "Harvest successful!",
        total: "Total",
        coin: "coins"
    }
};

function mainText(key) {
    const lang = getMainLanguage();
    const value = MAIN_TEXT[lang]?.[key] || MAIN_TEXT.vi[key] || key;

    if (Array.isArray(value)) {
        return value[Math.floor(Math.random() * value.length)];
    }

    return value;
}
const PRAISES = {
    vi: [
        { text: "Giỏi quá!", audio: "/static/music/praise/vi/Gioi_qua.mp3" },
        { text: "Chính xác!", audio: "/static/music/praise/vi/Chinh_xac.mp3" },
        { text: "Tuyệt vời!", audio: "/static/music/praise/vi/Tuyet_voi.mp3" },
        { text: "Bạn làm tốt lắm!", audio: "/static/music/praise/vi/Ban_lam_tot_lam.mp3" },
        { text: "Chuẩn không cần chỉnh!", audio: "/static/music/praise/vi/Chuan_khong_can_chinh.mp3" },
        { text: "Xuất sắc!", audio: "/static/music/praise/vi/Xuat_sac.mp3" },
        { text: "Quá đỉnh!", audio: "/static/music/praise/vi/Qua_dinh.mp3" },
        { text: "Đúng rồi!", audio: "/static/music/praise/vi/Dung_roi.mp3" },
        { text: "Tiếp tục phát huy!", audio: "/static/music/praise/vi/Tiep_tuc_phat_huy.mp3" }
    ],
    en: [
        { text: "Great job!", audio: "/static/music/praise/en/Great_job.mp3" },
        { text: "Exactly!", audio: "/static/music/praise/en/Exactly.mp3" },
        { text: "Excellent!", audio: "/static/music/praise/en/Excellent.mp3" },
        { text: "You did great!", audio: "/static/music/praise/en/You_did_great.mp3" },
        { text: "Perfect!", audio: "/static/music/praise/en/Perfect.mp3" },
        { text: "Outstanding!", audio: "/static/music/praise/en/Outstanding.mp3" },
        { text: "Awesome!", audio: "/static/music/praise/en/Awesome.mp3" },
        { text: "Correct!", audio: "/static/music/praise/en/Correct.mp3" },
        { text: "Keep it up!", audio: "/static/music/praise/en/Keep_it_up.mp3" }
    ]
};

const COMBO_PRAISES = {
    vi: {
        combo3: { text: "🔥 Tuyệt vời!", audio: "/static/music/praise/vi/Tuyet_voi.mp3" },
        combo5: { text: "💥 Siêu đỉnh!", audio: "/static/music/praise/vi/sieu_dinh.mp3" },
        combo8: { text: "👑 Huyền thoại!", audio: "/static/music/praise/vi/huyen_thoai.mp3" }
    },
    en: {
        combo3: { text: "🔥 Excellent!", audio: "/static/music/praise/en/Excellent.mp3" },
        combo5: { text: "💥 Super awesome!", audio: "/static/music/praise/en/super_awesome.mp3" },
        combo8: { text: "👑 Legendary!", audio: "/static/music/praise/en/legendary.mp3" }
    }
};

let PRAISE_AUDIO_PLAYER = null;
function getPraiseLanguage() {
    return getMainLanguage();
}

function playPraiseAudio(url) {
    if (!url) return;

    try {
        if (PRAISE_AUDIO_PLAYER) {
            PRAISE_AUDIO_PLAYER.pause();
            PRAISE_AUDIO_PLAYER.currentTime = 0;
        }

        PRAISE_AUDIO_PLAYER = new Audio(url);
        PRAISE_AUDIO_PLAYER.play().catch(function () {});
    } catch (error) {
        console.warn("Không phát được voice lời khen:", error);
    }
}

function getRandomPraiseInfo() {
    const lang = getPraiseLanguage();
    const list = PRAISES[lang] || PRAISES.vi;

    return list[Math.floor(Math.random() * list.length)];
}

function getComboPraiseInfo(combo) {
    const lang = getPraiseLanguage();
    const comboList = COMBO_PRAISES[lang] || COMBO_PRAISES.vi;

    if (combo >= 8) return comboList.combo8;
    if (combo >= 5) return comboList.combo5;
    if (combo >= 3) return comboList.combo3;

    return getRandomPraiseInfo();
}
let coins = 0;
let pendingScoreUpdates = [];

function trackScoreUpdate(promise) {
    pendingScoreUpdates.push(promise);

    promise.finally(() => {
        pendingScoreUpdates = pendingScoreUpdates.filter(item => item !== promise);
    });

    return promise;
}

window.waitForPendingScoreUpdates = async function() {
    const pending = pendingScoreUpdates.slice();

    if (pending.length > 0) {
        await Promise.allSettled(pending);
    }
};
function updateCoinDisplay() {
    const coinCounter = document.getElementById("coinCounter");
    if (coinCounter) coinCounter.textContent = (coins ?? 0) + " 💰";
}

function safeGetStorage(key) {
    try { return JSON.parse(localStorage.getItem(key)); }
    catch(e) { return null; }
}
function safeSetStorage(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); }
    catch(e) {}
}
function safeRemoveStorage(key) {
    try { localStorage.removeItem(key); }
    catch(e) {}
}

// =========================================================
//  DRAG START — global để level system dùng được
// ============================================================
function dragStart(e) {
    const target = e.target;
    const size = window.TRASH_SIZE || 60;

    e.dataTransfer.setData('id', target.id);
    e.dataTransfer.setData('type', target.dataset.type);

    const dragImg = target.cloneNode(true);
    const rect = target.getBoundingClientRect();
    const dragW = rect.width || size;
    const dragH = rect.height || size;

    dragImg.style.width = dragW + 'px';
    dragImg.style.height = dragH + 'px';
    dragImg.style.objectFit = 'contain';
    dragImg.style.position = 'fixed';
    dragImg.style.left = '-9999px';
    dragImg.style.top = '-9999px';
    dragImg.style.pointerEvents = 'none';

    document.body.appendChild(dragImg);
    e.dataTransfer.setDragImage(dragImg, dragW / 2, dragH / 2);

    setTimeout(() => dragImg.remove(), 0);
}

function allowDrop(e) { e.preventDefault(); e.currentTarget.classList.add('drag-over'); }
function dragLeave(el) { el.classList.remove('drag-over'); }

let TOAST_TIMER = null;

function getToastDuration(message) {
    const textLength = String(message || "").length;

    // Câu ngắn vẫn hiện đủ lâu, câu dài hiện lâu hơn
    return Math.min(4500, 2600 + textLength * 45);
}

function showToast(message, type = "error", time = null) {
    const toast = document.getElementById("toast");
    if (!toast) return;

    // Xóa timer cũ để câu mới không bị câu cũ tắt mất
    if (TOAST_TIMER) {
        clearTimeout(TOAST_TIMER);
        TOAST_TIMER = null;
    }

    toast.textContent = message;

    // Reset class để animation chạy lại rõ ràng
    toast.className = "";
    void toast.offsetWidth;

    toast.className = `show ${type}`;

    const duration = time || getToastDuration(message);

    TOAST_TIMER = setTimeout(() => {
        toast.className = "";
        TOAST_TIMER = null;
    }, duration);
}

// ============================================================
//  DROP HANDLER — global để level system dùng được
// ============================================================
function getBinAtPoint(x, y) {
    const el = document.elementFromPoint(x, y);
    return el ? el.closest(".graphic") : null;
}

function makeTouchDropEvent(img) {
    return {
        preventDefault() {},
        dataTransfer: {
            getData(key) {
                if (key === "id") return img.id;
                if (key === "type") return img.dataset.type;
                return "";
            }
        }
    };
}

function clearDragOverBins() {
    document.querySelectorAll(".graphic.drag-over").forEach(bin => {
        bin.classList.remove("drag-over");
    });
}

function enableTouchTrashDrag(img) {
    let clone = null;
    let dragging = false;

    function isTouchLike(e) {
        return e.pointerType === "touch" || e.pointerType === "pen";
    }

    function moveClone(e) {
        if (!clone) return;

        clone.style.left = e.clientX + "px";
        clone.style.top = e.clientY + "px";

        clearDragOverBins();

        const bin = getBinAtPoint(e.clientX, e.clientY);
        if (bin) {
            bin.classList.add("drag-over");
        }
    }

    img.addEventListener("pointerdown", function (e) {
        /*
           Desktop dùng HTML5 drag/drop.
           Mobile/tablet mới dùng pointer drag.
        */
        if (!isTouchLike(e)) return;
        if (img.style.visibility === "hidden") return;

        e.preventDefault();

        dragging = true;

        try {
            img.setPointerCapture(e.pointerId);
        } catch (_) {}

        if (typeof img.onmousedown === "function") {
            img.onmousedown(e);
        }

        const rect = img.getBoundingClientRect();

        clone = img.cloneNode(true);
        clone.removeAttribute("id");
        clone.className = "trash drag-clone";
        clone.style.width = rect.width + "px";
        clone.style.height = "auto";

        document.body.appendChild(clone);

        img.style.opacity = "0.45";
        moveClone(e);
    }, { passive: false });

    img.addEventListener("pointermove", function (e) {
        if (!dragging) return;

        e.preventDefault();
        moveClone(e);
    }, { passive: false });

    function finishDrag(e) {
        if (!dragging) return;

        e.preventDefault();

        dragging = false;

        const bin = getBinAtPoint(e.clientX, e.clientY);

        clearDragOverBins();

        if (clone) {
            clone.remove();
            clone = null;
        }

        img.style.opacity = "";

        if (bin) {
            dropHandler(makeTouchDropEvent(img), bin);
        }
    }

    img.addEventListener("pointerup", finishDrag, { passive: false });
    img.addEventListener("pointercancel", finishDrag, { passive: false });
}
function dropHandler(e, targetDiv) {
    e.preventDefault();
    targetDiv.classList.remove("drag-over");

    const rect   = targetDiv.getBoundingClientRect();
    const id     = e.dataTransfer.getData("id");
    const type   = e.dataTransfer.getData("type");
    const accept = targetDiv.dataset.accept;

    if (type !== accept) {
        showToast(mainText("wrong"), "error");
        combo = 0;
        spawnCoinEffect(rect.left + rect.width / 2, rect.top, false);
        fetch("/accounts/add-trash/", {
            method: "POST",
            headers: { "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value },
            body: new URLSearchParams({ gain: -1 })
        })
        .then(res => res.json())
        .then(data => { coins = data.coin; updateCoinDisplay(); });
        return;
    }
    targetDiv.classList.add("bin-correct");
    combo++; // 🔥 tăng combo
    showPraiseAt(rect.left + rect.width/2, rect.top);
    setTimeout(() => targetDiv.classList.remove("bin-correct"), 400);
    const colMap = { organic: 0, recycle: 1, hazard: 2, other: 3 };
    const col = colMap[type];
    if (col === undefined) return;

    let grid = safeGetStorage(STORAGE_KEY) ||
        Array.from({ length: 4 }, () => Array(4).fill(null));

    const imgEl  = document.getElementById(id);
    if (!imgEl) return;
    const imgSrc = imgEl.src;

    let row = grid.findIndex(r => r[col] && r[col].img === imgSrc);
    if (row !== -1) {
        grid[row][col].count += 1;
    } else {
        row = grid.findIndex(r => r[col] === null);
       if (row === -1) {
          grid.push([null, null, null, null]);
          row = grid.length - 1;
    }
        grid[row][col] = { img: imgSrc, count: 1 };
    }

    safeSetStorage(STORAGE_KEY, grid);
    imgEl.style.visibility = "hidden";
    renderGridFromStorage();
    checkAllTrashCleaned();

    targetDiv.classList.add("shake");
    setTimeout(() => targetDiv.classList.remove("shake"), 400);

    const tick = document.createElement("div");
    tick.className   = "tick";
    tick.textContent = "✔";
    targetDiv.appendChild(tick);
    setTimeout(() => tick.remove(), 1000);

    spawnCoinEffect(rect.left + rect.width / 2, rect.top, true);
    spawnStarEffect(rect.left + rect.width / 2, rect.top);
    const scoreUpdateRequest = fetch("/accounts/add-trash/", {
    method: "POST",
    headers: { "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value },
    body: new URLSearchParams({ trash_type: type, image: imgSrc, gain: 2 })
})
.then(res => res.json())
.then(data => {
    coins = data.coin;
    updateCoinDisplay();
})
.catch(error => {
    console.error("Không cập nhật được điểm phân loại:", error);
});

trackScoreUpdate(scoreUpdateRequest);
}

// ============================================================
//  HARVEST BUTTON
// ============================================================
window.addEventListener("DOMContentLoaded", function() {
    const harvestBtn = document.getElementById("harvestBtn");
    if (!harvestBtn) return;
    harvestBtn.addEventListener("click", function() {
        fetch("/harvest/")
            .then(res => {
                if (!res.ok) throw new Error("Lỗi server: " + res.status);
                return res.json();
            })
            .then(data => {
                coins = data.coin;
                updateCoinDisplay();
                document.body.style.backgroundImage = "url('/static/img/background.png')";
                showHarvestToast(data.coin);
                harvestBtn.style.display = "none";
                safeRemoveStorage(STORAGE_KEY);
            })
            .catch(err => {
                console.error("Lỗi fetch:", err);
                alert(mainText("harvest_error"));
            });
    });
});

// ============================================================
//  CANVAS & GRID
// ============================================================
window.onload = function() {
    const canvas   = document.getElementById('gameCanvas');
    const ctx      = canvas.getContext('2d');
    const W        = canvas.width, H = canvas.height;
    const gridSize = 4;
    const padding  = 28;
    const topArea  = 180;
    const frameSize = Math.min(W - padding*2, H - padding - topArea - 20);
    const frameX   = (W - frameSize) / 2;
    const frameY   = topArea + 20;
    const coinCounter = document.getElementById("coinCounter");
    fetch("/accounts/player-data/")
        .then(res => res.json())
        .then(data => { coins = data.coin || 0; updateCoinDisplay(); })
        .catch(() => { coins = 0; updateCoinDisplay(); });
     loadActivePet();
    function spawnCoinEffect(startX, startY) {
        const coin = document.createElement("div");
        coin.textContent = "💰";
        coin.style.cssText = `position:absolute;left:${startX}px;top:${startY}px;font-size:24px;transition:all 1s ease-out;`;
        document.body.appendChild(coin);
        const rect = coinCounter.getBoundingClientRect();
        setTimeout(() => {
            coin.style.left      = rect.left + rect.width/2 + "px";
            coin.style.top       = rect.top  + rect.height/2 + "px";
            coin.style.opacity   = 0;
            coin.style.transform = "scale(0.5)";
        }, 50);
        setTimeout(() => coin.remove(), 1100);
    }
    window.spawnCoinEffect = spawnCoinEffect;

    function drawGrid() {
        ctx.clearRect(0, 0, W, H);
        ctx.fillStyle   = 'rgba(255,255,255,0.85)';
        ctx.strokeStyle = '#2f2f2f';
        ctx.lineWidth   = 3;
        ctx.fillRect(frameX, frameY, frameSize, frameSize);
        ctx.strokeRect(frameX, frameY, frameSize, frameSize);
        const cellSize = frameSize / gridSize;
        ctx.lineWidth   = 1.5;
        ctx.strokeStyle = '#bdbdbd';
        for (let i = 1; i < gridSize; i++) {
            ctx.beginPath(); ctx.moveTo(frameX + i*cellSize, frameY); ctx.lineTo(frameX + i*cellSize, frameY + frameSize); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(frameX, frameY + i*cellSize); ctx.lineTo(frameX + frameSize, frameY + i*cellSize); ctx.stroke();
        }
        for (let r = 0; r < gridSize; r++)
            for (let c = 0; c < gridSize; c++) {
                ctx.fillStyle = 'rgba(127,192,110,0.07)';
                ctx.fillRect(frameX + c*cellSize + 6, frameY + r*cellSize + 6, cellSize - 12, cellSize - 12);
            }
    }

    window.renderGridFromStorage = function() {
        drawGrid();
        const grid     = safeGetStorage(STORAGE_KEY) || Array.from({ length: 4 }, () => Array(4).fill(null));
        const cellSize = frameSize / gridSize;
        for (let r = 0; r < gridSize; r++) {
            for (let c = 0; c < gridSize; c++) {
                const cell = grid[r][c];
                if (!cell) continue;
                const img  = new Image();
                img.src    = cell.img;
                const size = 42;
                const x    = frameX + c*cellSize + (cellSize - size)/2;
                const y    = frameY + r*cellSize + (cellSize - size)/2;
                img.onload = () => {
                    ctx.drawImage(img, x, y, size, size);
                    ctx.fillStyle = "red";
                    ctx.font      = "bold 14px Arial";
                    ctx.fillText("x" + cell.count, x + size - 8, y + size);
                };
            }
        }
    };

    window.renderGridFromStorage();
};

// ============================================================
//  FARM HELPERS
// ============================================================
function showFarmMessage(text, topPx = 90) {
    const msg = document.createElement("div");
    msg.innerText = text;
    msg.style.cssText = `
        position: fixed;
        top: ${topPx}px;
        left: 50%;
        transform: translateX(-50%);
        background: rgba(0,128,0,0.85);
        color: white;
        padding: 15px 25px;
        border-radius: 10px;
        font-size: 18px;
        z-index: 999999;
        box-shadow: 0 4px 10px rgba(0,0,0,0.3);
    `;
    document.body.appendChild(msg);
    setTimeout(() => msg.remove(), 3000);
}

function checkAllTrashCleaned() {
}

function dogClick(dog) {
    dog.classList.remove('go-right', 'flip');

    const rect = dog.getBoundingClientRect();

    // 🔥 tạo nhiều trái tim
    for (let i = 0; i < 6; i++) {
        const heart = document.createElement("div");
        heart.className = "heart";
        heart.innerHTML = "❤️";

        // random vị trí quanh con chó
        const offsetX = (Math.random() - 0.5) * 40;
        const offsetY = (Math.random() - 0.5) * 20;

        heart.style.left = rect.left + rect.width / 2 + offsetX + "px";
        heart.style.top  = rect.top + rect.height / 2 + offsetY + "px";
        heart.style.transform = "translate(-50%, -50%)";

        document.body.appendChild(heart);

        setTimeout(() => heart.remove(), 1000);
    }

    // animation chó
    dog.classList.add('dog-jump');

    setTimeout(() => {
        dog.classList.remove('dog-jump');
        dog.classList.add('go-right');
    }, 600);

    setTimeout(() => {
        dog.classList.add('flip');
        dog.style.right = "-70px";
    }, 1600);

    setTimeout(() => {
        dog.classList.remove('flip');
    }, 2600);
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
        c.style.animationDelay  = Math.random() * 0.5 + "s";
        document.body.appendChild(c);
        setTimeout(() => c.remove(), 2500);
    }
    for (let i = 0; i < 12; i++) {
        setTimeout(() => {
            const h = document.createElement("div");
            h.className   = "heart";
            h.innerHTML   = "❤️";
            h.style.left  = 45 + Math.random() * 10 + "vw";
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

function randomColor() {
    return ["#ff4d4d","#ffd633","#4dff88","#4da6ff","#ff66cc"][Math.floor(Math.random()*5)];
}

function confirmLogout() {
    if (confirm(mainText("logout_confirm"))) {
        document.getElementById("logout-form").submit();
    }
}

function clearTrashOnLogout() {
    safeRemoveStorage(STORAGE_KEY);
}

function showHarvestToast(coin) {
    const toast = document.createElement("div");

    toast.innerHTML = `
        <span style="font-size:28px">💰</span>
        <div>
            <div style="font-weight:bold;font-size:16px">
                ${mainText("harvest_success")}
            </div>
            <div style="font-size:13px;opacity:0.9">
                +50 ${mainText("coin")} · ${mainText("total")}: ${coin} 💰
            </div>
        </div>
    `;
    toast.innerHTML = `<span style="font-size:28px">💰</span><div><div style="font-weight:bold;font-size:16px">Thu hoạch thành công!</div><div style="font-size:13px;opacity:0.9">+50 coin · Tổng: ${coin} 💰</div></div>`;
    toast.style.cssText = `position:fixed;bottom:30px;right:30px;background:linear-gradient(135deg,#2d7a2d,#4caf50);color:white;padding:16px 22px;border-radius:16px;display:flex;align-items:center;gap:14px;box-shadow:0 6px 24px rgba(0,0,0,0.25);z-index:99999;font-family:sans-serif;transform:translateX(120%);transition:transform 0.4s cubic-bezier(0.175,0.885,0.32,1.275);`;
    document.body.appendChild(toast);
    setTimeout(() => toast.style.transform = "translateX(0)", 50);
    setTimeout(() => {
        toast.style.transform = "translateX(120%)";
        setTimeout(() => toast.remove(), 400);
    }, 3000);
}
function showVideo() {
    const box = document.getElementById("videoBox");
    const video = document.getElementById("introVideo");

    if (video && !video.dataset.loaded) {
        const src = video.dataset.src || "/static/img/videogioithieu.small.mp4";
        video.src = src;
        video.dataset.loaded = "1";
    }

    if (box) {
        box.style.display = "block";
    }
}
function spawnStarEffect(x, y) {
    for (let i = 0; i < 12; i++) { // nhiều sao hơn
        const star = document.createElement("div");
        star.textContent = "⭐";

        const size = 20 + Math.random() * 20; // 20 → 40px

        star.style.cssText = `
            position: absolute;
            left: ${x}px;
            top: ${y}px;
            font-size: ${size}px;
            pointer-events: none;
            z-index: 9999;
            opacity: 1;
            filter: drop-shadow(0 0 6px gold);
            transition: all 0.9s cubic-bezier(0.2,0.8,0.2,1);
        `;

        document.body.appendChild(star);

        const angle = (Math.PI * 2 * i) / 12;
        const distance = 80 + Math.random() * 40;

        setTimeout(() => {
            star.style.left = x + Math.cos(angle) * distance + "px";
            star.style.top  = y + Math.sin(angle) * distance + "px";
            star.style.opacity = 0;
            star.style.transform = `
                scale(0.3)
                rotate(${Math.random() * 360}deg)
            `;
        }, 20);

        setTimeout(() => star.remove(), 1500);
    }
}

function autoResetPet() {
    const data = localStorage.getItem(`activePet_${USER_ID}`);
    if (!data) return;

    const pet = JSON.parse(data);
    const timeLeft = pet.expire - Date.now();

    if (timeLeft > 0) {
        setTimeout(() => {
            const dog = document.querySelector(".dog");
            if (dog) dog.src = "/static/img/dog.png"; // mặc định
            localStorage.removeItem(`activePet_${USER_ID}`);
        }, timeLeft);
    }
}
window.addEventListener("load", () => {
    const dog = document.querySelector(".dog");
    if (dog) {
        dog.addEventListener("click", () => dogClick(dog));
    }
});
window.addEventListener("load", function() {
    loadActivePet();
    autoResetPet();
});
function loadActivePet() {
    const data = localStorage.getItem(`activePet_${USER_ID}`);
    if (!data) return;

    const pet = JSON.parse(data);

    if (Date.now() > pet.expire) {
        localStorage.removeItem(`activePet_${USER_ID}`);
        return;
    }

    const dog = document.querySelector(".dog");
    if (dog) {
        dog.src = pet.src;

        // chạy animation luôn
        setTimeout(() => {
            dogClick(dog);
        }, 300);
    }
}
const el = document.getElementById('gameViewport');
if (el) el.style.display = 'none';
let combo = 0; // 🔥 combo toàn cục

function showPraiseAt(x, y) {
    const el = document.createElement("div");

    const praise = getComboPraiseInfo(combo);

    el.textContent = praise.text;
    playPraiseAudio(praise.audio);

    const colors = [
        "#00e676",
        "#ff1744",
        "#ffd600",
        "#2979ff",
        "#d500f9"
    ];

    const color = colors[Math.floor(Math.random() * colors.length)];
    const size = 28 + combo * 2;

    el.style.cssText = `
        position: absolute;
        left: ${x}px;
        top: ${y}px;
        transform: translate(-50%, -50%) scale(0.5);
        font-size: ${size}px;
        font-weight: 900;
        color: ${color};
        letter-spacing: 1px;

        text-shadow:
            0 0 6px ${color},
            0 0 12px ${color},
            0 0 20px ${color},
            0 3px 6px rgba(0,0,0,0.7);

        pointer-events: none;
        z-index: 9999;
        opacity: 0;
        transition: all 1s cubic-bezier(0.2,0.8,0.2,1);
    `;

    if (combo >= 5) {
        el.style.animation = "shake 0.3s";
    }

    document.body.appendChild(el);

    setTimeout(() => {
        el.style.opacity = 1;
        el.style.transform = "translate(-50%, -80%) scale(1.3)";
    }, 50);

    setTimeout(() => {
        el.style.top = (y - 100) + "px";
        el.style.opacity = 0;
        el.style.transform = "translate(-50%, -130%) scale(0.9)";
    }, 900);

    setTimeout(() => el.remove(), 2000);
}

