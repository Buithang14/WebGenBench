const products = [
  { id: 1, category: 'electronics', categoryLabel: 'Đồ điện tử', name: 'Tai nghe chống ồn không dây Pro', art: '🎧', price: 179.99, original: 239.99, rating: 4.5, reviews: 142, badge: '-25% OFF' },
  { id: 2, category: 'electronics', categoryLabel: 'Thời trang', name: 'Đồng hồ thông minh theo dõi sức khỏe', art: '⌚', price: 129.00, original: 159.00, rating: 4.5, reviews: 189, badge: 'HOT NEW', hot: true },
  { id: 3, category: 'electronics', categoryLabel: 'Đồ điện tử', name: 'Giá đỡ laptop siêu mỏng bằng nhôm', art: '💻', price: 59.50, original: 70.00, rating: 4.5, reviews: 215, badge: '-15% OFF' },
  { id: 4, category: 'accessories', categoryLabel: 'Phụ kiện', name: 'Bàn phím cơ RGB (Nâu gõ cơ)', art: '⌨️', price: 89.99, original: 129.99, rating: 4.5, reviews: 64, badge: '-30% OFF' },
  { id: 5, category: 'electronics', categoryLabel: 'Đồ điện tử', name: 'Loa Bluetooth âm thanh vòm', art: '🔊', price: 69.90, original: 99.90, rating: 4.5, reviews: 98, badge: '-30% OFF' },
  { id: 6, category: 'fashion', categoryLabel: 'Thời trang', name: 'Ba lô thời trang chống nước', art: '🎒', price: 49.50, original: 79.00, rating: 4.5, reviews: 76, badge: '-37% OFF' },
  { id: 7, category: 'accessories', categoryLabel: 'Phụ kiện', name: 'Chuột không dây siêu nhẹ', art: '🖱️', price: 39.99, original: 54.99, rating: 4.5, reviews: 121, badge: '-27% OFF' },
  { id: 8, category: 'fashion', categoryLabel: 'Thời trang', name: 'Áo khoác gió năng động', art: '🧥', price: 74.00, original: 110.00, rating: 4.5, reviews: 53, badge: '-33% OFF' }
];

let cartCount = 3;
let currentCategory = 'all';
const grid = document.getElementById('productGrid');
const cartCountElement = document.getElementById('cartCount');
const cartButton = document.getElementById('cartButton');

function formatPrice(value) {
  return `$${value.toFixed(2)}`;
}

function renderProducts(items) {
  grid.innerHTML = items.map(product => `
    <article class="card" data-category="${product.category}">
      <div class="product-image">
        <span class="badge ${product.hot ? 'hot' : ''}">${product.badge}</span>
        <span class="product-art" role="img" aria-label="${product.name}">${product.art}</span>
      </div>
      <div class="product-info">
        <span class="category">${product.categoryLabel}</span>
        <h2 class="product-name">${product.name}</h2>
        <div class="rating" aria-label="${product.rating} trên 5 sao">
          ★★★★★ <span class="reviews">(${product.reviews} đánh giá)</span>
        </div>
        <div class="prices">
          <span class="sale-price">${formatPrice(product.price)}</span>
          <span class="original-price">${formatPrice(product.original)}</span>
        </div>
        <button class="add-button" type="button" data-id="${product.id}">Thêm vào giỏ hàng</button>
      </div>
    </article>
  `).join('');
}

function getVisibleProducts() {
  let visible = currentCategory === 'all'
    ? [...products]
    : products.filter(product => product.category === currentCategory);

  const sort = document.getElementById('sortSelect').value;
  if (sort === 'low') visible.sort((a, b) => a.price - b.price);
  if (sort === 'high') visible.sort((a, b) => b.price - a.price);
  return visible;
}

renderProducts(getVisibleProducts());

document.querySelector('.filters').addEventListener('click', event => {
  const button = event.target.closest('.filter');
  if (!button) return;
  document.querySelectorAll('.filter').forEach(item => item.classList.remove('active'));
  button.classList.add('active');
  currentCategory = button.dataset.category;
  renderProducts(getVisibleProducts());
});

document.getElementById('sortSelect').addEventListener('change', () => {
  renderProducts(getVisibleProducts());
});

grid.addEventListener('click', event => {
  const button = event.target.closest('.add-button');
  if (!button) return;

  cartCount += 1;
  cartCountElement.textContent = cartCount;
  cartButton.classList.remove('bump');
  void cartButton.offsetWidth;
  cartButton.classList.add('bump');

  button.classList.add('success');
  button.textContent = '✓ Đã thêm';
  setTimeout(() => {
    button.classList.remove('success');
    button.textContent = 'Thêm vào giỏ hàng';
  }, 900);
});
