const products = [
  { id: 1, name: "Tai nghe chống ồn Studio Pro", category: "electronics", categoryLabel: "Đồ điện tử", price: 179.99, original: 239.99, discount: 25, tag: "-25%", rating: 4.5, reviews: 142, image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=500&q=85" },
  { id: 2, name: "Đồng hồ thông minh Active Max", category: "electronics", categoryLabel: "Đồ điện tử", price: 129.00, original: 159.00, discount: 19, tag: "MỚI", rating: 4.5, reviews: 89, hot: true, image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=500&q=85" },
  { id: 3, name: "Laptop siêu mỏng Pro 14 inch", category: "electronics", categoryLabel: "Đồ điện tử", price: 899.50, original: 1050.00, discount: 14, tag: "-15%", rating: 4.5, reviews: 215, image: "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?auto=format&fit=crop&w=500&q=85" },
  { id: 4, name: "Balo thời trang Urban Carry", category: "fashion", categoryLabel: "Thời trang", price: 89.99, original: 129.99, discount: 31, tag: "-30%", rating: 4.5, reviews: 64, image: "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=500&q=85" },
  { id: 5, name: "Giày thể thao Retro Runner", category: "fashion", categoryLabel: "Thời trang", price: 74.50, original: 99.00, discount: 25, tag: "-25%", rating: 4.5, reviews: 118, image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=500&q=85" },
  { id: 6, name: "Áo khoác Linen mùa hè", category: "fashion", categoryLabel: "Thời trang", price: 68.00, original: 85.00, discount: 20, tag: "-20%", rating: 4.5, reviews: 76, image: "https://images.unsplash.com/photo-1551028719-00167b16eac5?auto=format&fit=crop&w=500&q=85" },
  { id: 7, name: "Kính mát Polarized Classic", category: "accessories", categoryLabel: "Phụ kiện", price: 49.90, original: 70.00, discount: 29, tag: "-29%", rating: 4.5, reviews: 203, image: "https://images.unsplash.com/photo-1511499767150-a48a237f0083?auto=format&fit=crop&w=500&q=85" },
  { id: 8, name: "Bình giữ nhiệt Luxe 750ml", category: "accessories", categoryLabel: "Phụ kiện", price: 32.50, original: 45.00, discount: 28, tag: "-28%", rating: 4.5, reviews: 97, image: "https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=500&q=85" }
];

const grid = document.getElementById("productGrid");
const filters = document.getElementById("filters");
const sortSelect = document.getElementById("sortSelect");
const cartCount = document.getElementById("cartCount");
const toast = document.getElementById("toast");
const toastText = document.getElementById("toastText");
let activeFilter = "all";
let cartItems = 0;
let toastTimer;

function formatPrice(value) {
  return `$${value.toFixed(2)}`;
}

function stars() {
  return "<span aria-label=\"Đánh giá 4.5 sao\">★★★★★</span>";
}

function renderProducts() {
  let shown = activeFilter === "all"
    ? [...products]
    : products.filter(product => product.category === activeFilter);

  if (sortSelect.value === "price-low") {
    shown.sort((a, b) => a.price - b.price);
  } else if (sortSelect.value === "price-high") {
    shown.sort((a, b) => b.price - a.price);
  }

  if (!shown.length) {
    grid.innerHTML = '<div class="empty-state">Không có sản phẩm phù hợp.</div>';
    return;
  }

  grid.innerHTML = shown.map(product => `
    <article class="product-card">
      <div class="image-wrap">
        <span class="discount-tag${product.hot ? " hot" : ""}">${product.tag}</span>
        <img class="product-image" src="${product.image}" alt="${product.name}" loading="lazy">
      </div>
      <div class="card-body">
        <div class="category">${product.categoryLabel}</div>
        <h2 class="product-name">${product.name}</h2>
        <div class="rating">${stars()} <span class="score">4.5</span> <span class="reviews">(${product.reviews} đánh giá)</span></div>
        <div class="price-row">
          <span class="sale-price">${formatPrice(product.price)}</span>
          <span class="original-price">${formatPrice(product.original)}</span>
        </div>
        <button class="add-button" type="button" data-id="${product.id}">Thêm vào giỏ hàng</button>
      </div>
    </article>
  `).join("");
}

filters.addEventListener("click", event => {
  const button = event.target.closest(".filter");
  if (!button) return;
  filters.querySelectorAll(".filter").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  activeFilter = button.dataset.filter;
  renderProducts();
});

sortSelect.addEventListener("change", renderProducts);

grid.addEventListener("click", event => {
  const button = event.target.closest(".add-button");
  if (!button) return;

  cartItems += 1;
  cartCount.textContent = cartItems;
  cartCount.classList.remove("bump");
  void cartCount.offsetWidth;
  cartCount.classList.add("bump");
  setTimeout(() => cartCount.classList.remove("bump"), 260);

  const product = products.find(item => item.id === Number(button.dataset.id));
  button.textContent = "Đã thêm ✓";
  button.classList.add("added");
  setTimeout(() => {
    button.textContent = "Thêm vào giỏ hàng";
    button.classList.remove("added");
  }, 900);

  toastText.textContent = `Đã thêm ${product.name} vào giỏ hàng`;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 1800);
});

renderProducts();
