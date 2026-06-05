function normalizeStoreLanguage(value) {
  const lang = String(value || "").toLowerCase();

  if (lang === "en" || lang === "english") {
    return "en";
  }

  return "vi";
}

function getStoreLanguage() {
  if (window.getAppLanguage) {
    return normalizeStoreLanguage(window.getAppLanguage());
  }

  const savedLang =
    localStorage.getItem("appLanguage") ||
    localStorage.getItem("language") ||
    localStorage.getItem("lang") ||
    localStorage.getItem("selectedLanguage");

  return normalizeStoreLanguage(savedLang);
}

const STORE_TEXT = {
  vi: {
    buy_success: "Mua thành công!",
    not_enough_money: "Không đủ xu ❌",
    used_pet: "Đã dùng thú cưng trong 1 phút!",
    buy_more: "Hãy mua thêm!",
    load_error: "Lỗi tải dữ liệu cửa hàng!",
    server_error: "Lỗi server!",
    coin: "xu",

    chicken_food: "Thức ăn cho gà",
    cow_food: "Thức ăn cho bò",
    fertilizer: "Phân bón",
    seed: "Hạt giống",
    water: "Nước",

    brown_dog: "Chó nâu",
    gray_cat: "Mèo xám",
    orange_cat: "Mèo cam",
    white_dog: "Chó trắng",
    yellow_dog: "Chó vàng"
  },

  en: {
    buy_success: "Purchased successfully!",
    not_enough_money: "Not enough coins ❌",
    used_pet: "Pet used for 1 minute!",
    buy_more: "Buy more!",
    load_error: "Failed to load store data!",
    server_error: "Server error!",
    coin: "coins",

    chicken_food: "Chicken food",
    cow_food: "Cow food",
    fertilizer: "Fertilizer",
    seed: "Seed",
    water: "Water",

    brown_dog: "Brown dog",
    gray_cat: "Gray cat",
    orange_cat: "Orange cat",
    white_dog: "White dog",
    yellow_dog: "Yellow dog"
  }
};

function storeText(key) {
  const lang = getStoreLanguage();
  return STORE_TEXT[lang]?.[key] || STORE_TEXT.vi[key] || key;
}

function getItemName(item) {
  if (!item) return "";

  const lang = getStoreLanguage();

  if (lang === "en") {
    return item.name_en || item.name_vi || item.name || "";
  }

  return item.name_vi || item.name_en || item.name || "";
}

function showNotify(msg, type = "success") {
  const notify = document.getElementById("notify");
  if (!notify) return;

  notify.innerText = msg;

  notify.className = "notify";
  notify.classList.add(type);
  notify.classList.add("show");

  setTimeout(() => {
    notify.classList.remove("show");
  }, 2000);
}

function showNotifyKey(key, type = "success") {
  showNotify(storeText(key), type);
}

function getCookie(name) {
  let cookieValue = null;

  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");

    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();

      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }

  return cookieValue;
}

function playErrorEffect(slot, coinCounter) {
  if (slot) {
    slot.classList.add("shake");

    setTimeout(() => {
      slot.classList.remove("shake");
    }, 300);
  }

  if (coinCounter) {
    coinCounter.classList.add("coin-error");

    setTimeout(() => {
      coinCounter.classList.remove("coin-error");
    }, 1000);
  }
}

