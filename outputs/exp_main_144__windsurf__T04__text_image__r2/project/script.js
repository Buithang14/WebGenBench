// Product Data
const products = [
    {
        id: 1,
        name: "Tai nghe Bluetooth Noise-Canceling Pro",
        category: "electronics",
        categoryDisplay: "ĐỒ ĐIỆN TỬ",
        image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop",
        discount: "-25%",
        hot: false,
        rating: 4.8,
        reviews: 142,
        originalPrice: 239.99,
        currentPrice: 179.99
    },
    {
        id: 2,
        name: "Đồng hồ thông minh Fitness Tracker Pro",
        category: "electronics",
        categoryDisplay: "ĐỒ ĐIỆN TỬ",
        image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop",
        discount: "HOT",
        hot: true,
        rating: 4.7,
        reviews: 89,
        originalPrice: 199.99,
        currentPrice: 149.99
    },
    {
        id: 3,
        name: "Chân đế nhôm cho Laptop siêu mỏng",
        category: "accessories",
        categoryDisplay: "PHỤ KIỆN",
        image: "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400&h=400&fit=crop",
        discount: "-15%",
        hot: false,
        rating: 4.6,
        reviews: 67,
        originalPrice: 79.99,
        currentPrice: 67.99
    },
    {
        id: 4,
        name: "Bàn phím cơ Gaming RGB (Tactile Brown)",
        category: "accessories",
        categoryDisplay: "PHỤ KIỆN",
        image: "https://images.unsplash.com/photo-1587829741301-dc798b91add1?w=400&h=400&fit=crop",
        discount: "-30%",
        hot: false,
        rating: 4.9,
        reviews: 256,
        originalPrice: 129.99,
        currentPrice: 90.99
    },
    {
        id: 5,
        name: "Áo khoác thời trang mùa đông",
        category: "fashion",
        categoryDisplay: "THỜI TRANG",
        image: "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=400&h=400&fit=crop",
        discount: "-20%",
        hot: false,
        rating: 4.5,
        reviews: 34,
        originalPrice: 159.99,
        currentPrice: 127.99
    },
    {
        id: 6,
        name: "Giày sneaker thể thao cao cấp",
        category: "fashion",
        categoryDisplay: "THỜI TRANG",
        image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=400&fit=crop",
        discount: "-35%",
        hot: true,
        rating: 4.7,
        reviews: 189,
        originalPrice: 199.99,
        currentPrice: 129.99
    },
    {
        id: 7,
        name: "Loa Bluetooth Portable waterproof",
        category: "electronics",
        categoryDisplay: "ĐỒ ĐIỆN TỬ",
        image: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400&h=400&fit=crop",
        discount: "-18%",
        hot: false,
        rating: 4.4,
        reviews: 78,
        originalPrice: 89.99,
        currentPrice: 73.79
    },
    {
        id: 8,
        name: "Túi xách da thời trang nữ",
        category: "fashion",
        categoryDisplay: "THỜI TRANG",
        image: "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=400&h=400&fit=crop",
        discount: "-22%",
        hot: false,
        rating: 4.6,
        reviews: 45,
        originalPrice: 249.99,
        currentPrice: 194.99
    },
    {
        id: 9,
        name: "Chuột gaming không dây RGB",
        category: "accessories",
        categoryDisplay: "PHỤ KIỆN",
        image: "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400&h=400&fit=crop",
        discount: "-28%",
        hot: false,
        rating: 4.8,
        reviews: 312,
        originalPrice: 79.99,
        currentPrice: 57.59
    }
];

// State
let cartCount = 0;
let currentCategory = 'all';
let currentSort = 'featured';

// DOM Elements
const productGrid = document.getElementById('productGrid');
const cartCountEl = document.getElementById('cartCount');
const filterBtns = document.querySelectorAll('.filter-btn');
const sortSelect = document.getElementById('sortSelect');
const toast = document.getElementById('toast');

