document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('registrationForm');
    const passwordInput = document.getElementById('password');
    const confirmPasswordInput = document.getElementById('confirmPassword');
    const toggleButtons = document.querySelectorAll('.toggle-password');

    // Toggle password visibility
    toggleButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const input = document.getElementById(targetId);
            const eyeIcon = this.querySelector('.eye-icon');
            const eyeOffIcon = this.querySelector('.eye-off-icon');

            if (input.type === 'password') {
                input.type = 'text';
                eyeIcon.style.display = 'none';
                eyeOffIcon.style.display = 'block';
            } else {
                input.type = 'password';
                eyeIcon.style.display = 'block';
                eyeOffIcon.style.display = 'none';
            }
        });
    });

    // Password strength indicator
    passwordInput.addEventListener('input', function() {
        const password = this.value;
        const strengthFill = document.getElementById('strengthFill');
        const strengthText = document.getElementById('strengthText');

        if (password.length === 0) {
            strengthFill.className = 'strength-fill';
            strengthText.className = 'strength-text';
            strengthText.textContent = '';
            return;
        }

        let strength = 0;
        if (password.length >= 8) strength++;
        if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength++;
        if (/\d/.test(password)) strength++;
        if (/[^a-zA-Z0-9]/.test(password)) strength++;

        strengthFill.className = 'strength-fill';
        strengthText.className = 'strength-text';

        if (strength <= 1) {
            strengthFill.classList.add('weak');
            strengthText.classList.add('weak');
            strengthText.textContent = 'Mật khẩu yếu';
        } else if (strength <= 2) {
            strengthFill.classList.add('medium');
            strengthText.classList.add('medium');
            strengthText.textContent = 'Mật khẩu trung bình';
        } else {
            strengthFill.classList.add('strong');
            strengthText.classList.add('strong');
            strengthText.textContent = 'Mật khẩu mạnh';
        }
    });

    // Clear error on input
    const inputs = form.querySelectorAll('input');
    inputs.forEach(input => {
        input.addEventListener('input', function() {
            clearError(this);
        });
    });

    function clearError(input) {
        const errorElement = document.getElementById(input.id + 'Error');
        if (errorElement) {
            errorElement.textContent = '';
        }
        input.classList.remove('error');
    }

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

    // Show error
    function showError(input, message) {
        const errorElement = document.getElementById(input.id + 'Error');
        if (errorElement) {
            errorElement.textContent = message;
        }
        input.classList.add('error');
        input.classList.remove('success');
    }

    // Show success
    function showSuccess(input) {
        input.classList.remove('error');
        input.classList.add('success');
    }

    // Form validation
    function validateForm() {
        let isValid = true;

        // Full Name validation
        const fullName = document.getElementById('fullName');
        if (fullName.value.trim() === '') {
            showError(fullName, 'Vui lòng nhập họ và tên');
            isValid = false;
        } else {
            showSuccess(fullName);
        }

        // Email validation
        const email = document.getElementById('email');
        if (email.value.trim() === '') {
            showError(email, 'Vui lòng nhập email');
            isValid = false;
        } else if (!isValidEmail(email.value.trim())) {
            showError(email, 'Email không đúng định dạng');
            isValid = false;
        } else {
            showSuccess(email);
        }

        // Phone validation
        const phone = document.getElementById('phone');
        if (phone.value.trim() === '') {
            showError(phone, 'Vui lòng nhập số điện thoại');
            isValid = false;
        } else if (!isValidPhone(phone.value.trim())) {
            showError(phone, 'Số điện thoại không đúng định dạng');
            isValid = false;
        } else {
            showSuccess(phone);
        }

        // Password validation
        const password = document.getElementById('password');
        if (password.value === '') {
            showError(password, 'Vui lòng nhập mật khẩu');
            isValid = false;
        } else if (password.value.length < 8) {
            showError(password, 'Mật khẩu phải có ít nhất 8 ký tự');
            isValid = false;
        } else {
            showSuccess(password);
        }

        // Confirm Password validation
        const confirmPassword = document.getElementById('confirmPassword');
        if (confirmPassword.value === '') {
            showError(confirmPassword, 'Vui lòng xác nhận mật khẩu');
            isValid = false;
        } else if (confirmPassword.value !== password.value) {
            showError(confirmPassword, 'Mật khẩu xác nhận không khớp');
            isValid = false;
        } else {
            showSuccess(confirmPassword);
        }

        // Terms validation
        const terms = document.getElementById('terms');
        const termsError = document.getElementById('termsError');
        if (!terms.checked) {
            termsError.textContent = 'Vui lòng đồng ý với Điều khoản dịch vụ và Chính sách quyền riêng tư';
            isValid = false;
        } else {
            termsError.textContent = '';
        }

        return isValid;
    }

    // Form submission
    form.addEventListener('submit', function(e) {
        e.preventDefault();

        if (validateForm()) {
            // Show success message
            const submitButton = form.querySelector('.btn-register');
            const originalText = submitButton.textContent;
            
            submitButton.disabled = true;
            submitButton.textContent = 'Đang xử lý...';

            setTimeout(() => {
                alert('Đăng ký thành công!');
                form.reset();
                submitButton.disabled = false;
                submitButton.textContent = originalText;
                
                // Reset password strength indicator
                const strengthFill = document.getElementById('strengthFill');
                const strengthText = document.getElementById('strengthText');
                strengthFill.className = 'strength-fill';
                strengthText.className = 'strength-text';
                strengthText.textContent = '';
                
                // Reset success classes
                inputs.forEach(input => {
                    input.classList.remove('success');
                });
            }, 1500);
        }
    });
});
