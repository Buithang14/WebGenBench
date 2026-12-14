// Password toggle functionality
const toggleButtons = document.querySelectorAll('.toggle-password');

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
const passwordInput = document.getElementById('password');
const strengthFill = document.getElementById('strengthFill');
const strengthText = document.getElementById('strengthText');

passwordInput.addEventListener('input', function() {
    const password = this.value;
    let strength = 0;
    
    if (password.length >= 8) strength++;
    if (password.match(/[a-z]/) && password.match(/[A-Z]/)) strength++;
    if (password.match(/\d/)) strength++;
    if (password.match(/[^a-zA-Z\d]/)) strength++;
    
    strengthFill.className = 'strength-fill';
    strengthText.className = 'strength-text';
    
    if (password.length === 0) {
        strengthFill.style.width = '0%';
        strengthText.textContent = 'Mật khẩu yếu';
    } else if (strength <= 1) {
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

// Form validation
const form = document.getElementById('registrationForm');
const fullNameInput = document.getElementById('fullName');
const emailInput = document.getElementById('email');
const phoneInput = document.getElementById('phone');
const confirmPasswordInput = document.getElementById('confirmPassword');
const termsCheckbox = document.getElementById('terms');

// Validation functions
function validateFullName() {
    const value = fullNameInput.value.trim();
    const errorElement = document.getElementById('fullNameError');
    
    if (value === '') {
        showError(fullNameInput, errorElement, 'Vui lòng nhập họ và tên');
        return false;
    } else if (value.length < 2) {
        showError(fullNameInput, errorElement, 'Họ và tên phải có ít nhất 2 ký tự');
        return false;
    } else {
        showSuccess(fullNameInput, errorElement);
        return true;
    }
}

function validateEmail() {
    const value = emailInput.value.trim();
    const errorElement = document.getElementById('emailError');
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    
    if (value === '') {
        showError(emailInput, errorElement, 'Vui lòng nhập email');
        return false;
    } else if (!emailRegex.test(value)) {
        showError(emailInput, errorElement, 'Email không hợp lệ');
        return false;
    } else {
        showSuccess(emailInput, errorElement);
        return true;
    }
}

function validatePhone() {
    const value = phoneInput.value.trim();
    const errorElement = document.getElementById('phoneError');
    const phoneRegex = /(84|0[3|5|7|8|9])+([0-9]{8})\b/;
    
    if (value === '') {
        showError(phoneInput, errorElement, 'Vui lòng nhập số điện thoại');
        return false;
    } else if (!phoneRegex.test(value)) {
        showError(phoneInput, errorElement, 'Số điện thoại không hợp lệ');
        return false;
    } else {
        showSuccess(phoneInput, errorElement);
        return true;
    }
}

function validatePassword() {
    const value = passwordInput.value;
    const errorElement = document.getElementById('passwordError');
    
    if (value === '') {
        showError(passwordInput, errorElement, 'Vui lòng nhập mật khẩu');
        return false;
    } else if (value.length < 8) {
        showError(passwordInput, errorElement, 'Mật khẩu phải có ít nhất 8 ký tự');
        return false;
    } else {
        showSuccess(passwordInput, errorElement);
        return true;
    }
}

function validateConfirmPassword() {
    const password = passwordInput.value;
    const confirmPassword = confirmPasswordInput.value;
    const errorElement = document.getElementById('confirmPasswordError');
    
    if (confirmPassword === '') {
        showError(confirmPasswordInput, errorElement, 'Vui lòng xác nhận mật khẩu');
        return false;
    } else if (password !== confirmPassword) {
        showError(confirmPasswordInput, errorElement, 'Mật khẩu xác nhận không khớp');
        return false;
    } else {
        showSuccess(confirmPasswordInput, errorElement);
        return true;
    }
}

function validateTerms() {
    const errorElement = document.getElementById('termsError');
    
    if (!termsCheckbox.checked) {
        errorElement.textContent = 'Vui lòng đồng ý với Điều khoản dịch vụ và Chính sách quyền riêng tư';
        return false;
    } else {
        errorElement.textContent = '';
        return true;
    }
}

function showError(input, errorElement, message) {
    input.classList.add('error');
    input.classList.remove('success');
    errorElement.textContent = message;
}

function showSuccess(input, errorElement) {
    input.classList.remove('error');
    input.classList.add('success');
    errorElement.textContent = '';
}

// Real-time validation
fullNameInput.addEventListener('blur', validateFullName);
emailInput.addEventListener('blur', validateEmail);
phoneInput.addEventListener('blur', validatePhone);
passwordInput.addEventListener('blur', validatePassword);
confirmPasswordInput.addEventListener('blur', validateConfirmPassword);

// Clear error on input
fullNameInput.addEventListener('input', function() {
    this.classList.remove('error');
    document.getElementById('fullNameError').textContent = '';
});

emailInput.addEventListener('input', function() {
    this.classList.remove('error');
    document.getElementById('emailError').textContent = '';
});

phoneInput.addEventListener('input', function() {
    this.classList.remove('error');
    document.getElementById('phoneError').textContent = '';
});

passwordInput.addEventListener('input', function() {
    this.classList.remove('error');
    document.getElementById('passwordError').textContent = '';
});

confirmPasswordInput.addEventListener('input', function() {
    this.classList.remove('error');
    document.getElementById('confirmPasswordError').textContent = '';
});

termsCheckbox.addEventListener('change', function() {
    document.getElementById('termsError').textContent = '';
});

// Form submission
form.addEventListener('submit', function(e) {
    e.preventDefault();
    
    const isFullNameValid = validateFullName();
    const isEmailValid = validateEmail();
    const isPhoneValid = validatePhone();
    const isPasswordValid = validatePassword();
    const isConfirmPasswordValid = validateConfirmPassword();
    const isTermsValid = validateTerms();
    
    if (isFullNameValid && isEmailValid && isPhoneValid && isPasswordValid && isConfirmPasswordValid && isTermsValid) {
        // Form is valid, show success message
        alert('Đăng ký thành công! Chào mừng bạn đến với WebGenBench.');
        form.reset();
        
        // Reset password strength indicator
        strengthFill.className = 'strength-fill';
        strengthFill.style.width = '0%';
        strengthText.className = 'strength-text';
        strengthText.textContent = 'Mật khẩu yếu';
        
        // Reset input classes
        document.querySelectorAll('.form-group input').forEach(input => {
            input.classList.remove('success', 'error');
        });
        
        // Reset password toggle icons
        toggleButtons.forEach(button => {
            const eyeIcon = button.querySelector('.eye-icon');
            const eyeOffIcon = button.querySelector('.eye-off-icon');
            eyeIcon.style.display = 'block';
            eyeOffIcon.style.display = 'none';
        });
    }
});
