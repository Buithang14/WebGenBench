// DOM Elements
const tabs = document.querySelectorAll('.tab');
const tabPanels = document.querySelectorAll('.tab-panel');
const profileForm = document.getElementById('profile-form');
const toast = document.getElementById('toast');
const avatarInput = document.getElementById('avatar-input');
const avatarPreview = document.getElementById('avatar-preview');
const displayName = document.getElementById('display-name');
const displayTitle = document.getElementById('display-title');

// Form elements
const firstNameInput = document.getElementById('first-name');
const lastNameInput = document.getElementById('last-name');
const jobTitleInput = document.getElementById('job-title');

// Store original values for reset
let originalValues = {
    firstName: firstNameInput.value,
    lastName: lastNameInput.value,
    email: document.getElementById('email').value,
    jobTitle: jobTitleInput.value,
    timezone: document.getElementById('timezone').value,
    bio: document.getElementById('bio').value
};

// Tab Navigation
tabs.forEach(tab => {
    tab.addEventListener('click', () => {
        const targetTab = tab.dataset.tab;
        
        // Remove active class from all tabs and panels
        tabs.forEach(t => t.classList.remove('active'));
        tabPanels.forEach(panel => panel.classList.remove('active'));
        
        // Add active class to clicked tab and corresponding panel
        tab.classList.add('active');
        document.getElementById(`${targetTab}-panel`).classList.add('active');
    });
});

// Avatar Change Handler
function handleAvatarChange(event) {
    const file = event.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            avatarPreview.src = e.target.result;
        };
        reader.readAsDataURL(file);
    }
}

// Update display name and title when form values change
firstNameInput.addEventListener('input', updateDisplayName);
lastNameInput.addEventListener('input', updateDisplayName);
jobTitleInput.addEventListener('input', updateDisplayTitle);

function updateDisplayName() {
    const firstName = firstNameInput.value.trim();
    const lastName = lastNameInput.value.trim();
    displayName.textContent = firstName || lastName ? `${firstName} ${lastName}`.trim() : 'John Doe';
}

function updateDisplayTitle() {
    displayTitle.textContent = jobTitleInput.value.trim() || 'Senior AI Engineer & Benchmark Lead';
}

// Form Submission
profileForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    // Update original values
    originalValues = {
        firstName: firstNameInput.value,
        lastName: lastNameInput.value,
        email: document.getElementById('email').value,
        jobTitle: jobTitleInput.value,
        timezone: document.getElementById('timezone').value,
        bio: document.getElementById('bio').value
    };
    
    // Show toast notification
    showToast();
});

// Reset Form
function resetForm() {
    firstNameInput.value = originalValues.firstName;
    lastNameInput.value = originalValues.lastName;
    document.getElementById('email').value = originalValues.email;
    jobTitleInput.value = originalValues.jobTitle;
    document.getElementById('timezone').value = originalValues.timezone;
    document.getElementById('bio').value = originalValues.bio;
    
    // Reset display
    updateDisplayName();
    updateDisplayTitle();
}

// Toast Notification
function showToast() {
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Initialize display values
updateDisplayName();
updateDisplayTitle();