document.addEventListener("DOMContentLoaded", function () {
  const coinCounter = document.getElementById("coinCounter");
  const productSlots = document.getElementById("productSlots");
  const petSlots = document.getElementById("petSlots");
  const productInventory = document.getElementById("productInventory");
  const petInventory = document.getElementById("petInventory");

  fetch("/accounts/player-data/")
    .then(res => res.json())
    .then(data => {
      if (coinCounter) {
        coinCounter.innerHTML = data.coin + " 💰";
      }
    })
    .catch(() => {
      showNotifyKey("load_error", "error");
    });

  const products = [
    {
      img: "/static/img/shopimg/chicken_food-removebg-preview.png",
      price: 20,
      name_vi: storeText("chicken_food"),
      name_en: STORE_TEXT.en.chicken_food
    },
    {
      img: "/static/img/shopimg/cow-removebg-preview.png",
      price: 25,
      name_vi: storeText("cow_food"),
      name_en: STORE_TEXT.en.cow_food
    },
    {
      img: "/static/img/shopimg/phanbon-removebg-preview.png",
      price: 15,
      name_vi: storeText("fertilizer"),
      name_en: STORE_TEXT.en.fertilizer
    },
    {
      img: "/static/img/shopimg/seed-removebg-preview.png",
      price: 18,
      name_vi: storeText("seed"),
      name_en: STORE_TEXT.en.seed
    },
    {
      img: "/static/img/shopimg/water-removebg-preview.png",
      price: 30,
      name_vi: storeText("water"),
      name_en: STORE_TEXT.en.water
    }
  ];

  const pets = [
    {
      img: "/static/img/shopimg/dog_nau-removebg-preview.png",
      price: 200,
      name_vi: storeText("brown_dog"),
      name_en: STORE_TEXT.en.brown_dog
    },
    {
      img: "/static/img/shopimg/meo_xam-removebg-preview.png",
      price: 180,
      name_vi: storeText("gray_cat"),
      name_en: STORE_TEXT.en.gray_cat
    },
    {
      img: "/static/img/shopimg/orange_cat-removebg-preview.png",
      price: 120,
      name_vi: storeText("orange_cat"),
      name_en: STORE_TEXT.en.orange_cat
    },
    {
      img: "/static/img/shopimg/white_dog-removebg-preview.png",
      price: 250,
      name_vi: storeText("white_dog"),
      name_en: STORE_TEXT.en.white_dog
    },
    {
      img: "/static/img/shopimg/wydog-removebg-preview.png",
      price: 220,
      name_vi: storeText("yellow_dog"),
      name_en: STORE_TEXT.en.yellow_dog
    }
  ];

  let currentProducts = [];
  let currentPets = [];

  function getRandomItems(arr, count) {
    const shuffled = [...arr].sort(() => 0.5 - Math.random());
    return shuffled.slice(0, count);
  }

  function renderSlots(containerId, items, type) {
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = "";

    items.forEach(item => {
      const slot = document.createElement("div");
      slot.className = "slot";
      slot.title = getItemName(item);

      slot.innerHTML = `
        <img src="${item.img}" alt="${getItemName(item)}">
        <div class="price">${item.price} 💰</div>
      `;

      slot.onclick = function () {
        fetch("/buy-item/", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "X-CSRFToken": getCookie("csrftoken")
  },
  body: JSON.stringify({
    img: item.img,
    price: item.price,
    name: getItemName(item),
    type: type
  })
})
  .then(async res => {
    const text = await res.text();

    console.log("BUY ITEM STATUS:", res.status);
    console.log("BUY ITEM RESPONSE:", text);

    if (!res.ok) {
      throw new Error(text);
    }

    return JSON.parse(text);
  })
  .then(data => {
            if (data.success) {
              if (coinCounter) {
                coinCounter.innerHTML = data.coin + " 💰";
              }

              loadInventory();
              showNotifyKey("buy_success", "success");
            } else {
              playErrorEffect(slot, coinCounter);
              showNotifyKey("not_enough_money", "error");
            }
          })
          .catch(() => {
            showNotifyKey("server_error", "error");
          });
      };

      container.appendChild(slot);
    });
  }
function removeZeroPetSlots() {
  if (!petInventory) return;

  petInventory.querySelectorAll(".count").forEach(countDiv => {
    const count = Number(String(countDiv.textContent).trim());
    const slot = countDiv.closest(".inventory-slot") || countDiv.parentElement;

    if (!Number.isFinite(count) || count <= 0) {
      if (slot) {
        slot.remove();
      }
    }
  });
}

