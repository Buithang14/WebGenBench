// Tab Navigation
const navItems = document.querySelectorAll('.nav-item');
const tabContents = document.querySelectorAll('.tab-content');

navItems.forEach(item => {
    item.addEventListener('click', () => {
        const targetTab = item.dataset.tab;

        // Remove active class from all nav items
        navItems.forEach(nav => nav.classList.remove('active'));
        // Add active class to clicked nav item
        item.classList.add('active');

        // Hide all tab contents
        tabContents.forEach(content => content.classList.remove('active'));
        // Show target tab content
        document.getElementById(targetTab).classList.add('active');
    });
});

// Avatar Change
const avatarChangeBtn = document.getElementById('avatarChangeBtn');
const avatarInput = document.getElementById('avatarInput');
const avatarPreview = document.getElementById('avatarPreview');

avatarChangeBtn.addEventListener('click', () => {
    avatarInput.click();
});

avatarInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        // Validate file size (max 2MB)
        if (file.size > 2 * 1024 * 1024) {
            alert('Kích thước file quá lớn. Vui lòng chọn file nhỏ hơn 2MB.');
            return;
        }

        // Validate file type
        const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!validTypes.includes(file.type)) {
            alert('Định dạng file không hợp lệ. Vui lòng chọn JPG, PNG hoặc GIF.');
            return;
        }

        // Preview image
        const reader = new FileReader();
        reader.onload = (e) => {
            avatarPreview.src = e.target.result;
        };
        reader.readAsDataURL(file);
    }
});

// Profile Form Submit
const profileForm = document.getElementById('profileForm');
const cancelBtn = document.getElementById('cancelBtn');

// Store original form values
const originalValues = {};

// Initialize form with sample data
document.addEventListener('DOMContentLoaded', () => {
    const formInputs = profileForm.querySelectorAll('input, textarea');
    formInputs.forEach(input => {
        originalValues[input.name] = input.value;
    });
});

profileForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    // Get form data
    const formData = new FormData(profileForm);
    const data = Object.fromEntries(formData.entries());
    
    // Simulate saving (in real app, this would be an API call)
    console.log('Saving profile data:', data);
    
    // Update original values
    const formInputs = profileForm.querySelectorAll('input, textarea');
    formInputs.forEach(input => {
        originalValues[input.name] = input.value;
    });
    
    // Show toast notification
    showToast('Đã lưu thay đổi thành công!');
});

cancelBtn.addEventListener('click', () => {
    // Reset form to original values
    const formInputs = profileForm.querySelectorAll('input, textarea');
    formInputs.forEach(input => {
        if (originalValues[input.name] !== undefined) {
            input.value = originalValues[input.name];
        }
    });
});

// Security Form Submit
const securityForm = document.querySelector('.security-form');

securityForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    // Validate passwords
    if (!currentPassword) {
        alert('Vui lòng nhập mật khẩu hiện tại.');
        return;
    }
    
    if (!newPassword) {
        alert('Vui lòng nhập mật khẩu mới.');
        return;
    }
    
    if (newPassword.length < 8) {
        alert('Mật khẩu mới phải có ít nhất 8 ký tự.');
        return;
    }
    
    if (newPassword !== confirmPassword) {
        alert('Mật khẩu mới và xác nhận mật khẩu không khớp.');
        return;
    }
    
    // Simulate saving
    console.log('Updating password');
    
    // Clear form
    securityForm.reset();
    
    // Show toast notification
    showToast('Đã lưu thay đổi thành công!');
});

// Notification Settings Save
const saveNotificationsBtn = document.getElementById('saveNotifications');

saveNotificationsBtn.addEventListener('click', () => {
    // Get all toggle states
    const toggles = document.querySelectorAll('.toggle-switch input');
    const settings = {};
    
    toggles.forEach((toggle, index) => {
        settings[`notification_${index}`] = toggle.checked;
    });
    
    // Simulate saving
    console.log('Saving notification settings:', settings);
    
    // Show toast notification
    showToast('Đã lưu thay đổi thành công!');
});

// Toast Notification
function showToast(message) {
    const toast = document.getElementById('toast');
    const toastMessage = toast.querySelector('span');
    
    toastMessage.textContent = message;
    toast.classList.add('show');
    
    // Hide toast after 3 seconds
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Close toast on click
const toast = document.getElementById('toast');
toast.addEventListener('click', () => {
    toast.classList.remove('show');
});