// Generate star rating HTML
function generateStars(rating) {
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 >= 0.5;
    let stars = '';
    
    for (let i = 0; i < fullStars; i++) {
        stars += '★';
    }
    if (hasHalfStar) {
        stars += '☆';
    }
    for (let i = fullStars + (hasHalfStar ? 1 : 0); i < 5; i++) {
        stars += '☆';
    }
    
    return stars;
}

// Render products
function renderProducts(productsToRender) {
    if (productsToRender.length === 0) {
        productGrid.innerHTML = `
            <div class="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="11" cy="11" r="8"></circle>
                    <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                </svg>
                <h3>Không tìm thấy sản phẩm</h3>
                <p>Thử chọn phân loại khác</p>
            </div>
        `;
        return;
    }

    productGrid.innerHTML = productsToRender.map(product => `
        <div class="product-card" data-category="${product.category}">
            <div class="product-image">
                <img src="${product.image}" alt="${product.name}" loading="lazy">
                <span class="discount-tag ${product.hot ? 'hot' : ''}">${product.discount}</span>
            </div>
            <div class="product-info">
                <div class="product-category">${product.categoryDisplay}</div>
                <h3 class="product-name">${product.name}</h3>
                <div class="product-rating">
                    <span class="stars">${generateStars(product.rating)}</span>
                    <span class="review-count">(${product.reviews} đánh giá)</span>
                </div>
                <div class="product-price">
                    <span class="current-price">$${product.currentPrice.toFixed(2)}</span>
                    <span class="original-price">$${product.originalPrice.toFixed(2)}</span>
                </div>
                <button class="add-to-cart-btn" onclick="addToCart(${product.id}, this)">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"></path>
                        <line x1="3" y1="6" x2="21" y2="6"></line>
                        <path d="M16 10a4 4 0 0 1-8 0"></path>
                    </svg>
                    Thêm vào giỏ
                </button>
            </div>
        </div>
    `).join('');
}

// Filter products
function filterProducts() {
    let filtered = products;
    
    // Filter by category
    if (currentCategory !== 'all') {
        filtered = filtered.filter(p => p.category === currentCategory);
    }
    
    // Sort products
    switch (currentSort) {
        case 'price-low':
            filtered = [...filtered].sort((a, b) => a.currentPrice - b.currentPrice);
            break;
        case 'price-high':
            filtered = [...filtered].sort((a, b) => b.currentPrice - a.currentPrice);
            break;
        case 'discount':
            filtered = [...filtered].sort((a, b) => {
                const discountA = ((a.originalPrice - a.currentPrice) / a.originalPrice) * 100;
                const discountB = ((b.originalPrice - b.currentPrice) / b.originalPrice) * 100;
                return discountB - discountA;
            });
            break;
        case 'featured':
        default:
            // Keep original order (featured)
            break;
    }
    
    renderProducts(filtered);
}

// Add to cart
function addToCart(productId, button) {
    cartCount++;
    cartCountEl.textContent = cartCount;
    
    // Button animation
    button.classList.add('added');
    button.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="20 6 9 17 4 12"></polyline>
        </svg>
        Đã thêm!
    `;
    
    // Show toast
    showToast();
    
    // Reset button after animation
    setTimeout(() => {
        button.classList.remove('added');
        button.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"></path>
                <line x1="3" y1="6" x2="21" y2="6"></line>
                <path d="M16 10a4 4 0 0 1-8 0"></path>
            </svg>
            Thêm vào giỏ
        `;
    }, 1500);
}

// Show toast notification
function showToast() {
    toast.classList.add('show');
    setTimeout(() => {
        toast.classList.remove('show');
    }, 2000);
}

// Event Listeners
filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        // Update active state
        filterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Update category and filter
        currentCategory = btn.dataset.category;
        filterProducts();
    });
});

sortSelect.addEventListener('change', (e) => {
    currentSort = e.target.value;
    filterProducts();
});

// Cart button click
document.getElementById('cartBtn').addEventListener('click', () => {
    if (cartCount === 0) {
        alert('Giỏ hàng của bạn đang trống!');
    } else {
        alert(`Bạn có ${cartCount} sản phẩm trong giỏ hàng!`);
    }
});

// Initial render
renderProducts(products);
