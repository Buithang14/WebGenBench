document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('registrationForm');
    const fullName = document.getElementById('fullName');
    const email = document.getElementById('email');
    const phone = document.getElementById('phone');
    const password = document.getElementById('password');
    const confirmPassword = document.getElementById('confirmPassword');
    const terms = document.getElementById('terms');
    const successMessage = document.getElementById('successMessage');
    const togglePasswordButtons = document.querySelectorAll('.toggle-password');

    // Toggle password visibility
    togglePasswordButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const targetInput = document.getElementById(targetId);
            const eyeIcon = this.querySelector('.eye-icon');
            const eyeOffIcon = this.querySelector('.eye-off-icon');

            if (targetInput.type === 'password') {
                targetInput.type = 'text';
                eyeIcon.style.display = 'none';
                eyeOffIcon.style.display = 'block';
            } else {
                targetInput.type = 'password';
                eyeIcon.style.display = 'block';
                eyeOffIcon.style.display = 'none';
            }
        });
    });

    // Validate email format
    function isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    // Validate phone number (Vietnam format)
    function isValidPhone(phone) {
        const phoneRegex = /(84|0[3|5|7|8|9])+([0-9]{8})\b/;
        return phoneRegex.test(phone);
    }

    // Show error message
    function showError(inputId, message) {
        const errorElement = document.getElementById(inputId + 'Error');
        const inputElement = document.getElementById(inputId);
        
        if (errorElement) {
            errorElement.textContent = message;
        }
        if (inputElement) {
            inputElement.classList.add('error');
            inputElement.classList.remove('success');
        }
    }

    // Clear error message
    function clearError(inputId) {
        const errorElement = document.getElementById(inputId + 'Error');
        const inputElement = document.getElementById(inputId);
        
        if (errorElement) {
            errorElement.textContent = '';
        }
        if (inputElement) {
            inputElement.classList.remove('error');
        }
    }

    // Show success state
    function showSuccess(inputId) {
        const inputElement = document.getElementById(inputId);
        if (inputElement) {
            inputElement.classList.remove('error');
            inputElement.classList.add('success');
        }
    }

    // Validate full name
    function validateFullName() {
        const value = fullName.value.trim();
        if (value === '') {
            showError('fullName', 'Vui lòng nhập họ và tên');
            return false;
        } else if (value.length < 2) {
            showError('fullName', 'Họ và tên phải có ít nhất 2 ký tự');
            return false;
        } else {
            clearError('fullName');
            showSuccess('fullName');
            return true;
        }
    }

    // Validate email
    function validateEmail() {
        const value = email.value.trim();
        if (value === '') {
            showError('email', 'Vui lòng nhập email');
            return false;
        } else if (!isValidEmail(value)) {
            showError('email', 'Email không đúng định dạng');
            return false;
        } else {
            clearError('email');
            showSuccess('email');
            return true;
        }
    }

    // Validate phone
    function validatePhone() {
        const value = phone.value.trim();
        if (value === '') {
            showError('phone', 'Vui lòng nhập số điện thoại');
            return false;
        } else if (!isValidPhone(value)) {
            showError('phone', 'Số điện thoại không đúng định dạng');
            return false;
        } else {
            clearError('phone');
            showSuccess('phone');
            return true;
        }
    }

    // Validate password
    function validatePassword() {
        const value = password.value;
        if (value === '') {
            showError('password', 'Vui lòng nhập mật khẩu');
            return false;
        } else if (value.length < 8) {
            showError('password', 'Mật khẩu phải có ít nhất 8 ký tự');
            return false;
        } else {
            clearError('password');
            showSuccess('password');
            return true;
        }
    }

    // Validate confirm password
    function validateConfirmPassword() {
        const value = confirmPassword.value;
        const passwordValue = password.value;
        
        if (value === '') {
            showError('confirmPassword', 'Vui lòng xác nhận mật khẩu');
            return false;
        } else if (value !== passwordValue) {
            showError('confirmPassword', 'Mật khẩu xác nhận không khớp');
            return false;
        } else {
            clearError('confirmPassword');
            showSuccess('confirmPassword');
            return true;
        }
    }

    // Validate terms checkbox
    function validateTerms() {
        if (!terms.checked) {
            showError('terms', 'Vui lòng đồng ý với điều khoản dịch vụ');
            return false;
        } else {
            clearError('terms');
            return true;
        }
    }

    // Real-time validation
    fullName.addEventListener('blur', validateFullName);
    email.addEventListener('blur', validateEmail);
    phone.addEventListener('blur', validatePhone);
    password.addEventListener('blur', validatePassword);
    confirmPassword.addEventListener('blur', validateConfirmPassword);
    terms.addEventListener('change', validateTerms);

    // Re-validate confirm password when password changes
    password.addEventListener('input', function() {
        if (confirmPassword.value !== '') {
            validateConfirmPassword();
        }
    });

    // Form submission
    form.addEventListener('submit', function(e) {
        e.preventDefault();

        // Validate all fields
        const isFullNameValid = validateFullName();
        const isEmailValid = validateEmail();
        const isPhoneValid = validatePhone();
        const isPasswordValid = validatePassword();
        const isConfirmPasswordValid = validateConfirmPassword();
        const isTermsValid = validateTerms();

        // Check if all validations pass
        if (isFullNameValid && isEmailValid && isPhoneValid && 
            isPasswordValid && isConfirmPasswordValid && isTermsValid) {
            
            // Show success message
            successMessage.classList.add('show');
            
            // Disable submit button
            const submitBtn = form.querySelector('.submit-btn');
            submitBtn.disabled = true;
            submitBtn.textContent = 'Đang xử lý...';

            // Simulate form submission (replace with actual API call)
            setTimeout(function() {
                submitBtn.textContent = 'Đăng Ký Thành Công!';
                submitBtn.style.background = 'linear-gradient(135deg, #10b981 0%, #059669 100%)';
                
                // Reset form after delay
                setTimeout(function() {
                    form.reset();
                    successMessage.classList.remove('show');
                    submitBtn.disabled = false;
                    submitBtn.textContent = 'Đăng Ký Ngay';
                    submitBtn.style.background = 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)';
                    
                    // Remove success classes
                    document.querySelectorAll('.form-group input').forEach(input => {
                        input.classList.remove('success');
                    });
                }, 3000);
            }, 1500);
        }
    });
});
