// DOM Elements
const navItems = document.querySelectorAll('.nav-item');
const tabContents = document.querySelectorAll('.tab-content');
const avatarEditBtn = document.getElementById('avatar-edit-btn');
const avatarInput = document.getElementById('avatar-input');
const avatarPreview = document.getElementById('avatar-preview');
const profileForm = document.getElementById('profile-form');
const cancelBtn = document.getElementById('cancel-btn');
const toast = document.getElementById('toast');

// Tab Navigation
navItems.forEach(item => {
    item.addEventListener('click', () => {
        const tabId = item.getAttribute('data-tab');
        
        // Remove active class from all nav items
        navItems.forEach(nav => nav.classList.remove('active'));
        
        // Add active class to clicked nav item
        item.classList.add('active');
        
        // Hide all tab contents
        tabContents.forEach(content => content.classList.remove('active'));
        
        // Show selected tab content
        document.getElementById(tabId).classList.add('active');
    });
});

// Avatar Upload
avatarEditBtn.addEventListener('click', () => {
    avatarInput.click();
});

avatarInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        // Validate file type
        if (!file.type.startsWith('image/')) {
            alert('Vui lòng chọn file ảnh!');
            return;
        }
        
        // Validate file size (max 5MB)
        if (file.size > 5 * 1024 * 1024) {
            alert('Kích thước file không vượt quá 5MB!');
            return;
        }
        
        // Preview image
        const reader = new FileReader();
        reader.onload = (event) => {
            avatarPreview.src = event.target.result;
        };
        reader.readAsDataURL(file);
    }
});

// Form Submit
profileForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    // Get form data
    const formData = {
        fullname: document.getElementById('fullname').value,
        email: document.getElementById('email').value,
        jobTitle: document.getElementById('job-title').value,
        bio: document.getElementById('bio').value
    };
    
    // Validate email
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(formData.email)) {
        alert('Vui lòng nhập email hợp lệ!');
        return;
    }
    
    // Save to localStorage (simulate API call)
    localStorage.setItem('userProfile', JSON.stringify(formData));
    
    // Show toast notification
    showToast();
    
    console.log('Profile saved:', formData);
});

// Cancel Button
cancelBtn.addEventListener('click', () => {
    // Reset form to original values
    const savedData = localStorage.getItem('userProfile');
    if (savedData) {
        const data = JSON.parse(savedData);
        document.getElementById('fullname').value = data.fullname || '';
        document.getElementById('email').value = data.email || '';
        document.getElementById('job-title').value = data.jobTitle || '';
        document.getElementById('bio').value = data.bio || '';
    } else {
        profileForm.reset();
    }
});

// Show Toast Notification
function showToast() {
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Load saved data on page load
function loadSavedData() {
    const savedData = localStorage.getItem('userProfile');
    if (savedData) {
        const data = JSON.parse(savedData);
        document.getElementById('fullname').value = data.fullname || '';
        document.getElementById('email').value = data.email || '';
        document.getElementById('job-title').value = data.jobTitle || '';
        document.getElementById('bio').value = data.bio || '';
    }
    
    // Load saved avatar
    const savedAvatar = localStorage.getItem('userAvatar');
    if (savedAvatar) {
        avatarPreview.src = savedAvatar;
    }
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadSavedData();
});

// Save avatar when changed
avatarInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = (event) => {
            avatarPreview.src = event.target.result;
            localStorage.setItem('userAvatar', event.target.result);
        };
        reader.readAsDataURL(file);
    }
});
