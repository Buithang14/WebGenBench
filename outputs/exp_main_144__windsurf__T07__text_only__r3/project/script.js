// Multi-step Checkout Wizard JavaScript

let currentStep = 1;
const totalSteps = 3;

// DOM Elements
const steps = document.querySelectorAll('.step');
const stepContents = document.querySelectorAll('.step-content');
const stepLines = document.querySelectorAll('.step-line');
const prevBtn = document.getElementById('prevBtn');
const nextBtn = document.getElementById('nextBtn');
const navigationButtons = document.getElementById('navigationButtons');

// Payment method elements
const paymentRadios = document.querySelectorAll('input[name="paymentMethod"]');
const creditCardForm = document.getElementById('creditCardForm');
const eWalletForm = document.getElementById('eWalletForm');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    updateStepper();
    setupPaymentMethodListeners();
    setupCardNumberFormatting();
    setupExpiryDateFormatting();
});

// Update stepper UI
function updateStepper() {
    steps.forEach((step, index) => {
        const stepNum = index + 1;
        step.classList.remove('active', 'completed');
        
        if (stepNum === currentStep) {
            step.classList.add('active');
        } else if (stepNum < currentStep) {
            step.classList.add('completed');
        }
    });

    // Update step lines
    stepLines.forEach((line, index) => {
        if (index < currentStep - 1) {
            line.classList.add('completed');
        } else {
            line.classList.remove('completed');
        }
    });

    // Show current step content
    stepContents.forEach((content, index) => {
        const stepNum = index + 1;
        if (stepNum === currentStep) {
            content.classList.add('active');
        } else {
            content.classList.remove('active');
        }
    });

    // Update navigation buttons
    prevBtn.disabled = currentStep === 1;
    
    if (currentStep === totalSteps) {
        nextBtn.textContent = 'Hoàn tất';
        navigationButtons.style.display = 'none';
    } else if (currentStep === totalSteps - 1) {
        nextBtn.textContent = 'Đặt hàng';
    } else {
        nextBtn.textContent = 'Tiếp tục';
    }
}

// Payment method change listeners
function setupPaymentMethodListeners() {
    paymentRadios.forEach(radio => {
        radio.addEventListener('change', (e) => {
            const method = e.target.value;
            
            // Hide all payment forms
            creditCardForm.classList.add('hidden');
            eWalletForm.classList.add('hidden');
            
            // Show selected form
            if (method === 'credit-card') {
                creditCardForm.classList.remove('hidden');
            } else if (method === 'e-wallet') {
                eWalletForm.classList.remove('hidden');
            }
            
            // Clear errors
            clearPaymentErrors();
        });
    });
}

// Card number formatting (add spaces every 4 digits)
function setupCardNumberFormatting() {
    const cardNumberInput = document.getElementById('cardNumber');
    
    cardNumberInput.addEventListener('input', (e) => {
        let value = e.target.value.replace(/\s/g, '').replace(/\D/g, '');
        let formattedValue = '';
        
        for (let i = 0; i < value.length; i++) {
            if (i > 0 && i % 4 === 0) {
                formattedValue += ' ';
            }
            formattedValue += value[i];
        }
        
        e.target.value = formattedValue;
    });
}

// Expiry date formatting (MM/YY)
function setupExpiryDateFormatting() {
    const expiryInput = document.getElementById('expiryDate');
    
    expiryInput.addEventListener('input', (e) => {
        let value = e.target.value.replace(/\D/g, '');
        
        if (value.length >= 2) {
            value = value.substring(0, 2) + '/' + value.substring(2);
        }
        
        e.target.value = value;
    });
}

// Clear payment form errors
function clearPaymentErrors() {
    const paymentInputs = document.querySelectorAll('#creditCardForm input, #eWalletForm input');
    paymentInputs.forEach(input => {
        input.classList.remove('error');
        const errorMsg = input.parentElement.querySelector('.error-message');
        if (errorMsg) {
            errorMsg.textContent = '';
        }
    });
}

// Validate Step 1 - Shipping Address
function validateStep1() {
    let isValid = true;
    
    const fullName = document.getElementById('fullName');
    const phone = document.getElementById('phone');
    const address = document.getElementById('address');
    
    // Validate full name
    if (!fullName.value.trim()) {
        setError(fullName, 'Vui lòng nhập họ tên');
        isValid = false;
    } else if (fullName.value.trim().length < 2) {
        setError(fullName, 'Họ tên phải có ít nhất 2 ký tự');
        isValid = false;
    } else {
        clearError(fullName);
    }
    
    // Validate phone
    const phoneRegex = /(84|0[3|5|7|8|9])+([0-9]{8})\b/;
    if (!phone.value.trim()) {
        setError(phone, 'Vui lòng nhập số điện thoại');
        isValid = false;
    } else if (!phoneRegex.test(phone.value.trim())) {
        setError(phone, 'Số điện thoại không hợp lệ');
        isValid = false;
    } else {
        clearError(phone);
    }
    
    // Validate address
    if (!address.value.trim()) {
        setError(address, 'Vui lòng nhập địa chỉ nhận hàng');
        isValid = false;
    } else if (address.value.trim().length < 5) {
        setError(address, 'Địa chỉ phải có ít nhất 5 ký tự');
        isValid = false;
    } else {
        clearError(address);
    }
    
    return isValid;
}

