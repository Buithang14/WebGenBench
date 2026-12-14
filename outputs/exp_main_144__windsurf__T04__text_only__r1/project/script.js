// Sample product data
const products = [
    {
        id: 1,
        name: "Tai nghe Bluetooth Pro",
        category: "electronics",
        image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 2500000,
        salePrice: 1990000,
        discount: 20
    },
    {
        id: 2,
        name: "Áo khoác nam phong cách",
        category: "fashion",
        image: "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 850000,
        salePrice: 595000,
        discount: 30
    },
    {
        id: 3,
        name: "Đồng hồ thông minh",
        category: "electronics",
        image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 3200000,
        salePrice: 2499000,
        discount: 22
    },
    {
        id: 4,
        name: "Túi xách nữ cao cấp",
        category: "accessories",
        image: "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 1200000,
        salePrice: 899000,
        discount: 25
    },
    {
        id: 5,
        name: "Giày sneaker thể thao",
        category: "fashion",
        image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 1800000,
        salePrice: 1350000,
        discount: 25
    },
    {
        id: 6,
        name: "Kính râm thời trang",
        category: "accessories",
        image: "https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 650000,
        salePrice: 455000,
        discount: 30
    },
    {
        id: 7,
        name: "Laptop Gaming Ultra",
        category: "electronics",
        image: "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 25000000,
        salePrice: 21990000,
        discount: 12
    },
    {
        id: 8,
        name: "Vòng tay nam bạc",
        category: "accessories",
        image: "https://images.unsplash.com/photo-1611591437281-460bfbe1220a?w=400&h=300&fit=crop",
        rating: 4.5,
        originalPrice: 450000,
        salePrice: 315000,
        discount: 30
    }
];

// Cart state
let cartCount = 0;

// DOM Elements
const productGrid = document.getElementById('productGrid');
const categoryFilter = document.getElementById('categoryFilter');
const sortFilter = document.getElementById('sortFilter');
const cartCountEl = document.getElementById('cartCount');
const toast = document.getElementById('toast');

// Format price to Vietnamese currency
function formatPrice(price) {
    return new Intl.NumberFormat('vi-VN').format(price) + 'đ';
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
        starsHTML += '½';
    }
    for (let i = fullStars + (hasHalfStar ? 1 : 0); i < 5; i++) {
        starsHTML += '☆';
    }
    
    return starsHTML;
}

// Render product card
function renderProductCard(product) {
    return `
        <div class="product-card" data-category="${product.category}" data-price="${product.salePrice}">
            <span class="discount-badge">-${product.discount}%</span>
            <img src="${product.image}" alt="${product.name}" class="product-image">
            <div class="product-info">
                <h3 class="product-name">${product.name}</h3>
                <div class="product-rating">
                    <span class="stars">${generateStars(product.rating)}</span>
                    <span class="rating-value">${product.rating}★</span>
                </div>
                <div class="price-container">
                    <span class="original-price">${formatPrice(product.originalPrice)}</span>
                    <span class="sale-price">${formatPrice(product.salePrice)}</span>
                </div>
                <button class="add-to-cart-btn" onclick="addToCart(this, '${product.name}')">
                    Thêm vào giỏ hàng
                </button>
            </div>
        </div>
    `;
}

// Render all products
function renderProducts(productsToRender) {
    productGrid.innerHTML = productsToRender.map(renderProductCard).join('');
}

// Filter products by category
function filterByCategory(category) {
    const filtered = category === 'all' 
        ? products 
        : products.filter(p => p.category === category);
    return filtered;
}

// Sort products by price
function sortProducts(productsToSort, sortType) {
    const sorted = [...productsToSort];
    switch (sortType) {
        case 'price-asc':
            sorted.sort((a, b) => a.salePrice - b.salePrice);
            break;
        case 'price-desc':
            sorted.sort((a, b) => b.salePrice - a.salePrice);
            break;
        default:
            return sorted;
    }
    return sorted;
}

// Apply filters and sorting
function applyFilters() {
    const category = categoryFilter.value;
    const sort = sortFilter.value;
    
    let filtered = filterByCategory(category);
    filtered = sortProducts(filtered, sort);
    
    renderProducts(filtered);
}

// Add to cart with animation
function addToCart(button, productName) {
    cartCount++;
    cartCountEl.textContent = cartCount;
    
    // Animate cart count
    cartCountEl.style.animation = 'none';
    cartCountEl.offsetHeight; // Trigger reflow
    cartCountEl.style.animation = 'pop 0.3s ease';
    
    // Button feedback
    button.classList.add('added');
    button.textContent = 'Đã thêm ✓';
    
    setTimeout(() => {
        button.classList.remove('added');
        button.textContent = 'Thêm vào giỏ hàng';
    }, 1500);
    
    // Show toast
    showToast(`Đã thêm "${productName}" vào giỏ hàng!`);
}

// Show toast notification
function showToast(message) {
    const toastMessage = toast.querySelector('.toast-message');
    toastMessage.textContent = message;
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 2500);
}

// Event listeners
categoryFilter.addEventListener('change', applyFilters);
sortFilter.addEventListener('change', applyFilters);

// Initial render
renderProducts(products);
