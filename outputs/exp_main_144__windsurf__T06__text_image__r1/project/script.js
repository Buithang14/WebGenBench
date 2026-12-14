// DOM Elements
const navTabs = document.querySelectorAll('.nav-tab');
const tabContents = document.querySelectorAll('.tab-content');
const profileForm = document.getElementById('profileForm');
const cancelBtn = document.getElementById('cancelBtn');
const saveBtn = document.getElementById('saveBtn');
const toast = document.getElementById('toast');
const changeAvatarBtn = document.getElementById('changeAvatarBtn');
const avatarInput = document.getElementById('avatarInput');
const avatarDisplay = document.getElementById('avatarDisplay');
const firstNameInput = document.getElementById('firstName');
const lastNameInput = document.getElementById('lastName');
const jobTitleInput = document.getElementById('jobTitle');
const displayName = document.getElementById('displayName');
const displayTitle = document.getElementById('displayTitle');

// Store original form values for cancel functionality
let originalValues = {};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    storeOriginalValues();
    setupTabNavigation();
    setupAvatarUpload();
    setupFormHandlers();
});

// Store original form values
function storeOriginalValues() {
    originalValues = {
        firstName: firstNameInput.value,
        lastName: lastNameInput.value,
        email: document.getElementById('email').value,
        jobTitle: jobTitleInput.value,
        bio: document.getElementById('bio').value
    };
}

// Tab Navigation
function setupTabNavigation() {
    navTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const targetTab = tab.dataset.tab;
            switchTab(targetTab);
        });
    });
}

function switchTab(tabId) {
    // Remove active class from all tabs and contents
    navTabs.forEach(tab => tab.classList.remove('active'));
    tabContents.forEach(content => content.classList.remove('active'));

    // Add active class to selected tab and content
    const selectedTab = document.querySelector(`[data-tab="${tabId}"]`);
    const selectedContent = document.getElementById(tabId);

    if (selectedTab) selectedTab.classList.add('active');
    if (selectedContent) selectedContent.classList.add('active');
}

// Avatar Upload
function setupAvatarUpload() {
    changeAvatarBtn.addEventListener('click', () => {
        avatarInput.click();
    });

    avatarInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            previewAvatar(file);
        }
    });
}

function previewAvatar(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        avatarDisplay.innerHTML = `<img src="${e.target.result}" alt="Avatar">`;
    };
    reader.readAsDataURL(file);
}

// Form Handlers
function setupFormHandlers() {
    // Update display name/title when inputs change
    firstNameInput.addEventListener('input', updateDisplayName);
    lastNameInput.addEventListener('input', updateDisplayName);
    jobTitleInput.addEventListener('input', updateDisplayTitle);

    // Form submission
    profileForm.addEventListener('submit', (e) => {
        e.preventDefault();
        saveChanges();
    });

    // Cancel button
    cancelBtn.addEventListener('click', () => {
        cancelChanges();
    });
}

function updateDisplayName() {
    const firstName = firstNameInput.value.trim();
    const lastName = lastNameInput.value.trim();
    const initials = getInitials(firstName, lastName);
    
    if (firstName || lastName) {
        displayName.textContent = `${firstName} ${lastName}`.trim();
        // Update avatar initials if no image is uploaded
        if (!avatarDisplay.querySelector('img')) {
            avatarDisplay.innerHTML = `<span class="avatar-initials">${initials}</span>`;
        }
    }
}

function updateDisplayTitle() {
    displayTitle.textContent = jobTitleInput.value.trim();
}

function getInitials(firstName, lastName) {
    const firstInitial = firstName ? firstName.charAt(0).toUpperCase() : '';
    const lastInitial = lastName ? lastName.charAt(0).toUpperCase() : '';
    return firstInitial + lastInitial || 'JD';
}

// Save Changes
function saveChanges() {
    // Store new values as original
    storeOriginalValues();
    
    // Show toast notification
    showToast('Đã lưu thay đổi thành công!');
}

// Cancel Changes
function cancelChanges() {
    // Restore original values
    firstNameInput.value = originalValues.firstName;
    lastNameInput.value = originalValues.lastName;
    document.getElementById('email').value = originalValues.email;
    jobTitleInput.value = originalValues.jobTitle;
    document.getElementById('bio').value = originalValues.bio;

    // Update display
    updateDisplayName();
    updateDisplayTitle();

    // Reset avatar if needed
    if (!avatarDisplay.querySelector('img')) {
        const initials = getInitials(originalValues.firstName, originalValues.lastName);
        avatarDisplay.innerHTML = `<span class="avatar-initials">${initials}</span>`;
    }
}

// Toast Notification
function showToast(message) {
    const toastMessage = toast.querySelector('.toast-message');
    toastMessage.textContent = message;
    
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}
