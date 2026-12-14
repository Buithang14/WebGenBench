// DOM Elements
const loginForm = document.getElementById('loginForm');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const togglePasswordBtn = document.getElementById('togglePassword');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');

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

// Display error message for a field
function showError(input, errorElement, message) {
    input.classList.add('error');
    errorElement.textContent = message;
}

// Clear error message for a field
function clearError(input, errorElement) {
    input.classList.remove('error');
    errorElement.textContent = '';
}

// Show success message
function showSuccessMessage() {
    const successDiv = document.createElement('div');
    successDiv.className = 'success-message';
    successDiv.textContent = 'Đăng nhập thành công! Đang chuyển hướng...';
    document.body.appendChild(successDiv);
    
    // Remove success message after 3 seconds
    setTimeout(() => {
        successDiv.remove();
    }, 3000);
}

// Toggle password visibility
togglePasswordBtn.addEventListener('click', function() {
    const isPassword = passwordInput.type === 'password';
    passwordInput.type = isPassword ? 'text' : 'password';
    
    // Toggle icons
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

// Clear error on input
emailInput.addEventListener('input', function() {
    clearError(emailInput, emailError);
});

passwordInput.addEventListener('input', function() {
    clearError(passwordInput, passwordError);
});

// Form submission handler
loginForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    let isValid = true;
    const emailValue = emailInput.value.trim();
    const passwordValue = passwordInput.value;
    
    // Validate email
    if (!emailValue) {
        showError(emailInput, emailError, 'Vui lòng nhập email');
        isValid = false;
    } else if (!validateEmail(emailValue)) {
        showError(emailInput, emailError, 'Email không hợp lệ');
        isValid = false;
    } else {
        clearError(emailInput, emailError);
    }
    
    // Validate password
    if (!passwordValue) {
        showError(passwordInput, passwordError, 'Vui lòng nhập mật khẩu');
        isValid = false;
    } else if (passwordValue.length < 6) {
        showError(passwordInput, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự');
        isValid = false;
    } else {
        clearError(passwordInput, passwordError);
    }
    
    // If form is valid, show success message
    if (isValid) {
        showSuccessMessage();
        // Here you would typically send the data to a server
        console.log('Login successful', {
            email: emailValue,
            remember: document.getElementById('remember').checked
        });
    }
});

// Focus management for accessibility
emailInput.addEventListener('blur', function() {
    if (this.value.trim() && !validateEmail(this.value.trim())) {
        showError(emailInput, emailError, 'Email không hợp lệ');
    }
});

passwordInput.addEventListener('blur', function() {
    if (this.value && this.value.length < 6) {
        showError(passwordInput, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự');
    }
});
