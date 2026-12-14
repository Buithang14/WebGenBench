// DOM Elements
const loginForm = document.getElementById('loginForm');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const togglePasswordBtn = document.getElementById('togglePassword');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const successMessage = document.getElementById('successMessage');

// Toggle Password Visibility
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

// Email Validation Function
function validateEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

// Show Error Message
function showError(inputElement, errorElement, message) {
    inputElement.classList.add('error');
    errorElement.textContent = message;
    errorElement.classList.add('visible');
}

// Clear Error Message
function clearError(inputElement, errorElement) {
    inputElement.classList.remove('error');
    errorElement.textContent = '';
    errorElement.classList.remove('visible');
}

// Clear errors on input
emailInput.addEventListener('input', function() {
    clearError(emailInput, emailError);
});

passwordInput.addEventListener('input', function() {
    clearError(passwordInput, passwordError);
});

// Form Submission Handler
loginForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    let isValid = true;
    
    // Validate Email
    const emailValue = emailInput.value.trim();
    if (!emailValue) {
        showError(emailInput, emailError, 'Vui lòng nhập email của bạn');
        isValid = false;
    } else if (!validateEmail(emailValue)) {
        showError(emailInput, emailError, 'Email không đúng định dạng');
        isValid = false;
    }
    
    // Validate Password
    const passwordValue = passwordInput.value;
    if (!passwordValue) {
        showError(passwordInput, passwordError, 'Vui lòng nhập mật khẩu');
        isValid = false;
    } else if (passwordValue.length < 6) {
        showError(passwordInput, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự');
        isValid = false;
    }
    
    // If valid, show success message
    if (isValid) {
        // Hide form
        loginForm.classList.add('hidden');
        
        // Show success message
        successMessage.classList.add('visible');
        
        // Optional: Log the form data (in real app, send to server)
        console.log('Form submitted successfully');
        console.log('Email:', emailValue);
        console.log('Remember me:', document.getElementById('remember').checked);
    }
});

// Keyboard accessibility for toggle password button
togglePasswordBtn.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        this.click();
    }
});
