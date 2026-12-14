const products = [
  {
    id: 1,
    name: "Tai nghe không dây A7",
    category: "electronics",
    categoryLabel: "Đồ điện tử",
    price: 1290000,
    originalPrice: 1590000,
    discount: "-20%",
    rating: 4.8,
    image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 2,
    name: "Áo len kết dệt mềm",
    category: "fashion",
    categoryLabel: "Thời trang",
    price: 890000,
    originalPrice: 1150000,
    discount: "-23%",
    rating: 4.7,
    image: "https://images.unsplash.com/photo-1434389677669-e08b4cac3105?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 3,
    name: "Đồng hồ tối giản Lunar",
    category: "accessories",
    categoryLabel: "Phụ kiện",
    price: 2450000,
    originalPrice: 2800000,
    discount: "-12%",
    rating: 4.9,
    image: "https://images.unsplash.com/photo-1524805444758-089113d48a6d?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 4,
    name: "Máy ảnh du lịch Mini",
    category: "electronics",
    categoryLabel: "Đồ điện tử",
    price: 3200000,
    originalPrice: 3850000,
    discount: "-17%",
    rating: 4.6,
    image: "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 5,
    name: "Kính mát gọng vàng",
    category: "accessories",
    categoryLabel: "Phụ kiện",
    price: 650000,
    originalPrice: 790000,
    discount: "-18%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1511499767150-a48a237f0083?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 6,
    name: "Túi da nắp thuôn",
    category: "fashion",
    categoryLabel: "Thời trang",
    price: 1750000,
    originalPrice: 2100000,
    discount: "-16%",
    rating: 4.8,
    image: "https://images.unsplash.com/photo-1584917865442-de89df76afd3?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 7,
    name: "Loa gốm Studio",
    category: "electronics",
    categoryLabel: "Đồ điện tử",
    price: 980000,
    originalPrice: 1200000,
    discount: "-18%",
    rating: 4.5,
    image: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=900&q=85"
  },
  {
    id: 8,
    name: "Giày sneaker trắng",
    category: "fashion",
    categoryLabel: "Thời trang",
    price: 1450000,
    originalPrice: 1800000,
    discount: "-19%",
    rating: 4.7,
    image: "https://images.unsplash.com/photo-1549298916-b41d501d3772?auto=format&fit=crop&w=900&q=85"
  }
];

const grid = document.getElementById("product-grid");
const filterButtons = document.querySelectorAll(".filter-button");
const sortSelect = document.getElementById("sort-select");
const cartCount = document.querySelector(".cart-count");
const cartButton = document.querySelector(".cart-button");
const toast = document.getElementById("toast");
const toastText = document.getElementById("toast-text");

let activeCategory = "all";
let cartItems = 0;
let toastTimer;

const formatPrice = (price) => new Intl.NumberFormat("vi-VN").format(price) + "₫";

function renderProducts() {
  let visible = activeCategory === "all"
    ? [...products]
    : products.filter((product) => product.category === activeCategory);

  if (sortSelect.value === "low") visible.sort((a, b) => a.price - b.price);
  if (sortSelect.value === "high") visible.sort((a, b) => b.price - a.price);

  grid.innerHTML = visible.map((product) => `
    <article class="product-card" data-category="${product.category}">
      <div class="product-image-wrap">
        <img src="${product.image}" alt="${product.name}" loading="lazy">
        <span class="discount-tag">${product.discount}</span>
      </div>
      <div class="product-details">
        <div class="product-meta">
          <span class="category-label">${product.categoryLabel}</span>
          <span class="rating"><span>★</span> ${product.rating.toFixed(1)}</span>
        </div>
        <h2 class="product-name">${product.name}</h2>
        <div class="price-row">
          <span class="sale-price">${formatPrice(product.price)}</span>
          <span class="original-price">${formatPrice(product.originalPrice)}</span>
        </div>
        <button class="add-button" type="button" data-id="${product.id}">Thêm vào giỏ hàng</button>
      </div>
    </article>
  `).join("");

  bindAddButtons();
}

function bindAddButtons() {
  document.querySelectorAll(".add-button").forEach((button) => {
    button.addEventListener("click", () => {
      const product = products.find((item) => item.id === Number(button.dataset.id));
      cartItems += 1;
      cartCount.textContent = cartItems;
      cartButton.setAttribute("aria-label", `Giỏ hàng, ${cartItems} sản phẩm`);

      cartCount.classList.remove("bump");
      void cartCount.offsetWidth;
      cartCount.classList.add("bump");

      button.classList.add("added");
      button.textContent = "Đã thêm ✓";
      setTimeout(() => {
        button.classList.remove("added");
        button.textContent = "Thêm vào giỏ hàng";
      }, 850);

      toastText.textContent = `Đã thêm “${product.name}”`;
      toast.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toast.classList.remove("show"), 2400);
    });
  });
}

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    filterButtons.forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    activeCategory = button.dataset.category;
    renderProducts();
  });
});

sortSelect.addEventListener("change", renderProducts);
renderProducts();
