document.addEventListener('DOMContentLoaded', function() {
    const loginForm = document.getElementById('loginForm');
    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('password');
    const emailError = document.getElementById('email-error');
    const passwordError = document.getElementById('password-error');
    const togglePasswordBtn = document.querySelector('.toggle-password');
    const eyeIcon = document.querySelector('.eye-icon');
    const eyeOffIcon = document.querySelector('.eye-off-icon');
    const successMessage = document.getElementById('successMessage');
    const submitBtn = document.querySelector('.submit-btn');

    // Email validation regex
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    // Validate email format
    function validateEmail(email) {
        return emailRegex.test(email);
    }

    // Validate password (min 6 characters, not empty)
    function validatePassword(password) {
        return password.length >= 6 && password.trim() !== '';
    }

    // Show error message
    function showError(input, errorElement, message) {
        input.classList.add('error');
        errorElement.textContent = message;
        errorElement.classList.add('visible');
    }

    // Clear error message
    function clearError(input, errorElement) {
        input.classList.remove('error');
        errorElement.textContent = '';
        errorElement.classList.remove('visible');
    }

    // Real-time validation on input
    emailInput.addEventListener('input', function() {
        if (this.value.trim() !== '' && !validateEmail(this.value)) {
            showError(this, emailError, 'Email không hợp lệ');
        } else {
            clearError(this, emailError);
        }
    });

    passwordInput.addEventListener('input', function() {
        if (this.value.trim() !== '' && this.value.length < 6) {
            showError(this, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự');
        } else {
            clearError(this, passwordError);
        }
    });

    // Toggle password visibility
    togglePasswordBtn.addEventListener('click', function() {
        const isPassword = passwordInput.type === 'password';
        
        passwordInput.type = isPassword ? 'text' : 'password';
        
        if (isPassword) {
            eyeIcon.style.display = 'none';
            eyeOffIcon.style.display = 'block';
            this.setAttribute('aria-label', 'Hide password');
            this.setAttribute('aria-pressed', 'true');
        } else {
            eyeIcon.style.display = 'block';
            eyeOffIcon.style.display = 'none';
            this.setAttribute('aria-label', 'Show password');
            this.setAttribute('aria-pressed', 'false');
        }
    });

    // Form submission
    loginForm.addEventListener('submit', function(e) {
        e.preventDefault();
        
        let isValid = true;
        const email = emailInput.value.trim();
        const password = passwordInput.value.trim();

        // Validate email
        if (email === '') {
            showError(emailInput, emailError, 'Vui lòng nhập email');
            isValid = false;
        } else if (!validateEmail(email)) {
            showError(emailInput, emailError, 'Email không hợp lệ');
            isValid = false;
        } else {
            clearError(emailInput, emailError);
        }

        // Validate password
        if (password === '') {
            showError(passwordInput, passwordError, 'Vui lòng nhập mật khẩu');
            isValid = false;
        } else if (password.length < 6) {
            showError(passwordInput, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự');
            isValid = false;
        } else {
            clearError(passwordInput, passwordError);
        }

        // If valid, show success state
        if (isValid) {
            submitBtn.disabled = true;
            submitBtn.textContent = 'Đang xử lý...';
            
            // Simulate login process
            setTimeout(function() {
                loginForm.style.display = 'none';
                successMessage.style.display = 'flex';
            }, 1000);
        }
    });

    // Clear errors on blur if field is empty
    emailInput.addEventListener('blur', function() {
        if (this.value.trim() === '') {
            clearError(this, emailError);
        }
    });

    passwordInput.addEventListener('blur', function() {
        if (this.value.trim() === '') {
            clearError(this, passwordError);
        }
    });
});
