// Sample product data
const products = [
    {
        id: 1,
        name: 'Tai nghe Bluetooth Pro',
        category: 'electronics',
        image: 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 1500000,
        discountedPrice: 990000,
        discount: 34
    },
    {
        id: 2,
        name: 'Áo khoác Thời trang Nam',
        category: 'fashion',
        image: 'https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 890000,
        discountedPrice: 590000,
        discount: 34
    },
    {
        id: 3,
        name: 'Đồng hồ thông minh',
        category: 'electronics',
        image: 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 2500000,
        discountedPrice: 1790000,
        discount: 28
    },
    {
        id: 4,
        name: 'Túi xách da cao cấp',
        category: 'accessories',
        image: 'https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 1200000,
        discountedPrice: 790000,
        discount: 34
    },
    {
        id: 5,
        name: 'Kính mát thời trang',
        category: 'accessories',
        image: 'https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 680000,
        discountedPrice: 450000,
        discount: 34
    },
    {
        id: 6,
        name: 'Đầm suông công sở',
        category: 'fashion',
        image: 'https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 750000,
        discountedPrice: 490000,
        discount: 35
    },
    {
        id: 7,
        name: 'Loa Bluetooth Mini',
        category: 'electronics',
        image: 'https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 890000,
        discountedPrice: 590000,
        discount: 34
    },
    {
        id: 8,
        name: 'Ví da nam cao cấp',
        category: 'accessories',
        image: 'https://images.unsplash.com/photo-1627123424574-724758594e93?w=400&h=300&fit=crop',
        rating: 4.5,
        originalPrice: 450000,
        discountedPrice: 290000,
        discount: 36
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

// Format price to VND
function formatPrice(price) {
    return new Intl.NumberFormat('vi-VN', {
        style: 'currency',
        currency: 'VND'
    }).format(price);
}

// Generate star rating HTML
function generateStars(rating) {
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 >= 0.5;
    let starsHTML = '';
    
    for (let i = 0; i < fullStars; i++) {
        starsHTML += '★';
    }
    if (hasHalfStar) {
        starsHTML += '★';
    }
    const emptyStars = 5 - fullStars - (hasHalfStar ? 1 : 0);
    for (let i = 0; i < emptyStars; i++) {
        starsHTML += '☆';
    }
    
    return starsHTML;
}

// Render product card
function renderProductCard(product) {
    return `
        <div class="product-card" data-category="${product.category}">
            <div class="product-image">
                <img src="${product.image}" alt="${product.name}" loading="lazy">
                <span class="discount-badge">-${product.discount}%</span>
            </div>
            <div class="product-info">
                <h3 class="product-name">${product.name}</h3>
                <div class="product-rating">
                    <span class="stars">${generateStars(product.rating)}</span>
                    <span class="rating-value">${product.rating}★</span>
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

// Filter products by category
function filterProducts(category) {
    currentCategory = category;
    
    if (category === 'all') {
        return products;
    }
    return products.filter(product => product.category === category);
}

// Sort products
function sortProducts(productsToSort) {
    const sorted = [...productsToSort];
    
    switch (currentSort) {
        case 'price-asc':
            sorted.sort((a, b) => a.discountedPrice - b.discountedPrice);
            break;
        case 'price-desc':
            sorted.sort((a, b) => b.discountedPrice - a.discountedPrice);
            break;
        default:
            // Keep original order
            break;
    }
    
    return sorted;
}

// Apply filter and sort
function applyFilterAndSort() {
    let filtered = filterProducts(currentCategory);
    filtered = sortProducts(filtered);
    renderProducts(filtered);
}

// Add to cart
function addToCart(button) {
    cartCount++;
    cartCountEl.textContent = cartCount;
    
    // Bump animation on cart count
    cartCountEl.classList.remove('bump');
    void cartCountEl.offsetWidth; // Trigger reflow
    cartCountEl.classList.add('bump');
    
    // Button feedback
    button.classList.add('added');
    button.textContent = 'Đã thêm!';
    
    setTimeout(() => {
        button.classList.remove('added');
        button.textContent = 'Thêm vào giỏ hàng';
    }, 1500);
}

// Event listeners
filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        // Remove active class from all buttons
        filterBtns.forEach(b => b.classList.remove('active'));
        // Add active class to clicked button
        btn.classList.add('active');
        // Apply filter
        currentCategory = btn.dataset.category;
        applyFilterAndSort();
    });
});

sortSelect.addEventListener('change', (e) => {
    currentSort = e.target.value;
    applyFilterAndSort();
});

// Initial render
applyFilterAndSort();