// Validate Step 2 - Payment
function validateStep2() {
    let isValid = true;
    const selectedPayment = document.querySelector('input[name="paymentMethod"]:checked').value;
    
    if (selectedPayment === 'credit-card') {
        isValid = validateCreditCard();
    } else if (selectedPayment === 'e-wallet') {
        isValid = validateEWallet();
    }
    // COD doesn't require additional validation
    
    return isValid;
}

// Validate credit card form
function validateCreditCard() {
    let isValid = true;
    
    const cardNumber = document.getElementById('cardNumber');
    const expiryDate = document.getElementById('expiryDate');
    const cvv = document.getElementById('cvv');
    const cardName = document.getElementById('cardName');
    
    // Validate card number (16 digits)
    const cardNumValue = cardNumber.value.replace(/\s/g, '');
    if (!cardNumValue) {
        setError(cardNumber, 'Vui lòng nhập số thẻ');
        isValid = false;
    } else if (cardNumValue.length !== 16 || !/^\d+$/.test(cardNumValue)) {
        setError(cardNumber, 'Số thẻ phải có 16 chữ số');
        isValid = false;
    } else {
        clearError(cardNumber);
    }
    
    // Validate expiry date (MM/YY)
    if (!expiryDate.value) {
        setError(expiryDate, 'Vui lòng nhập ngày hết hạn');
        isValid = false;
    } else if (!/^(0[1-9]|1[0-2])\/\d{2}$/.test(expiryDate.value)) {
        setError(expiryDate, 'Định dạng MM/YY không hợp lệ');
        isValid = false;
    } else {
        clearError(expiryDate);
    }
    
    // Validate CVV (3-4 digits)
    if (!cvv.value) {
        setError(cvv, 'Vui lòng nhập CVV');
        isValid = false;
    } else if (!/^\d{3,4}$/.test(cvv.value)) {
        setError(cvv, 'CVV phải có 3-4 chữ số');
        isValid = false;
    } else {
        clearError(cvv);
    }
    
    // Validate card name
    if (!cardName.value.trim()) {
        setError(cardName, 'Vui lòng nhập tên trên thẻ');
        isValid = false;
    } else if (cardName.value.trim().length < 2) {
        setError(cardName, 'Tên trên thẻ không hợp lệ');
        isValid = false;
    } else {
        clearError(cardName);
    }
    
    return isValid;
}

// Validate e-wallet form
function validateEWallet() {
    let isValid = true;
    
    const walletType = document.getElementById('walletType');
    const walletPhone = document.getElementById('walletPhone');
    
    // Validate wallet type
    if (!walletType.value) {
        setError(walletType, 'Vui lòng chọn loại ví điện tử');
        isValid = false;
    } else {
        clearError(walletType);
    }
    
    // Validate wallet phone
    const phoneRegex = /(84|0[3|5|7|8|9])+([0-9]{8})\b/;
    if (!walletPhone.value.trim()) {
        setError(walletPhone, 'Vui lòng nhập số điện thoại');
        isValid = false;
    } else if (!phoneRegex.test(walletPhone.value.trim())) {
        setError(walletPhone, 'Số điện thoại không hợp lệ');
        isValid = false;
    } else {
        clearError(walletPhone);
    }
    
    return isValid;
}

// Set error on input
function setError(input, message) {
    input.classList.add('error');
    const errorMsg = input.parentElement.querySelector('.error-message');
    if (errorMsg) {
        errorMsg.textContent = message;
    }
}

// Clear error from input
function clearError(input) {
    input.classList.remove('error');
    const errorMsg = input.parentElement.querySelector('.error-message');
    if (errorMsg) {
        errorMsg.textContent = '';
    }
}

// Next button click handler
nextBtn.addEventListener('click', () => {
    let isValid = false;
    
    if (currentStep === 1) {
        isValid = validateStep1();
    } else if (currentStep === 2) {
        isValid = validateStep2();
    }
    
    if (isValid) {
        if (currentStep < totalSteps) {
            currentStep++;
            updateStepper();
            
            if (currentStep === totalSteps) {
                populateOrderSummary();
            }
        }
    }
});

// Previous button click handler
prevBtn.addEventListener('click', () => {
    if (currentStep > 1) {
        currentStep--;
        updateStepper();
    }
});

// Populate order summary on completion
function populateOrderSummary() {
    const fullName = document.getElementById('fullName').value;
    const phone = document.getElementById('phone').value;
    const address = document.getElementById('address').value;
    const selectedPayment = document.querySelector('input[name="paymentMethod"]:checked').value;
    
    let paymentText = '';
    switch (selectedPayment) {
        case 'credit-card':
            paymentText = 'Thẻ tín dụng';
            break;
        case 'e-wallet':
            paymentText = 'Ví điện tử';
            break;
        case 'cod':
            paymentText = 'COD (Thanh toán khi nhận hàng)';
            break;
    }
    
    // Generate random order ID
    const orderId = '#ORD-' + Date.now().toString().slice(-8);
    
    document.getElementById('orderId').textContent = orderId;
    document.getElementById('summaryName').textContent = fullName;
    document.getElementById('summaryPhone').textContent = phone;
    document.getElementById('summaryAddress').textContent = address;
    document.getElementById('summaryPayment').textContent = paymentText;
}

// Clear errors on input
document.querySelectorAll('input, textarea, select').forEach(input => {
    input.addEventListener('input', () => {
        if (input.classList.contains('error')) {
            clearError(input);
        }
    });
});