function loadInventory() {
  fetch("/inventory/")
    .then(res => res.json())
    .then(data => {
      if (!productInventory || !petInventory) return;

      productInventory.innerHTML = "";
      petInventory.innerHTML = "";

      const mergedItems = {};

      data.items.forEach(item => {
        const count = Number(item.count);

        // Bỏ luôn item lỗi, rỗng, hoặc có số lượng <= 0
        if (!Number.isFinite(count) || count <= 0) return;

        const key = item.type + "|" + item.img;

        if (!mergedItems[key]) {
          mergedItems[key] = {
            ...item,
            count: 0,
            ids: []
          };
        }

        mergedItems[key].count += count;
        mergedItems[key].ids.push(item.id);
      });

      Object.values(mergedItems).forEach(item => {
        if (item.count <= 0) return;

        const slot = document.createElement("div");
        slot.className = "inventory-slot";

        slot.innerHTML = `
          <img
            src="${item.img}"
            data-id="${item.ids[0]}"
            data-ids="${item.ids.join(",")}"
          >
          <div class="count">${item.count}</div>
        `;

        if (item.type === "product") {
          productInventory.appendChild(slot);
        } else {
          petInventory.appendChild(slot);
        }
      });

      removeZeroPetSlots();
    })
    .catch(() => {
      showNotifyKey("load_error", "error");
    });
}
function removeZeroPetSlots() {
  if (!petInventory) return;

  const slots = petInventory.querySelectorAll(".inventory-slot");

  slots.forEach(slot => {
    const countDiv = slot.querySelector(".count");
    const count = Number(countDiv?.textContent || 0);

    if (!Number.isFinite(count) || count <= 0) {
      slot.remove();
    }
  });
}
function usePet(petId, imgSrc, countDiv, img) {
  fetch("/use-pet/", {
    method: "POST",
    headers: {
      "X-CSRFToken": getCookie("csrftoken"),
      "Content-Type": "application/x-www-form-urlencoded"
    },
    body: new URLSearchParams({
      pet_id: petId
    })
  })
    .then(res => res.json())
    .then(data => {
      if (!data.success) {
        showNotifyKey("buy_more", "error");
        loadInventory();
        return;
      }

      const remaining = Number(data.remaining);
      const slot = img.closest(".inventory-slot") || img.parentElement;

      if (!Number.isFinite(remaining) || remaining <= 0) {
        if (slot) {
          slot.remove();
        }
      } else {
        countDiv.textContent = remaining;
      }

      removeZeroPetSlots();

      const expireTime = Date.now() + 60 * 1000;

      localStorage.setItem(`activePet_${USER_ID}`, JSON.stringify({
        src: imgSrc,
        expire: expireTime
      }));

      showNotifyKey("used_pet", "success");

      if (typeof loadActivePet === "function") {
        loadActivePet();
      }

      loadInventory();
    })
    .catch(() => {
      showNotifyKey("server_error", "error");
      loadInventory();
    });
}
if (petInventory) {
  petInventory.addEventListener("click", function (e) {
    if (e.target.tagName !== "IMG") return;

    const img = e.target;
    const petId = img.dataset.id;
    const imgSrc = img.src;
    const countDiv = img.closest(".inventory-slot")?.querySelector(".count") || img.parentElement?.querySelector(".count");
    const currentCount = Number(String(countDiv?.textContent || "0").trim());

    if (!countDiv || !Number.isFinite(currentCount) || currentCount <= 0) {
      const slot = img.closest(".inventory-slot") || img.parentElement;

      if (slot) {
        slot.remove();
      }

      showNotifyKey("buy_more", "error");
      return;
    }

    usePet(petId, imgSrc, countDiv, img);
  });
}

  function renderStoreAgain() {
    renderSlots("productSlots", currentProducts, "product");
    renderSlots("petSlots", currentPets, "pet");
  }

  window.renderStoreAgain = renderStoreAgain;

  window.addEventListener("appLanguageChanged", function () {
    renderStoreAgain();
  });

  window.addEventListener("storage", function () {
    renderStoreAgain();
  });

  let lastLanguage = getStoreLanguage();

  setInterval(function () {
    const currentLanguage = getStoreLanguage();

    if (currentLanguage !== lastLanguage) {
      lastLanguage = currentLanguage;
      renderStoreAgain();
    }
  }, 500);

  currentProducts = getRandomItems(products, 4);
  currentPets = getRandomItems(pets, 4);

  renderStoreAgain();
loadInventory();

setTimeout(removeZeroPetSlots, 300);
setTimeout(removeZeroPetSlots, 800);

if (petInventory) {
  const petObserver = new MutationObserver(function () {
    removeZeroPetSlots();
  });

  petObserver.observe(petInventory, {
    childList: true,
    subtree: true,
    characterData: true
  });
}
});