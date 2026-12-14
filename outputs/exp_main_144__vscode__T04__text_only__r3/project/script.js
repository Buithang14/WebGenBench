const products = [
  {
    id: 1,
    name: "Tai nghe không dây",
    category: "electronics",
    categoryLabel: "Đồ điện tử",
    price: 1290000,
    original: 1590000,
    discount: "-18%",
    image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 2,
    name: "Áo len cổ tròn",
    category: "fashion",
    categoryLabel: "Thời trang",
    price: 650000,
    original: 820000,
    discount: "-20%",
    image: "https://images.unsplash.com/photo-1434389677669-e08b4cac3105?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 3,
    name: "Đồng hồ tối giản",
    category: "accessories",
    categoryLabel: "Phụ kiện",
    price: 890000,
    original: 1150000,
    discount: "-22%",
    image: "https://images.unsplash.com/photo-1524805444758-089113d48a6d?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 4,
    name: "Loa di động",
    category: "electronics",
    categoryLabel: "Đồ điện tử",
    price: 990000,
    original: 1250000,
    discount: "-21%",
    image: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 5,
    name: "Túi da thủ công",
    category: "fashion",
    categoryLabel: "Thời trang",
    price: 1450000,
    original: 1800000,
    discount: "-19%",
    image: "https://images.unsplash.com/photo-1584917865442-de89df76afd3?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 6,
    name: "Kính mắt dáng vuông",
    category: "accessories",
    categoryLabel: "Phụ kiện",
    price: 480000,
    original: 600000,
    discount: "-20%",
    image: "https://images.unsplash.com/photo-1511499767150-a48a237f0083?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 7,
    name: "Máy ảnh lấy liền",
    category: "electronics",
    categoryLabel: "Đồ điện tử",
    price: 2190000,
    original: 2490000,
    discount: "-12%",
    image: "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 8,
    name: "Giày sneaker tối giản",
    category: "fashion",
    categoryLabel: "Thời trang",
    price: 1100000,
    original: 1380000,
    discount: "-20%",
    image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 9,
    name: "Khăn lụa art deco",
    category: "accessories",
    categoryLabel: "Phụ kiện",
    price: 390000,
    original: 520000,
    discount: "-25%",
    image: "https://images.unsplash.com/photo-1601924994987-69e26d50dc26?auto=format&fit=crop&w=900&q=85"
  }
];

const grid = document.getElementById("productGrid");
const cartCount = document.getElementById("cartCount");
const sortSelect = document.getElementById("sortSelect");
const toast = document.getElementById("toast");
const toastText = document.getElementById("toastText");
let activeCategory = "all";
let cartItems = 0;
let toastTimer;

const formatPrice = (value) => new Intl.NumberFormat("vi-VN").format(value) + "₫";

function renderProducts() {
  let visible = activeCategory === "all"
    ? [...products]
    : products.filter(product => product.category === activeCategory);

  const sort = sortSelect.value;
  if (sort === "price-asc") visible.sort((a, b) => a.price - b.price);
  if (sort === "price-desc") visible.sort((a, b) => b.price - a.price);

  grid.innerHTML = visible.map(product => `
    <article class="product-card" data-id="${product.id}">
      <div class="product-image-wrap">
        <img class="product-image" src="${product.image}" alt="${product.name}" loading="lazy">
        <span class="discount-tag">${product.discount}</span>
      </div>
      <p class="product-category">${product.categoryLabel}</p>
      <h2 class="product-name">${product.name}</h2>
      <div class="rating-row" aria-label="Đánh giá 4.5 trên 5 sao">
        <span class="stars">★★★★★</span>
        <strong>4.5</strong>
        <span class="rating-count">(128)</span>
      </div>
      <div class="price-row">
        <div class="prices">
          <span class="current-price">${formatPrice(product.price)}</span>
          <span class="original-price">${formatPrice(product.original)}</span>
        </div>
        <button class="add-button" type="button" data-id="${product.id}" aria-label="Thêm ${product.name} vào giỏ hàng">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>
        </button>
      </div>
    </article>
  `).join("");
}

function showToast(productName) {
  toastText.textContent = `Đã thêm ${productName} vào giỏ hàng`;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2200);
}

grid.addEventListener("click", (event) => {
  const button = event.target.closest(".add-button");
  if (!button) return;

  const product = products.find(item => item.id === Number(button.dataset.id));
  cartItems += 1;
  cartCount.textContent = cartItems;
  cartCount.classList.remove("bump");
  void cartCount.offsetWidth;
  cartCount.classList.add("bump");
  setTimeout(() => cartCount.classList.remove("bump"), 220);

  button.classList.add("added");
  button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4 10-10"/></svg>';
  setTimeout(() => {
    button.classList.remove("added");
    button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
  }, 800);

  showToast(product.name);
});

 document.querySelectorAll(".filter-button").forEach(button => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".filter-button").forEach(item => item.classList.remove("active"));
    button.classList.add("active");
    activeCategory = button.dataset.category;
    renderProducts();
  });
});

sortSelect.addEventListener("change", renderProducts);
renderProducts();
