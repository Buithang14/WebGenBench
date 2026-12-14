const products = [
  {
    id: 1,
    name: "Tai nghe không dây Studio Pro",
    category: "electronics",
    categoryName: "Đồ điện tử",
    price: 2490000,
    originalPrice: 3200000,
    discount: "-22%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 2,
    name: "Áo khoác Linen Essentials",
    category: "fashion",
    categoryName: "Thời trang",
    price: 890000,
    originalPrice: 1150000,
    discount: "-23%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1551028719-00167b16eac5?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 3,
    name: "Đồng hồ thông minh Minimal",
    category: "electronics",
    categoryName: "Đồ điện tử",
    price: 1850000,
    originalPrice: 2300000,
    discount: "-20%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 4,
    name: "Kính mờ Polarized Everyday",
    category: "accessories",
    categoryName: "Phụ kiện",
    price: 650000,
    originalPrice: 850000,
    discount: "-24%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1511499767150-a48a237f0083?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 5,
    name: "Giày sneaker Daily Comfort",
    category: "fashion",
    categoryName: "Thời trang",
    price: 1290000,
    originalPrice: 1700000,
    discount: "-24%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 6,
    name: "Túi xách da Shoulder Bag",
    category: "accessories",
    categoryName: "Phụ kiện",
    price: 1450000,
    originalPrice: 1950000,
    discount: "-26%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=900&q=85"
  }
];

const grid = document.getElementById("productGrid");
const filters = document.getElementById("filters");
const sortSelect = document.getElementById("sortSelect");
const cartCount = document.getElementById("cartCount");
const toast = document.getElementById("toast");
const toastText = document.getElementById("toastText");

let activeCategory = "all";
let cartQuantity = 0;
let toastTimer;

const formatPrice = (price) => new Intl.NumberFormat("vi-VN").format(price) + "đ";

function renderProducts() {
  let visible = activeCategory === "all"
    ? [...products]
    : products.filter((product) => product.category === activeCategory);

  if (sortSelect.value === "low") visible.sort((a, b) => a.price - b.price);
  if (sortSelect.value === "high") visible.sort((a, b) => b.price - a.price);

  grid.innerHTML = visible.map((product) => `
    <article class="product-card" data-id="${product.id}">
      <div class="product-image-wrap">
        <img class="product-image" src="${product.image}" alt="${product.name}" loading="lazy">
        <span class="discount">${product.discount}</span>
      </div>
      <div class="product-info">
        <p class="category">${product.categoryName}</p>
        <h2 class="product-name">${product.name}</h2>
        <div class="rating" aria-label="Đánh giá ${product.rating} trên 5 sao">
          <span class="stars">★★★★½</span>
          <span>${product.rating}★</span>
        </div>
        <div class="price-row">
          <span class="sale-price">${formatPrice(product.price)}</span>
          <span class="original-price">${formatPrice(product.originalPrice)}</span>
        </div>
        <button class="add-button" type="button" data-id="${product.id}">Thêm vào giỏ hàng</button>
      </div>
    </article>
  `).join("");
}

filters.addEventListener("click", (event) => {
  const button = event.target.closest(".filter");
  if (!button) return;

  document.querySelectorAll(".filter").forEach((item) => item.classList.remove("active"));
  button.classList.add("active");
  activeCategory = button.dataset.category;
  renderProducts();
});

sortSelect.addEventListener("change", renderProducts);

grid.addEventListener("click", (event) => {
  const button = event.target.closest(".add-button");
  if (!button) return;

  const product = products.find((item) => item.id === Number(button.dataset.id));
  cartQuantity += 1;
  cartCount.textContent = cartQuantity;
  cartCount.classList.remove("bump");
  void cartCount.offsetWidth;
  cartCount.classList.add("bump");

  button.classList.add("added");
  button.textContent = "Đã thêm ✓";

  toastText.textContent = `Đã thêm ${product.name} vào giỏ hàng`;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2200);

  setTimeout(() => {
    button.classList.remove("added");
    button.textContent = "Thêm vào giỏ hàng";
  }, 1100);
});

renderProducts();
