// DOM Elements
const loginForm = document.getElementById('loginForm');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const togglePassword = document.getElementById('togglePassword');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const submitBtn = document.querySelector('.submit-btn');
const btnText = document.querySelector('.btn-text');
const btnLoader = document.querySelector('.btn-loader');
const successMessage = document.getElementById('successMessage');

// Email validation regex
const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Validate email format
function validateEmail(email) {
    if (!email) {
        return { valid: false, message: 'Vui lòng nhập địa chỉ email.' };
    }
    if (!emailRegex.test(email)) {
        return { valid: false, message: 'Địa chỉ email không hợp lệ.' };
    }
    return { valid: true, message: '' };
}

// Validate password
function validatePassword(password) {
    if (!password) {
        return { valid: false, message: 'Vui lòng nhập mật khẩu.' };
    }
    if (password.length < 6) {
        return { valid: false, message: 'Mật khẩu phải có ít nhất 6 ký tự.' };
    }
    return { valid: true, message: '' };
}

// Show error message
function showError(inputElement, errorElement, message) {
    inputElement.classList.add('error');
    errorElement.textContent = message;
}

// Clear error message
function clearError(inputElement, errorElement) {
    inputElement.classList.remove('error');
    errorElement.textContent = '';
}

// Toggle password visibility
togglePassword.addEventListener('click', function() {
    const isPassword = passwordInput.type === 'password';
    passwordInput.type = isPassword ? 'text' : 'password';
    
    // Toggle eye icons
    const eyeIcon = this.querySelector('.eye-icon');
    const eyeOffIcon = this.querySelector('.eye-off-icon');
    
    if (isPassword) {
        eyeIcon.style.display = 'none';
        eyeOffIcon.style.display = 'block';
        this.setAttribute('aria-label', 'Ẩn mật khẩu');
        this.setAttribute('aria-pressed', 'true');
    } else {
        eyeIcon.style.display = 'block';
        eyeOffIcon.style.display = 'none';
        this.setAttribute('aria-label', 'Hiện mật khẩu');
        this.setAttribute('aria-pressed', 'false');
    }
});

// Real-time validation on input
emailInput.addEventListener('input', function() {
    const email = this.value.trim();
    if (email) {
        const validation = validateEmail(email);
        if (validation.valid) {
            clearError(this, emailError);
        }
    }
});

passwordInput.addEventListener('input', function() {
    const password = this.value;
    if (password) {
        const validation = validatePassword(password);
        if (validation.valid) {
            clearError(this, passwordError);
        }
    }
});

// Clear error on blur if field is empty
emailInput.addEventListener('blur', function() {
    if (!this.value.trim()) {
        clearError(this, emailError);
    }
});

passwordInput.addEventListener('blur', function() {
    if (!this.value) {
        clearError(this, passwordError);
    }
});

// Form submission
loginForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    const email = emailInput.value.trim();
    const password = passwordInput.value;
    
    // Validate email
    const emailValidation = validateEmail(email);
    if (!emailValidation.valid) {
        showError(emailInput, emailError, emailValidation.message);
        emailInput.focus();
        return;
    }
    
    // Validate password
    const passwordValidation = validatePassword(password);
    if (!passwordValidation.valid) {
        showError(passwordInput, passwordError, passwordValidation.message);
        passwordInput.focus();
        return;
    }
    
    // Clear any remaining errors
    clearError(emailInput, emailError);
    clearError(passwordInput, passwordError);
    
    // Show loading state
    submitBtn.disabled = true;
    btnText.style.display = 'none';
    btnLoader.style.display = 'block';
    
    // Simulate API call
    setTimeout(function() {
        // Hide form and show success message
        loginForm.style.display = 'none';
        successMessage.classList.add('show');
        
        // Reset button state
        submitBtn.disabled = false;
        btnText.style.display = 'block';
        btnLoader.style.display = 'none';
        
        // Optional: Log successful login
        console.log('Login successful:', { email: email });
    }, 1500);
});

// Keyboard navigation for toggle password
togglePassword.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        this.click();
    }
});

// Prevent form submission on Enter key in email field (to allow proper validation)
emailInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') {
        e.preventDefault();
        passwordInput.focus();
    }
});
