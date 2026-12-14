// DOM Elements
const loginForm = document.getElementById('loginForm');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const togglePasswordBtn = document.getElementById('togglePassword');
const emailError = document.getElementById('emailError');
const passwordError = document.getElementById('passwordError');
const submitBtn = document.getElementById('submitBtn');
const successMessage = document.getElementById('successMessage');

// Email validation regex
const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Validate email format
function validateEmail(email) {
    if (!email) {
        return 'Vui lòng nhập email.';
    }
    if (!emailRegex.test(email)) {
        return 'Email không hợp lệ.';
    }
    return '';
}

// Validate password
function validatePassword(password) {
    if (!password) {
        return 'Vui lòng nhập mật khẩu.';
    }
    if (password.length < 6) {
        return 'Mật khẩu phải có ít nhất 6 ký tự.';
    }
    return '';
}

// Show error message
function showError(inputElement, errorElement, message) {
    if (message) {
        inputElement.classList.add('error');
        errorElement.textContent = message;
        errorElement.classList.add('visible');
    } else {
        inputElement.classList.remove('error');
        errorElement.textContent = '';
        errorElement.classList.remove('visible');
    }
}

// Clear all errors
function clearErrors() {
    showError(emailInput, emailError, '');
    showError(passwordInput, passwordError, '');
}

// Toggle password visibility
togglePasswordBtn.addEventListener('click', function() {
    const isPassword = passwordInput.type === 'password';
    passwordInput.type = isPassword ? 'text' : 'password';
    togglePasswordBtn.classList.toggle('show-password', !isPassword);
    togglePasswordBtn.setAttribute('aria-label', isPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
});

// Real-time validation on input
emailInput.addEventListener('input', function() {
    const error = validateEmail(this.value);
    showError(this, emailError, error);
});

passwordInput.addEventListener('input', function() {
    const error = validatePassword(this.value);
    showError(this, passwordError, error);
});

// Remove error on focus
emailInput.addEventListener('focus', function() {
    showError(this, emailError, '');
});

passwordInput.addEventListener('focus', function() {
    showError(this, passwordError, '');
});

// Form submission
loginForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    // Clear previous errors
    clearErrors();
    
    // Get values
    const email = emailInput.value.trim();
    const password = passwordInput.value;
    
    // Validate
    const emailErrorText = validateEmail(email);
    const passwordErrorText = validatePassword(password);
    
    // Show errors if any
    if (emailErrorText) {
        showError(emailInput, emailError, emailErrorText);
    }
    
    if (passwordErrorText) {
        showError(passwordInput, passwordError, passwordErrorText);
    }
    
    // If there are errors, stop
    if (emailErrorText || passwordErrorText) {
        return;
    }
    
    // Show loading state
    submitBtn.classList.add('loading');
    submitBtn.disabled = true;
    
    // Simulate API call
    setTimeout(function() {
        // Hide loading state
        submitBtn.classList.remove('loading');
        submitBtn.disabled = false;
        
        // Show success message
        successMessage.classList.add('show');
        
        // Hide form
        loginForm.style.display = 'none';
        
        // Log success (in real app, this would be an API call)
        console.log('Login successful:', { email, remember: document.getElementById('remember').checked });
    }, 1500);
});
