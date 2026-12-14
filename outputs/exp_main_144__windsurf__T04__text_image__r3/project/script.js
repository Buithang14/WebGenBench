// Product data
const products = [
    {
        id: 1,
        name: "Tai nghe chống ồn không dây Studio Pro",
        category: "electronics",
        categoryLabel: "Âm thanh",
        image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 142,
        originalPrice: 239.99,
        discountedPrice: 179.99,
        discount: "-25%",
        tagType: "sale"
    },
    {
        id: 2,
        name: "Đồng hồ thông minh theo dõi sức khỏe với GPS",
        category: "electronics",
        categoryLabel: "Thiết bị đeo",
        image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 89,
        originalPrice: 159.00,
        discountedPrice: 129.00,
        discount: "-19%",
        tagType: "new"
    },
    {
        id: 3,
        name: "Chân đế máy tính mỏng nhôm cao cấp",
        category: "accessories",
        categoryLabel: "Máy tính",
        image: "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 215,
        originalPrice: 70.00,
        discountedPrice: 59.50,
        discount: "-15%",
        tagType: "sale"
    },
    {
        id: 4,
        name: "Bàn phím cơ RGB Gaming (Switch Brown)",
        category: "accessories",
        categoryLabel: "Phụ kiện",
        image: "https://images.unsplash.com/photo-1587829741301-dc798b91add1?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 64,
        originalPrice: 129.99,
        discountedPrice: 89.99,
        discount: "-31%",
        tagType: "hot"
    },
    {
        id: 5,
        name: "Áo khoác gió thể thao unisex",
        category: "fashion",
        categoryLabel: "Thời trang",
        image: "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 98,
        originalPrice: 89.00,
        discountedPrice: 65.00,
        discount: "-27%",
        tagType: "sale"
    },
    {
        id: 6,
        name: "Giày sneaker thể thao êm ái",
        category: "fashion",
        categoryLabel: "Giày dép",
        image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 156,
        originalPrice: 120.00,
        discountedPrice: 95.00,
        discount: "-21%",
        tagType: "new"
    },
    {
        id: 7,
        name: "Loa Bluetooth di động chống nước",
        category: "electronics",
        categoryLabel: "Âm thanh",
        image: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 73,
        originalPrice: 79.99,
        discountedPrice: 59.99,
        discount: "-25%",
        tagType: "sale"
    },
    {
        id: 8,
        name: "Túi xách da cao cấp cho nữ",
        category: "fashion",
        categoryLabel: "Túi xách",
        image: "https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=400&h=300&fit=crop",
        rating: 4.5,
        reviews: 45,
        originalPrice: 199.00,
        discountedPrice: 149.00,
        discount: "-25%",
        tagType: "hot"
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

// Render products
function renderProducts(productsToRender) {
    productGrid.innerHTML = '';
    
    productsToRender.forEach(product => {
        const card = document.createElement('div');
        card.className = 'product-card';
        card.innerHTML = `
            <div class="product-image">
                <span class="discount-tag ${product.tagType}">${product.discount}</span>
                <img src="${product.image}" alt="${product.name}" loading="lazy">
            </div>
            <div class="product-info">
                <div class="product-category">${product.categoryLabel}</div>
                <h3 class="product-name">${product.name}</h3>
                <div class="product-rating">
                    <span class="stars">${generateStars(product.rating)}</span>
                    <span class="reviews">(${product.reviews} đánh giá)</span>
                </div>
                <div class="product-price">
                    <span class="current-price">$${product.discountedPrice.toFixed(2)}</span>
                    <span class="original-price">$${product.originalPrice.toFixed(2)}</span>
                </div>
                <button class="add-to-cart-btn" data-id="${product.id}">Thêm vào giỏ hàng</button>
            </div>
        `;
        productGrid.appendChild(card);
    });

    // Add event listeners to add-to-cart buttons
    document.querySelectorAll('.add-to-cart-btn').forEach(btn => {
        btn.addEventListener('click', handleAddToCart);
    });
}

// Filter products
function filterProducts() {
    let filtered = products;
    
    if (currentCategory !== 'all') {
        filtered = products.filter(p => p.category === currentCategory);
    }
    
    // Sort products
    switch (currentSort) {
        case 'price-low':
            filtered = [...filtered].sort((a, b) => a.discountedPrice - b.discountedPrice);
            break;
        case 'price-high':
            filtered = [...filtered].sort((a, b) => b.discountedPrice - a.discountedPrice);
            break;
        case 'featured':
        default:
            // Keep original order
            break;
    }
    
    renderProducts(filtered);
}

// Handle add to cart
function handleAddToCart(e) {
    const btn = e.target;
    
    // Add visual feedback
    btn.classList.add('added');
    btn.disabled = true;
    
    // Update cart count
    cartCount++;
    cartCountEl.textContent = cartCount;
    
    // Animate cart count
    cartCountEl.style.transform = 'scale(1.3)';
    setTimeout(() => {
        cartCountEl.style.transform = 'scale(1)';
    }, 200);
    
    // Reset button after animation
    setTimeout(() => {
        btn.classList.remove('added');
        btn.disabled = false;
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
        
        // Re-render products
        filterProducts();
    });
});

sortSelect.addEventListener('change', (e) => {
    currentSort = e.target.value;
    filterProducts();
});

// Initial render
renderProducts(products);
