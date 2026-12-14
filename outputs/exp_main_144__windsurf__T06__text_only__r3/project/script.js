// Tab Navigation
const navItems = document.querySelectorAll('.nav-item');
const tabContents = document.querySelectorAll('.tab-content');

navItems.forEach(item => {
    item.addEventListener('click', () => {
        const targetTab = item.getAttribute('data-tab');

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

// Avatar Preview
const avatarInput = document.getElementById('avatar-input');
const avatarPreview = document.getElementById('avatar-preview');

avatarInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = (e) => {
            avatarPreview.src = e.target.result;
        };
        reader.readAsDataURL(file);
    }
});

// Toast Notification
const toast = document.getElementById('toast');
let toastTimeout;

function showToast(message) {
    const toastMessage = toast.querySelector('.toast-message');
    if (message) {
        toastMessage.textContent = message;
    }
    toast.classList.add('show');

    // Clear existing timeout if any
    if (toastTimeout) {
        clearTimeout(toastTimeout);
    }

    // Hide toast after 3 seconds
    toastTimeout = setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Form Submissions
const profileForm = document.querySelector('.profile-form');
const securityForm = document.querySelector('.security-form');
const notificationsForm = document.querySelector('.notifications-form');

// Profile Form
profileForm.addEventListener('submit', (e) => {
    e.preventDefault();
    showToast('Đã lưu thay đổi thành công!');
});

// Security Form
securityForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const newPassword = document.getElementById('new-password').value;
    const confirmPassword = document.getElementById('confirm-password').value;

    if (newPassword !== confirmPassword) {
        showToast('Mật khẩu xác nhận không khớp!');
        return;
    }

    showToast('Đã lưu thay đổi thành công!');
});

// Notifications Form
notificationsForm.addEventListener('submit', (e) => {
    e.preventDefault();
    showToast('Đã lưu thay đổi thành công!');
});

// Cancel Buttons
const cancelButtons = document.querySelectorAll('.btn-cancel');

cancelButtons.forEach(button => {
    button.addEventListener('click', () => {
        // Find the closest form and reset it
        const form = button.closest('form');
        if (form) {
            form.reset();
            // Reset avatar preview if it's the profile form
            if (form.classList.contains('profile-form')) {
                avatarPreview.src = 'https://via.placeholder.com/150';
            }
        }
    });
});
