const STORAGE_KEY = `trashGrid_user_${USER_ID}`;
const LV_STORAGE = `gameLevel_user_${USER_ID}`;

let coins = 0;
let currentLevel = 0;

// ================= LEVEL DATA =================
const LEVELS = [
    {
        bg: "/static/img/background.png",
        bgClean: "/static/img/bg.clean.jpg",
        label: "Level 1",
        trash: [
            { id:"r2", src:"/static/trash/giaybao.jpg", type:"recycle" },
            { id:"r8", src:"/static/trash/lonnuoc.jpg", type:"recycle" },
            { id:"r5", src:"/static/trash/glass_bottle.png", type:"recycle" },
            { id:"r3", src:"/static/trash/cachua.jpg", type:"organic" },
            { id:"r7", src:"/static/trash/xalach.png", type:"organic" },
            { id:"r1", src:"/static/trash/plastic_bag.png", type:"other" },
            { id:"r6", src:"/static/trash/pin.png", type:"hazard" },
            { id:"r4", src:"/static/trash/ongtiem.png", type:"hazard" },
            { id:"r9", src:"/static/trash/dia.png", type:"other" },
        ]
    }
];

function playSound(id) {
    const snd = document.getElementById(id);
    if (!snd) return;

    snd.currentTime = 0; // reset để spam vẫn phát
    snd.play().catch(() => {});
}
// ================= UI =================
function updateCoinDisplay() {
    const el = document.getElementById("coinCounter");
    if (el) el.textContent = coins + " 💰";
}

function showToast(msg, type="error") {
    const t = document.getElementById("toast");
    if (!t) return;

    t.textContent = msg;
    t.className = "show " + type;

    setTimeout(() => t.className = "", 2000);
}

// ================= DRAG =================
function dragStart(e) {
    e.dataTransfer.setData("id", e.target.id);
    e.dataTransfer.setData("type", e.target.dataset.type);
}

function dropHandler(e, target) {
    e.preventDefault();

    const id = e.dataTransfer.getData("id");

    const type = e.dataTransfer.getData("type");
    const accept = target.dataset.accept;

    const el = document.getElementById(id);

    //  Sai
    if (type !== accept) {
    showToast("Sai rồi! ", "error");

    coins -= 1;
    if (coins < 0) coins = 0; // không âm

    localStorage.setItem("coins", coins);
    updateCoinDisplay();

    target.classList.add("shake");
    setTimeout(() => target.classList.remove("shake"), 400);

    return;
}

    //  Đúng
    if (el) el.style.visibility = "hidden";

    coins += 2;
    localStorage.setItem("coins", coins);
    updateCoinDisplay();

    showToast("Đúng rồi! ", "success");

    checkWin();

    const tick = document.createElement("div");
    tick.className = "tick";
    tick.innerText = "✔";
    target.appendChild(tick);

    setTimeout(() => tick.remove(), 800);
}
// ================= MUSIC SYSTEM =================
let bgMusic;
let musicOn = true;

function initMusic() {
    bgMusic = document.getElementById("bgMusic");
    if (!bgMusic) return;

    bgMusic.volume = 0.4;

    // 👉 fix autoplay (phải click mới chạy)
    function startMusicOnce() {
        bgMusic.play().then(() => {
            console.log("Nhạc đã chạy");
        }).catch(err => {
            console.log("Bị chặn autoplay:", err);
        });

        document.removeEventListener("click", startMusicOnce);
    }

    document.addEventListener("click", startMusicOnce);

    // 👉 nút bật tắt
    const musicBtn = document.getElementById("musicBtn");

    if (musicBtn) {
        musicBtn.innerHTML = "🔊";

        musicBtn.onclick = function () {
            if (musicOn) {
                bgMusic.pause();
                musicBtn.innerHTML = "🔇";
            } else {
                bgMusic.play().catch(() => {});
                musicBtn.innerHTML = "🔊";
            }
            musicOn = !musicOn;
        };
    }
}

// ================= RANDOM COLOR =================
function randomColor() {
    const colors = ["#ff4d4d", "#4dff88", "#4da6ff", "#ffd24d", "#ff66cc"];
    return colors[Math.floor(Math.random() * colors.length)];
}
// ================= RENDER TRASH =================
function renderTrash(level) {
    const items = LEVELS[level].trash;

    const rows = ["luong1","luong2","luong3"];
    rows.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = "";
    });

    const groups = [items.slice(0,3), items.slice(3,6), items.slice(6,9)];

    groups.forEach((group, i) => {
        const container = document.getElementById(rows[i]);

        group.forEach(item => {
            const img = document.createElement("img");
            img.src = item.src;
            img.id = item.id;
            img.className = "trash";
            img.draggable = true;
            img.dataset.type = item.type;

            img.style.width = "90px";
            img.style.cursor = "grab";

            img.ondragstart = dragStart;

            // 🔊 THÊM DÒNG NÀY
            img.onclick = function () {
                playTrashSound(item.id);
            };

            container.appendChild(img);
        });
    });
}

