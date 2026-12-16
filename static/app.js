const CSRF = (window.AURUM && window.AURUM.csrf) || "";

function toast(message, category) {
  const host = document.getElementById("flashes") || document.body;
  const toastEl = document.createElement("div");
  toastEl.classList.add("toast", category || "info");
  toastEl.setAttribute("role", "status");
  toastEl.textContent = message;
  host.appendChild(toastEl);
  requestAnimationFrame(() => toastEl.classList.add("show"));
  setTimeout(() => {
    toastEl.classList.remove("show");
    setTimeout(() => toastEl.remove(), 400);
  }, 3200);
}

async function postJSON(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": CSRF },
    body: JSON.stringify(payload || {}),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }
  return data;
}

function setCartBadge(count) {
  const badge = document.getElementById("cart-badge");
  if (!badge) return;
  badge.textContent = count;
  badge.classList.toggle("bump", true);
  badge.addEventListener("animationend", () => badge.classList.remove("bump"), { once: true });
  if (count === 0) badge.classList.add("empty");
  else badge.classList.remove("empty");
}

async function refreshCartCount() {
  try {
    const response = await fetch("/api/cart/count");
    const data = await response.json();
    setCartBadge(data.count || 0);
  } catch (error) {
    /* badge stays as-is */
  }
}

function initAddToCart() {
  document.querySelectorAll(".btn-add").forEach((button) => {
    button.addEventListener("click", async (event) => {
      event.preventDefault();
      button.disabled = true;
      const label = button.textContent;
      button.textContent = "Adding…";
      try {
        const data = await postJSON("/api/cart/add", {
          item_id: Number(button.dataset.itemId),
          qty: 1,
        });
        setCartBadge(data.count);
        toast(`${data.name} added to your cart.`, "success");
        button.textContent = "Added ✓";
        setTimeout(() => {
          button.textContent = label;
          button.disabled = false;
        }, 900);
      } catch (error) {
        toast(error.message, "error");
        button.textContent = label;
        button.disabled = false;
      }
    });
  });
}

function initLogout() {
  const link = document.getElementById("logout-link");
  const form = document.getElementById("logout-form");
  if (link && form) {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      form.submit();
    });
  }
}

function initCartPage() {
  const table = document.querySelector(".cart-table");
  if (!table) return;

  const updateRow = (row, qty) => {
    row.querySelector(".qty-value").textContent = qty;
    const unitPrice = parseFloat(row.querySelector(".cart-info p").textContent) || 0;
    row.querySelector(".line-total").innerHTML = (unitPrice * qty).toFixed(2) + " &euro;";
  };

  const recomputeTotal = () => {
    let total = 0;
    document.querySelectorAll(".cart-row").forEach((row) => {
      if (!row.closest(".cart-table")) return;
      const unitPrice = parseFloat(row.querySelector(".cart-info p").textContent) || 0;
      const qty = parseInt(row.querySelector(".qty-value").textContent, 10) || 0;
      total += unitPrice * qty;
    });
    const grand = document.querySelector(".grand-total");
    if (grand) grand.innerHTML = total.toFixed(2) + " &euro;";
  };

  table.querySelectorAll(".qty-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const row = button.closest(".cart-row");
      const itemId = Number(row.dataset.itemId);
      const current = parseInt(row.querySelector(".qty-value").textContent, 10) || 0;
      const qty = Math.max(0, current + Number(button.dataset.delta));
      try {
        const data = await postJSON("/api/cart/update", { item_id: itemId, qty });
        setCartBadge(data.count);
        if (qty === 0) {
          row.remove();
          toast("Removed from your cart.", "info");
        } else {
          updateRow(row, qty);
        }
        recomputeTotal();
        if (!table.querySelector(".cart-row")) window.location.reload();
      } catch (error) {
        toast(error.message, "error");
      }
    });
  });

  table.querySelectorAll(".cart-remove").forEach((button) => {
    button.addEventListener("click", async () => {
      const row = button.closest(".cart-row");
      const itemId = Number(button.dataset.itemId);
      try {
        const data = await postJSON("/api/cart/remove", { item_id: itemId });
        setCartBadge(data.count);
        row.remove();
        toast("Removed from your cart.", "info");
        recomputeTotal();
        if (!table.querySelector(".cart-row")) window.location.reload();
      } catch (error) {
        toast(error.message, "error");
      }
    });
  });
}

function initMenu() {
  const filterButtons = document.querySelectorAll(".filter");
  const searchInput = document.querySelector(".menu-search");
  const sections = document.querySelectorAll(".menu-section");
  const emptyNote = document.querySelector(".menu-empty");
  if (!sections.length) return;

  let activeFilter = "all";
  let query = "";

  const apply = () => {
    let anyVisible = false;
    sections.forEach((section) => {
      const category = section.dataset.category;
      let sectionVisible = activeFilter === "all" || activeFilter === category;
      let sectionHasItems = false;
      section.querySelectorAll(".menu-item").forEach((card) => {
        const matches = sectionVisible && card.dataset.name.includes(query);
        card.hidden = !matches;
        if (matches) {
          sectionHasItems = true;
          anyVisible = true;
        }
      });
      section.hidden = !sectionHasItems;
    });
    if (emptyNote) emptyNote.hidden = anyVisible;
  };

  filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      filterButtons.forEach((b) => b.classList.remove("active"));
      button.classList.add("active");
      activeFilter = button.dataset.filter;
      apply();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      query = searchInput.value.trim().toLowerCase();
      apply();
    });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initAddToCart();
  initLogout();
  initCartPage();
  initMenu();
  document.querySelectorAll(".toast").forEach((toastEl) => {
    requestAnimationFrame(() => toastEl.classList.add("show"));
    setTimeout(() => {
      toastEl.classList.remove("show");
      setTimeout(() => toastEl.remove(), 400);
    }, 3600);
  });
  if (window.AURUM && window.AURUM.signedIn) refreshCartCount();
});
