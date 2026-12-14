document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('registrationForm');
    const fullName = document.getElementById('fullName');
    const email = document.getElementById('email');
    const phone = document.getElementById('phone');
    const password = document.getElementById('password');
    const confirmPassword = document.getElementById('confirmPassword');
    const terms = document.getElementById('terms');
    const toggleButtons = document.querySelectorAll('.toggle-password');
    const strengthFill = document.getElementById('strengthFill');
    const strengthText = document.getElementById('strengthText');

    // Password toggle functionality
    toggleButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const input = document.getElementById(targetId);
            
            if (input.type === 'password') {
                input.type = 'text';
                this.classList.add('active');
            } else {
                input.type = 'password';
                this.classList.remove('active');
            }
        });
    });

    // Password strength indicator
    password.addEventListener('input', function() {
        const value = this.value;
        const strength = checkPasswordStrength(value);
        
        strengthFill.className = 'strength-fill';
        
        if (value.length === 0) {
            strengthFill.style.width = '0%';
            strengthText.textContent = '';
        } else if (strength < 2) {
            strengthFill.classList.add('weak');
            strengthText.textContent = 'Mật khẩu yếu';
        } else if (strength < 4) {
            strengthFill.classList.add('medium');
            strengthText.textContent = 'Mật khẩu trung bình';
        } else {
            strengthFill.classList.add('strong');
            strengthText.textContent = 'Mật khẩu mạnh';
        }
    });

    // Form validation
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        let isValid = true;
        
        // Clear previous errors
        clearErrors();
        
        // Validate Full Name
        if (fullName.value.trim() === '') {
            showError(fullName, 'fullNameError', 'Vui lòng nhập họ và tên');
            isValid = false;
        } else {
            showSuccess(fullName);
        }
        
        // Validate Email
        if (email.value.trim() === '') {
            showError(email, 'emailError', 'Vui lòng nhập email');
            isValid = false;
        } else if (!isValidEmail(email.value)) {
            showError(email, 'emailError', 'Email không hợp lệ');
            isValid = false;
        } else {
            showSuccess(email);
        }
        
        // Validate Phone
        if (phone.value.trim() === '') {
            showError(phone, 'phoneError', 'Vui lòng nhập số điện thoại');
            isValid = false;
        } else if (!isValidPhone(phone.value)) {
            showError(phone, 'phoneError', 'Số điện thoại không hợp lệ');
            isValid = false;
        } else {
            showSuccess(phone);
        }
        
        // Validate Password
        if (password.value === '') {
            showError(password, 'passwordError', 'Vui lòng nhập mật khẩu');
            isValid = false;
        } else if (password.value.length < 8) {
            showError(password, 'passwordError', 'Mật khẩu phải có ít nhất 8 ký tự');
            isValid = false;
        } else {
            showSuccess(password);
        }
        
        // Validate Confirm Password
        if (confirmPassword.value === '') {
            showError(confirmPassword, 'confirmPasswordError', 'Vui lòng xác nhận mật khẩu');
            isValid = false;
        } else if (confirmPassword.value !== password.value) {
            showError(confirmPassword, 'confirmPasswordError', 'Mật khẩu xác nhận không khớp');
            isValid = false;
        } else {
            showSuccess(confirmPassword);
        }
        
        // Validate Terms
        if (!terms.checked) {
            showError(terms, 'termsError', 'Vui lòng đồng ý với điều khoản dịch vụ');
            isValid = false;
        }
        
        if (isValid) {
            // Form is valid - submit or show success message
            alert('Đăng ký thành công!');
            form.reset();
            clearErrors();
            strengthFill.style.width = '0%';
            strengthText.textContent = '';
        }
    });

    // Real-time validation on blur
    fullName.addEventListener('blur', function() {
        if (this.value.trim() !== '') {
            showSuccess(this);
            clearError(this, 'fullNameError');
        }
    });

    email.addEventListener('blur', function() {
        if (this.value.trim() !== '' && isValidEmail(this.value)) {
            showSuccess(this);
            clearError(this, 'emailError');
        }
    });

    phone.addEventListener('blur', function() {
        if (this.value.trim() !== '' && isValidPhone(this.value)) {
            showSuccess(this);
            clearError(this, 'phoneError');
        }
    });

    password.addEventListener('blur', function() {
        if (this.value !== '' && this.value.length >= 8) {
            showSuccess(this);
            clearError(this, 'passwordError');
        }
    });

    confirmPassword.addEventListener('blur', function() {
        if (this.value !== '' && this.value === password.value) {
            showSuccess(this);
            clearError(this, 'confirmPasswordError');
        }
    });

    terms.addEventListener('change', function() {
        if (this.checked) {
            clearError(this, 'termsError');
        }
    });

    // Helper functions
    function showError(input, errorId, message) {
        const errorElement = document.getElementById(errorId);
        errorElement.textContent = message;
        input.classList.add('error');
        input.classList.remove('success');
    }

    function showSuccess(input) {
        input.classList.add('success');
        input.classList.remove('error');
    }

    function clearError(input, errorId) {
        const errorElement = document.getElementById(errorId);
        errorElement.textContent = '';
    }

    function clearErrors() {
        const errorMessages = document.querySelectorAll('.error-message');
        errorMessages.forEach(el => el.textContent = '');
        
        const inputs = form.querySelectorAll('input');
        inputs.forEach(input => {
            input.classList.remove('error', 'success');
        });
    }

    function isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    function isValidPhone(phone) {
        const phoneRegex = /^[0-9]{10,15}$/;
        return phoneRegex.test(phone.replace(/[\s\-\(\)]/g, ''));
    }

    function checkPasswordStrength(password) {
        let strength = 0;
        
        if (password.length >= 8) strength++;
        if (password.length >= 12) strength++;
        if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^a-zA-Z0-9]/.test(password)) strength++;
        
        return strength;
    }
});
