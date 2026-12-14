// DOM Elements
const loginForm = document.getElementById('loginForm');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const togglePasswordBtn = document.querySelector('.toggle-password');
const successMessage = document.getElementById('successMessage');

// Email validation regex
const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Validate email format
function validateEmail(email) {
    if (!email) {
        return { valid: false, message: 'Email is required' };
    }
    if (!emailRegex.test(email)) {
        return { valid: false, message: 'Please enter a valid email address' };
    }
    return { valid: true, message: '' };
}

// Validate password
function validatePassword(password) {
    if (!password) {
        return { valid: false, message: 'Password is required' };
    }
    if (password.length < 6) {
        return { valid: false, message: 'Password must be at least 6 characters' };
    }
    return { valid: true, message: '' };
}

// Display error message
function showError(input, errorElement, message) {
    input.classList.add('error');
    errorElement.textContent = message;
    errorElement.classList.add('visible');
    input.setAttribute('aria-invalid', 'true');
}

// Clear error message
function clearError(input, errorElement) {
    input.classList.remove('error');
    errorElement.textContent = '';
    errorElement.classList.remove('visible');
    input.setAttribute('aria-invalid', 'false');
}

// Real-time validation for email
emailInput.addEventListener('blur', function() {
    const result = validateEmail(this.value.trim());
    if (!result.valid) {
        showError(this, emailError, result.message);
    } else {
        clearError(this, emailError);
    }
});

// Real-time validation for password
passwordInput.addEventListener('blur', function() {
    const result = validatePassword(this.value);
    if (!result.valid) {
        showError(this, passwordError, result.message);
    } else {
        clearError(this, passwordError);
    }
});

// Clear errors on input
emailInput.addEventListener('input', function() {
    if (this.classList.contains('error')) {
        clearError(this, emailError);
    }
});

passwordInput.addEventListener('input', function() {
    if (this.classList.contains('error')) {
        clearError(this, passwordError);
    }
});

// Toggle password visibility
togglePasswordBtn.addEventListener('click', function() {
    const isPassword = passwordInput.type === 'password';
    passwordInput.type = isPassword ? 'text' : 'password';
    
    // Toggle button state
    this.classList.toggle('show-password');
    this.setAttribute('aria-pressed', isPassword ? 'true' : 'false');
    this.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
});

// Form submission
loginForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    const email = emailInput.value.trim();
    const password = passwordInput.value;
    
    // Validate all fields
    const emailResult = validateEmail(email);
    const passwordResult = validatePassword(password);
    
    let isValid = true;
    
    // Show email error if invalid
    if (!emailResult.valid) {
        showError(emailInput, emailError, emailResult.message);
        isValid = false;
    }
    
    // Show password error if invalid
    if (!passwordResult.valid) {
        showError(passwordInput, passwordError, passwordResult.message);
        isValid = false;
    }
    
    // If all valid, show success message
    if (isValid) {
        // Disable submit button to prevent double submission
        const submitBtn = loginForm.querySelector('.submit-btn');
        submitBtn.disabled = true;
        submitBtn.textContent = 'Signing in...';
        
        // Simulate API call delay
        setTimeout(() => {
            // Hide form and show success message
            loginForm.style.display = 'none';
            successMessage.classList.add('visible');
            
            // Log success (in real app, this would be an API call)
            console.log('Login successful', {
                email: email,
                remember: document.getElementById('remember').checked
            });
            
            // Optionally redirect after delay
            // setTimeout(() => {
            //     window.location.href = '/dashboard';
            // }, 2000);
        }, 1000);
    }
});

// Keyboard accessibility for toggle password button
togglePasswordBtn.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        this.click();
    }
});

// Initialize: ensure all inputs have proper aria attributes
document.addEventListener('DOMContentLoaded', function() {
    emailInput.setAttribute('aria-invalid', 'false');
    passwordInput.setAttribute('aria-invalid', 'false');
});
