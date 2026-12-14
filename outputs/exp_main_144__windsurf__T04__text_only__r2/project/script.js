// Product data
const products = [
    {
        id: 1,
        name: 'Tai nghe Bluetooth Pro',
        category: 'electronics',
        image: 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=300&fit=crop',
        discount: '-30%',
        rating: 4.5,
        originalPrice: 1500000,
        discountedPrice: 1050000
    },
    {
        id: 2,
        name: 'Áo khoác Nam Thời trang',
        category: 'fashion',
        image: 'https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=400&h=300&fit=crop',
        discount: '-25%',
        rating: 4.5,
        originalPrice: 890000,
        discountedPrice: 667500
    },
    {
        id: 3,
        name: 'Đồng hồ Thông minh',
        category: 'electronics',
        image: 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=300&fit=crop',
        discount: '-40%',
        rating: 4.5,
        originalPrice: 2500000,
        discountedPrice: 1500000
    },
    {
        id: 4,
        name: 'Túi xách Nữ cao cấp',
        category: 'accessories',
        image: 'https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=400&h=300&fit=crop',
        discount: '-20%',
        rating: 4.5,
        originalPrice: 1200000,
        discountedPrice: 960000
    },
    {
        id: 5,
        name: 'Giày Sneaker Sport',
        category: 'fashion',
        image: 'https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=300&fit=crop',
        discount: '-35%',
        rating: 4.5,
        originalPrice: 1800000,
        discountedPrice: 1170000
    },
    {
        id: 6,
        name: 'Kính râm Mắt mèo',
        category: 'accessories',
        image: 'https://images.unsplash.com/photo-1511499767150-a48a237f0083?w=400&h=300&fit=crop',
        discount: '-15%',
        rating: 4.5,
        originalPrice: 650000,
        discountedPrice: 552500
    },
    {
        id: 7,
        name: 'Laptop Gaming Pro',
        category: 'electronics',
        image: 'https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400&h=300&fit=crop',
        discount: '-20%',
        rating: 4.5,
        originalPrice: 25000000,
        discountedPrice: 20000000
    },
    {
        id: 8,
        name: 'Váy nữ Công sở',
        category: 'fashion',
        image: 'https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400&h=300&fit=crop',
        discount: '-30%',
        rating: 4.5,
        originalPrice: 750000,
        discountedPrice: 525000
    }
];

// State
let cartCount = 0;
let currentCategory = 'all';
let currentSort = 'default';

// DOM Elements
const productGrid = document.getElementById('productGrid');
const cartCountEl = document.getElementById('cartCount');
const filterBtns = document.querySelectorAll('.filter-btn');
const sortSelect = document.getElementById('sortSelect');

// Format price to Vietnamese currency
function formatPrice(price) {
    return new Intl.NumberFormat('vi-VN').format(price) + 'đ';
}

// Generate star rating HTML
function generateStars(rating) {
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 >= 0.5;
    let stars = '';
    
    for (let i = 0; i < fullStars; i++) {
        stars += '★';
    }
    if (hasHalfStar) {
        stars += '½';
    }
    for (let i = fullStars + (hasHalfStar ? 1 : 0); i < 5; i++) {
        stars += '☆';
    }
    
    return stars;
}

// Render product card
function renderProductCard(product) {
    return `
        <div class="product-card" data-category="${product.category}">
            <div class="product-image">
                <img src="${product.image}" alt="${product.name}" loading="lazy">
                <span class="discount-tag">${product.discount}</span>
            </div>
            <div class="product-info">
                <h3 class="product-name">${product.name}</h3>
                <div class="product-rating">
                    <span class="stars">${generateStars(product.rating)}</span>
                    <span class="rating-number">${product.rating}★</span>
                </div>
                <div class="product-price">
                    <span class="original-price">${formatPrice(product.originalPrice)}</span>
                    <span class="discounted-price">${formatPrice(product.discountedPrice)}</span>
                </div>
                <button class="add-to-cart-btn" onclick="addToCart(this)">
                    Thêm vào giỏ hàng
                </button>
            </div>
        </div>
    `;
}

// Render products
function renderProducts(productsToRender) {
    productGrid.innerHTML = productsToRender.map(renderProductCard).join('');
}

// Filter products
function filterProducts() {
    let filtered = products;
    
    if (currentCategory !== 'all') {
        filtered = products.filter(p => p.category === currentCategory);
    }
    
    if (currentSort === 'price-asc') {
        filtered = [...filtered].sort((a, b) => a.discountedPrice - b.discountedPrice);
    } else if (currentSort === 'price-desc') {
        filtered = [...filtered].sort((a, b) => b.discountedPrice - a.discountedPrice);
    }
    
    renderProducts(filtered);
}

// Add to cart
function addToCart(button) {
    cartCount++;
    cartCountEl.textContent = cartCount;
    
    // Animate cart count
    cartCountEl.classList.add('bump');
    setTimeout(() => {
        cartCountEl.classList.remove('bump');
    }, 300);
    
    // Button feedback
    const originalText = button.textContent;
    button.textContent = 'Đã thêm!';
    button.classList.add('added');
    
    setTimeout(() => {
        button.textContent = originalText;
        button.classList.remove('added');
    }, 1500);
}

// Event listeners
filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        // Update active state
        filterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Update current category
        currentCategory = btn.dataset.category;
        
        // Filter products
        filterProducts();
    });
});

sortSelect.addEventListener('change', (e) => {
    currentSort = e.target.value;
    filterProducts();
});

// Initialize
renderProducts(products);
