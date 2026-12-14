document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('registrationForm');
    const togglePasswordButtons = document.querySelectorAll('.toggle-password');

    // Toggle password visibility
    togglePasswordButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const passwordInput = document.getElementById(targetId);
            
            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                this.classList.add('show-password');
            } else {
                passwordInput.type = 'password';
                this.classList.remove('show-password');
            }
        });
    });

    // Form validation
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        let isValid = true;

        // Reset all errors
        clearAllErrors();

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
        } else if (!isValidEmail(email.value.trim())) {
            showError('email', 'Email không đúng định dạng');
            isValid = false;
        }

        // Validate Phone
        const phone = document.getElementById('phone');
        if (!phone.value.trim()) {
            showError('phone', 'Vui lòng nhập số điện thoại');
            isValid = false;
        } else if (!isValidPhone(phone.value.trim())) {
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

        // Validate Terms
        const terms = document.getElementById('terms');
        if (!terms.checked) {
            showError('terms', 'Vui lòng đồng ý với điều khoản dịch vụ');
            isValid = false;
        }

        if (isValid) {
            // Form is valid - submit or handle success
            alert('Đăng ký thành công!');
            form.reset();
        }
    });

    // Real-time validation on input
    const inputs = form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"], input[type="password"]');
    inputs.forEach(input => {
        input.addEventListener('blur', function() {
            validateField(this);
        });

        input.addEventListener('input', function() {
            if (this.classList.contains('error')) {
                validateField(this);
            }
        });
    });

    // Validate terms checkbox on change
    const termsCheckbox = document.getElementById('terms');
    termsCheckbox.addEventListener('change', function() {
        if (this.checked) {
            clearError('terms');
        }
    });

    function validateField(input) {
        const fieldId = input.id;
        
        switch(fieldId) {
            case 'fullName':
                if (!input.value.trim()) {
                    showError(fieldId, 'Vui lòng nhập họ và tên');
                } else {
                    clearError(fieldId);
                }
                break;
            case 'email':
                if (!input.value.trim()) {
                    showError(fieldId, 'Vui lòng nhập email');
                } else if (!isValidEmail(input.value.trim())) {
                    showError(fieldId, 'Email không đúng định dạng');
                } else {
                    clearError(fieldId);
                }
                break;
            case 'phone':
                if (!input.value.trim()) {
                    showError(fieldId, 'Vui lòng nhập số điện thoại');
                } else if (!isValidPhone(input.value.trim())) {
                    showError(fieldId, 'Số điện thoại không đúng định dạng');
                } else {
                    clearError(fieldId);
                }
                break;
            case 'password':
                if (!input.value) {
                    showError(fieldId, 'Vui lòng nhập mật khẩu');
                } else if (input.value.length < 8) {
                    showError(fieldId, 'Mật khẩu phải có ít nhất 8 ký tự');
                } else {
                    clearError(fieldId);
                }
                // Also validate confirm password if it has value
                const confirmPassword = document.getElementById('confirmPassword');
                if (confirmPassword.value) {
                    if (confirmPassword.value !== input.value) {
                        showError('confirmPassword', 'Mật khẩu xác nhận không khớp');
                    } else {
                        clearError('confirmPassword');
                    }
                }
                break;
            case 'confirmPassword':
                const password = document.getElementById('password');
                if (!input.value) {
                    showError(fieldId, 'Vui lòng xác nhận mật khẩu');
                } else if (input.value !== password.value) {
                    showError(fieldId, 'Mật khẩu xác nhận không khớp');
                } else {
                    clearError(fieldId);
                }
                break;
        }
    }

    function showError(fieldId, message) {
        const errorElement = document.getElementById(fieldId + 'Error');
        const inputElement = document.getElementById(fieldId);
        
        if (errorElement) {
            errorElement.textContent = message;
        }
        
        if (inputElement && inputElement.type !== 'checkbox') {
            inputElement.classList.add('error');
        }
    }

    function clearError(fieldId) {
        const errorElement = document.getElementById(fieldId + 'Error');
        const inputElement = document.getElementById(fieldId);
        
        if (errorElement) {
            errorElement.textContent = '';
        }
        
        if (inputElement && inputElement.type !== 'checkbox') {
            inputElement.classList.remove('error');
        }
    }

    function clearAllErrors() {
        const errorElements = document.querySelectorAll('.error-message');
        errorElements.forEach(el => el.textContent = '');
        
        const inputElements = document.querySelectorAll('input');
        inputElements.forEach(el => el.classList.remove('error'));
    }

    function isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    function isValidPhone(phone) {
        // Vietnamese phone number format: 10 or 11 digits, starting with 0
        const phoneRegex = /^(0[3-9][0-9]{8}|0[1-9][0-9]{8})$/;
        return phoneRegex.test(phone.replace(/\s/g, ''));
    }
});
