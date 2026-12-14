// Tab Navigation
const navItems = document.querySelectorAll('.nav-item');
const tabContents = document.querySelectorAll('.tab-content');

navItems.forEach(item => {
    item.addEventListener('click', () => {
        const tabId = item.getAttribute('data-tab');
        
        // Remove active class from all nav items and tab contents
        navItems.forEach(nav => nav.classList.remove('active'));
        tabContents.forEach(content => content.classList.remove('active'));
        
        // Add active class to clicked nav item and corresponding tab content
        item.classList.add('active');
        document.getElementById(tabId).classList.add('active');
    });
});

// Avatar Change
const changeAvatarBtn = document.getElementById('change-avatar-btn');
const avatarInput = document.getElementById('avatar-input');
const avatarPreview = document.getElementById('avatar-preview');

changeAvatarBtn.addEventListener('click', () => {
    avatarInput.click();
});

avatarInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = (event) => {
            avatarPreview.src = event.target.result;
        };
        reader.readAsDataURL(file);
    }
});

// Form Submission
const profileForm = document.getElementById('profile-form');
const saveBtn = document.getElementById('save-btn');
const cancelBtn = document.getElementById('cancel-btn');
const toast = document.getElementById('toast');

// Store original values for cancel functionality
const originalValues = {
    firstName: document.getElementById('first-name').value,
    lastName: document.getElementById('last-name').value,
    email: document.getElementById('email').value,
    jobTitle: document.getElementById('job-title').value,
    timezone: document.getElementById('timezone').value,
    bio: document.getElementById('bio').value
};

// Update display name when first/last name changes
const firstNameInput = document.getElementById('first-name');
const lastNameInput = document.getElementById('last-name');
const jobTitleInput = document.getElementById('job-title');
const displayName = document.getElementById('display-name');
const displayTitle = document.getElementById('display-title');

function updateDisplayName() {
    const firstName = firstNameInput.value.trim();
    const lastName = lastNameInput.value.trim();
    if (firstName || lastName) {
        displayName.textContent = `${firstName} ${lastName}`.trim();
    }
}

function updateDisplayTitle() {
    displayTitle.textContent = jobTitleInput.value.trim() || 'Chưa có tiêu đề';
}

firstNameInput.addEventListener('input', updateDisplayName);
lastNameInput.addEventListener('input', updateDisplayName);
jobTitleInput.addEventListener('input', updateDisplayTitle);

// Save Changes
profileForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    // Update original values
    originalValues.firstName = firstNameInput.value;
    originalValues.lastName = lastNameInput.value;
    originalValues.email = document.getElementById('email').value;
    originalValues.jobTitle = jobTitleInput.value;
    originalValues.timezone = document.getElementById('timezone').value;
    originalValues.bio = document.getElementById('bio').value;
    
    // Show toast notification
    showToast();
});

// Cancel - Revert to original values
cancelBtn.addEventListener('click', () => {
    firstNameInput.value = originalValues.firstName;
    lastNameInput.value = originalValues.lastName;
    document.getElementById('email').value = originalValues.email;
    jobTitleInput.value = originalValues.jobTitle;
    document.getElementById('timezone').value = originalValues.timezone;
    document.getElementById('bio').value = originalValues.bio;
    
    updateDisplayName();
    updateDisplayTitle();
});

// Toast Notification
function showToast() {
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Initialize display
updateDisplayName();
updateDisplayTitle();
