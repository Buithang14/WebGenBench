const products = [
  { id: 1, name: "Tai nghe chống ồn không dây Pro", category: "electronics", categoryLabel: "Đồ điện tử", price: 179.99, oldPrice: 239.99, rating: 4.5, reviews: 142, tag: "-25%", icon: "🎧" },
  { id: 2, name: "Đồng hồ thể thao theo dõi sức khỏe", category: "fashion", categoryLabel: "Thời trang", price: 129.00, oldPrice: 159.00, rating: 4.5, reviews: 89, tag: "MỚI", icon: "⌚" },
  { id: 3, name: "Laptop siêu mỏng với chân đế Hub", category: "electronics", categoryLabel: "Đồ điện tử", price: 59.50, oldPrice: 70.00, rating: 4.5, reviews: 215, tag: "-15%", icon: "💻" },
  { id: 4, name: "Bàn phím cơ RGB bàn phím chơi game", category: "accessories", categoryLabel: "Phụ kiện", price: 89.99, oldPrice: 129.99, rating: 4.5, reviews: 64, tag: "-30%", icon: "⌨️" },
  { id: 5, name: "Loa Bluetooth du lịch siêu gọn", category: "electronics", categoryLabel: "Đồ điện tử", price: 49.99, oldPrice: 69.99, rating: 4.5, reviews: 118, tag: "-20%", icon: "🔊" },
  { id: 6, name: "Áo khoác thời trang chống nước", category: "fashion", categoryLabel: "Thời trang", price: 74.50, oldPrice: 99.00, rating: 4.5, reviews: 76, tag: "-25%", icon: "🧥" },
  { id: 7, name: "Balo công nghệ chống thấm", category: "accessories", categoryLabel: "Phụ kiện", price: 39.99, oldPrice: 55.00, rating: 4.5, reviews: 93, tag: "-20%", icon: "🎒" },
  { id: 8, name: "Chuột không dây độ chính xác cao", category: "accessories", categoryLabel: "Phụ kiện", price: 34.99, oldPrice: 49.99, rating: 4.5, reviews: 151, tag: "-30%", icon: "🖱️" }
];

let cartCount = 0;
let activeCategory = "all";

const grid = document.getElementById("productGrid");
const countElement = document.getElementById("cartCount");
const cartButton = document.getElementById("cartButton");
const toast = document.getElementById("toast");
const sortSelect = document.getElementById("sortSelect");

function formatPrice(value) {
  return `$${value.toFixed(2)}`;
}

function renderProducts() {
  let visible = activeCategory === "all"
    ? [...products]
    : products.filter(product => product.category === activeCategory);

  if (sortSelect.value === "price-asc") visible.sort((a, b) => a.price - b.price);
  if (sortSelect.value === "price-desc") visible.sort((a, b) => b.price - a.price);

  grid.innerHTML = visible.map(product => `
    <article class="product-card">
      <span class="tag ${product.tag === "MỚI" ? "new" : ""}">${product.tag}</span>
      <div class="product-image" aria-label="${product.name}">${product.icon}</div>
      <div class="category">${product.categoryLabel}</div>
      <h2 class="product-name">${product.name}</h2>
      <div class="rating" aria-label="Đánh giá ${product.rating} trên 5 sao">
        <span class="star">★ ★ ★ ★ ★</span>
        <span>(${product.reviews} đánh giá)</span>
      </div>
      <div class="price-row">
        <strong class="price">${formatPrice(product.price)}</strong>
        <span class="old-price">${formatPrice(product.oldPrice)}</span>
      </div>
      <button class="add-button" type="button" data-id="${product.id}">Thêm vào giỏ hàng</button>
    </article>
  `).join("");
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 1500);
}

document.getElementById("filters").addEventListener("click", event => {
  const button = event.target.closest(".filter");
  if (!button) return;
  document.querySelectorAll(".filter").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  activeCategory = button.dataset.category;
  renderProducts();
});

sortSelect.addEventListener("change", renderProducts);

grid.addEventListener("click", event => {
  const button = event.target.closest(".add-button");
  if (!button) return;

  cartCount += 1;
  countElement.textContent = cartCount;
  cartButton.classList.remove("bump");
  void cartButton.offsetWidth;
  cartButton.classList.add("bump");

  button.classList.add("added");
  button.textContent = "Đã thêm ✓";
  showToast("Đã thêm vào giỏ hàng!");

  setTimeout(() => {
    button.classList.remove("added");
    button.textContent = "Thêm vào giỏ hàng";
  }, 900);
});

renderProducts();
