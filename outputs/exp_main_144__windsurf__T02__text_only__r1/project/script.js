document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('registrationForm');
    const togglePasswordButtons = document.querySelectorAll('.toggle-password');

    // Toggle password visibility
    togglePasswordButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const passwordInput = document.getElementById(targetId);
            const eyeIcon = this.querySelector('.eye-icon');
            const eyeOffIcon = this.querySelector('.eye-off-icon');

            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                eyeIcon.style.display = 'none';
                eyeOffIcon.style.display = 'block';
            } else {
                passwordInput.type = 'password';
                eyeIcon.style.display = 'block';
                eyeOffIcon.style.display = 'none';
            }
        });
    });

    // Form validation
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        let isValid = true;

        // Reset all error states
        resetErrors();

        // Validate Full Name
        const fullName = document.getElementById('fullName');
        if (!fullName.value.trim()) {
            showError('fullName', 'Vui lòng nhập họ và tên');
            isValid = false;
        }

        // Validate Email
        const email = document.getElementById('email');
        if (!email.value.trim()) {
            showError('email', 'Vui lòng nhập email');
            isValid = false;
        } else if (!isValidEmail(email.value)) {
            showError('email', 'Email không đúng định dạng');
            isValid = false;
        }

        // Validate Phone
        const phone = document.getElementById('phone');
        if (!phone.value.trim()) {
            showError('phone', 'Vui lòng nhập số điện thoại');
            isValid = false;
        } else if (!isValidPhone(phone.value)) {
            showError('phone', 'Số điện thoại không đúng định dạng');
            isValid = false;
        }

        // Validate Password
        const password = document.getElementById('password');
        if (!password.value) {
            showError('password', 'Vui lòng nhập mật khẩu');
            isValid = false;
        } else if (password.value.length < 8) {
            showError('password', 'Mật khẩu phải có ít nhất 8 ký tự');
            isValid = false;
        }

        // Validate Confirm Password
        const confirmPassword = document.getElementById('confirmPassword');
        if (!confirmPassword.value) {
            showError('confirmPassword', 'Vui lòng xác nhận mật khẩu');
            isValid = false;
        } else if (confirmPassword.value !== password.value) {
            showError('confirmPassword', 'Mật khẩu xác nhận không khớp');
            isValid = false;
        }

        // Validate Terms checkbox
        const terms = document.getElementById('terms');
        if (!terms.checked) {
            showError('terms', 'Vui lòng đồng ý với Điều khoản dịch vụ và Chính sách quyền riêng tư');
            isValid = false;
        }

        // If form is valid, submit
        if (isValid) {
            alert('Đăng ký thành công!');
            form.reset();
            resetErrors();
        }
    });

    // Real-time validation for better UX
    const inputs = form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"], input[type="password"]');
    inputs.forEach(input => {
        input.addEventListener('blur', function() {
            validateField(this);
        });

        input.addEventListener('input', function() {
            // Clear error when user starts typing
            this.classList.remove('error');
            this.classList.add('success');
            const errorElement = document.getElementById(this.id + 'Error');
            if (errorElement) {
                errorElement.classList.remove('show');
                errorElement.textContent = '';
            }
        });
    });

    // Validate terms checkbox on change
    const termsCheckbox = document.getElementById('terms');
    termsCheckbox.addEventListener('change', function() {
        const errorElement = document.getElementById('termsError');
        if (this.checked) {
            errorElement.classList.remove('show');
            errorElement.textContent = '';
        }
    });

    function validateField(input) {
        const id = input.id;
        const value = input.value.trim();

        switch(id) {
            case 'fullName':
                if (!value) {
                    showError(id, 'Vui lòng nhập họ và tên');
                } else {
                    showSuccess(id);
                }
                break;
            case 'email':
                if (!value) {
                    showError(id, 'Vui lòng nhập email');
                } else if (!isValidEmail(value)) {
                    showError(id, 'Email không đúng định dạng');
                } else {
                    showSuccess(id);
                }
                break;
            case 'phone':
                if (!value) {
                    showError(id, 'Vui lòng nhập số điện thoại');
                } else if (!isValidPhone(value)) {
                    showError(id, 'Số điện thoại không đúng định dạng');
                } else {
                    showSuccess(id);
                }
                break;
            case 'password':
                if (!value) {
                    showError(id, 'Vui lòng nhập mật khẩu');
                } else if (value.length < 8) {
                    showError(id, 'Mật khẩu phải có ít nhất 8 ký tự');
                } else {
                    showSuccess(id);
                }
                break;
            case 'confirmPassword':
                const password = document.getElementById('password').value;
                if (!value) {
                    showError(id, 'Vui lòng xác nhận mật khẩu');
                } else if (value !== password) {
                    showError(id, 'Mật khẩu xác nhận không khớp');
                } else {
                    showSuccess(id);
                }
                break;
        }
    }

    function showError(fieldId, message) {
        const input = document.getElementById(fieldId);
        const errorElement = document.getElementById(fieldId + 'Error');
        
        input.classList.remove('success');
        input.classList.add('error');
        errorElement.textContent = message;
        errorElement.classList.add('show');
    }

    function showSuccess(fieldId) {
        const input = document.getElementById(fieldId);
        const errorElement = document.getElementById(fieldId + 'Error');
        
        input.classList.remove('error');
        input.classList.add('success');
        errorElement.classList.remove('show');
        errorElement.textContent = '';
    }

    function resetErrors() {
        const inputs = form.querySelectorAll('input');
        const errorMessages = form.querySelectorAll('.error-message');
        
        inputs.forEach(input => {
            input.classList.remove('error', 'success');
        });
        
        errorMessages.forEach(error => {
            error.classList.remove('show');
            error.textContent = '';
        });
    }

    function isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    function isValidPhone(phone) {
        // Vietnamese phone number format: 10 or 11 digits, starting with 0
        const phoneRegex = /^(0[3|5|7|8|9])+([0-9]{8,9})$/;
        return phoneRegex.test(phone);
    }
});