// ================= BIN =================
function bindBins() {
    document.querySelectorAll(".graphic").forEach(bin => {
        bin.ondragover = e => e.preventDefault();
        bin.ondrop = e => dropHandler(e, bin);

        // 🔊 THÊM DÒNG NÀY
        bin.onclick = function () {
            playBinSound(bin.dataset.accept);
        };
    });
}

// ================= LEVEL =================
function playTrashSound(trashId) {
    const map = {
        r1: "snd-tuirac",
        r2: "snd-giaybao",
        r3: "snd-cachua",
        r4: "snd-kimtiem",
        r5: "snd-chailo",
        r6: "snd-vienpin",
        r7: "snd-rauxakac",
        r8: "snd-lon",
        r9: "snd-caidia"
    };

    const soundId = map[trashId];
    if (soundId) playSound(soundId);
}
function playBinSound(type) {
    const map = {
        recycle: "snd-thungrachtaiche",
        organic: "snd-thungrachuuco",
        hazard: "snd-thungracnguyhia",
        other: "snd-thungrackhac"
    };

    const soundId = map[type];
    console.log("CLICK BIN:", type, soundId); // 👈 thêm dòng này

    if (soundId) playSound(soundId);
}
function loadLevel(lv) {
    currentLevel = lv;

    document.body.style.backgroundImage = `url('${LEVELS[lv].bg}')`;

    renderTrash(lv);
    bindBins();

    document.getElementById("nextLevelBtn").style.display = "none";
}

// ================= WIN =================
function checkWin() {
    const left = [...document.querySelectorAll(".trash")]
        .filter(t => t.style.visibility !== "hidden");

    if (left.length === 0) {
        goNextLevel(); // 👉 gọi popup custom
    }
}

// ================= RESET =================
function restartGame() {
    loadLevel(0);
}
function askLoginPopup() {
    const box = document.getElementById('nextLevelBtn');

    document.getElementById('lvTitle').textContent = "Yêu cầu đăng nhập";
    document.getElementById('lvSub').textContent   = "Bạn cần đăng nhập để chơi Level 2";

    const yesBtn = document.getElementById('lvActionBtn');
    yesBtn.textContent = "Đăng nhập";

    let noBtn = document.getElementById('noBtn');
    if (!noBtn) {
        noBtn = document.createElement("button");
        noBtn.id = "noBtn";
        noBtn.className = "lv-btn";
        box.appendChild(noBtn);
    }

    noBtn.textContent = "Không";

    // Có → login
    yesBtn.onclick = function () {
        window.location.href = "/accounts/login/";
    };

    // Không → reset
    noBtn.onclick = function () {
        restartGame();
    };
}
// ================= LOGIN BLOCK =================
function requireLoginFeature(e) {
    if (e) e.preventDefault();

    const box = document.getElementById('nextLevelBtn');

    document.getElementById('lvTitle').textContent = "Yêu cầu đăng nhập";
    document.getElementById('lvSub').textContent   = "Bạn cần đăng nhập để sử dụng tính năng này";

    const yesBtn = document.getElementById('lvActionBtn');
    yesBtn.textContent = "Đăng nhập";

    // Xóa nút cũ nếu có
    let oldNo = document.getElementById('noBtn');
    if (oldNo) oldNo.remove();

    // Tạo nút Không
    const noBtn = document.createElement("button");
    noBtn.id = "noBtn";
    noBtn.className = "lv-btn";
    noBtn.textContent = "Không";

    // 👉 CLICK ĐĂNG NHẬP
    yesBtn.onclick = function () {
        window.location.href = "/accounts/login/";
    };

    // 👉 CLICK KHÔNG → đóng popup
    noBtn.onclick = function () {
        box.style.display = "none";
    };

    box.appendChild(noBtn);
    box.style.display = "flex";

    return false;
}
function goNextLevel() {
    const box = document.getElementById('nextLevelBtn');

    // Title + content
    document.getElementById('lvTitle').textContent = "Chơi tiếp?";
    document.getElementById('lvSub').textContent   = "Bạn có muốn sang Level 2 không?";

    const yesBtn = document.getElementById('lvActionBtn');
    yesBtn.textContent = "Có";

    // Xóa nút No cũ nếu có
    let noBtn = document.getElementById('noBtn');
    if (noBtn) noBtn.remove();

    // Tạo nút Không
    noBtn = document.createElement("button");
    noBtn.id = "noBtn";
    noBtn.className = "lv-btn";
    noBtn.textContent = "Không";

    // ===== CLICK CÓ =====
    yesBtn.onclick = function () {
        askLoginPopup();
    };

    // ===== CLICK KHÔNG =====
    noBtn.onclick = function () {
        restartGame();
    };

    box.appendChild(noBtn);
    box.style.display = "flex";
}
// ================= INIT =================
window.onload = () => {
    coins = parseInt(localStorage.getItem("coins")) || 0;
    updateCoinDisplay();

    loadLevel(0);
     initMusic();

};

