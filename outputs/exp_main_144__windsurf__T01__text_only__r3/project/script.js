// DOM Elements
const loginForm = document.getElementById('loginForm');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('emailError');
const passwordError = document.getElementById('passwordError');
const togglePassword = document.getElementById('togglePassword');
const submitBtn = document.getElementById('submitBtn');
const successMessage = document.getElementById('successMessage');
const loginCard = document.querySelector('.login-card');

// Email validation regex
const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Validate email format
function validateEmail(email) {
    return emailRegex.test(email);
}

// Validate password (minimum 6 characters, not empty)
function validatePassword(password) {
    return password.length >= 6 && password.trim() !== '';
}

// Show error message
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

// Validate email field
function validateEmailField() {
    const email = emailInput.value.trim();
    
    if (email === '') {
        showError(emailInput, emailError, 'Vui lòng nhập email');
        return false;
    }
    
    if (!validateEmail(email)) {
        showError(emailInput, emailError, 'Email không đúng định dạng');
        return false;
    }
    
    clearError(emailInput, emailError);
    return true;
}

// Validate password field
function validatePasswordField() {
    const password = passwordInput.value;
    
    if (password === '') {
        showError(passwordInput, passwordError, 'Vui lòng nhập mật khẩu');
        return false;
    }
    
    if (!validatePassword(password)) {
        showError(passwordInput, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự');
        return false;
    }
    
    clearError(passwordInput, passwordError);
    return true;
}

// Toggle password visibility
togglePassword.addEventListener('click', function() {
    const isPassword = passwordInput.type === 'password';
    const eyeIcon = this.querySelector('.eye-icon');
    const eyeOffIcon = this.querySelector('.eye-off-icon');
    
    passwordInput.type = isPassword ? 'text' : 'password';
    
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

// Real-time validation on blur
emailInput.addEventListener('blur', validateEmailField);
passwordInput.addEventListener('blur', validatePasswordField);

// Clear error on input
emailInput.addEventListener('input', function() {
    if (emailInput.classList.contains('error')) {
        clearError(emailInput, emailError);
    }
});

passwordInput.addEventListener('input', function() {
    if (passwordInput.classList.contains('error')) {
        clearError(passwordInput, passwordError);
    }
});

// Form submission
loginForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    // Validate all fields
    const isEmailValid = validateEmailField();
    const isPasswordValid = validatePasswordField();
    
    if (!isEmailValid || !isPasswordValid) {
        // Focus on first invalid field
        if (!isEmailValid) {
            emailInput.focus();
        } else {
            passwordInput.focus();
        }
        return;
    }
    
    // Show loading state
    submitBtn.disabled = true;
    submitBtn.querySelector('.btn-text').style.display = 'none';
    submitBtn.querySelector('.btn-loading').style.display = 'inline';
    
    // Simulate API call (remove this in production and replace with actual API call)
    setTimeout(function() {
        // Reset button state
        submitBtn.disabled = false;
        submitBtn.querySelector('.btn-text').style.display = 'inline';
        submitBtn.querySelector('.btn-loading').style.display = 'none';
        
        // Show success message
        loginCard.classList.add('success');
        successMessage.classList.add('show');
        
        // Log successful login (in production, this would be an actual API call)
        console.log('Login successful:', {
            email: emailInput.value,
            remember: document.getElementById('remember').checked
        });
        
        // Optional: Redirect after successful login
        // window.location.href = '/dashboard';
    }, 1500);
});

// Keyboard navigation for toggle password
togglePassword.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        this.click();
    }
});
