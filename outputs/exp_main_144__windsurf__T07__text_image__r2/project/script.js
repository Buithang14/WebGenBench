// Multi-step Checkout Wizard JavaScript

let currentStep = 1;
const totalSteps = 3;

// DOM Elements
const steps = document.querySelectorAll('.step');
const stepContents = document.querySelectorAll('.step-content');
const backBtn = document.getElementById('backBtn');
const continueBtn = document.getElementById('continueBtn');
const formActions = document.getElementById('formActions');
const shippingForm = document.getElementById('shippingForm');
const paymentForm = document.getElementById('paymentForm');
const cardDetails = document.getElementById('cardDetails');
const paymentMethodInputs = document.querySelectorAll('input[name="paymentMethod"]');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    updateStepper();
    setupPaymentMethodListeners();
    setupCardNumberFormatting();
    setupCardExpiryFormatting();
});

// Update stepper UI
function updateStepper() {
    steps.forEach((step, index) => {
        const stepNumber = index + 1;
        step.classList.remove('active', 'completed');
        
        if (stepNumber === currentStep) {
            step.classList.add('active');
        } else if (stepNumber < currentStep) {
            step.classList.add('completed');
            step.querySelector('.step-number').textContent = '✓';
        } else {
            step.querySelector('.step-number').textContent = stepNumber;
        }
    });

    // Update step content visibility
    stepContents.forEach((content, index) => {
        const stepNumber = index + 1;
        if (stepNumber === currentStep) {
            content.classList.add('active');
        } else {
            content.classList.remove('active');
        }
    });

    // Update button states
    backBtn.disabled = currentStep === 1 || currentStep === 3;
    
    if (currentStep === 3) {
        formActions.classList.add('hidden');
        continueBtn.style.display = 'none';
    } else {
        formActions.classList.remove('hidden');
        continueBtn.style.display = 'block';
        continueBtn.textContent = currentStep === 2 ? 'Đặt hàng →' : 'Tiếp tục →';
    }
}

// Validate shipping form
function validateShippingForm() {
    let isValid = true;
    const requiredFields = shippingForm.querySelectorAll('[required]');
    
    requiredFields.forEach(field => {
        removeError(field);
        
        if (!field.value.trim()) {
            showError(field, 'Trường này không được để trống');
            isValid = false;
        }
    });

    // Validate phone number
    const phone = document.getElementById('phone');
    if (phone.value && !/^[0-9]{10,11}$/.test(phone.value.replace(/\s/g, ''))) {
        showError(phone, 'Số điện thoại không hợp lệ (10-11 số)');
        isValid = false;
    }

    // Validate postal code
    const postalCode = document.getElementById('postalCode');
    if (postalCode.value && !/^[0-9]{5,6}$/.test(postalCode.value.replace(/\s/g, ''))) {
        showError(postalCode, 'Mã bưu chính không hợp lệ');
        isValid = false;
    }

    return isValid;
}

// Validate payment form
function validatePaymentForm() {
    let isValid = true;
    const selectedPayment = document.querySelector('input[name="paymentMethod"]:checked').value;

    if (selectedPayment === 'card') {
        const cardNumber = document.getElementById('cardNumber');
        const cardExpiry = document.getElementById('cardExpiry');
        const cardCvv = document.getElementById('cardCvv');
        const cardName = document.getElementById('cardName');

        [cardNumber, cardExpiry, cardCvv, cardName].forEach(field => {
            removeError(field);
        });

        if (!cardNumber.value.trim()) {
            showError(cardNumber, 'Vui lòng nhập số thẻ');
            isValid = false;
        } else if (cardNumber.value.replace(/\s/g, '').length < 16) {
            showError(cardNumber, 'Số thẻ không hợp lệ');
            isValid = false;
        }

        if (!cardExpiry.value.trim()) {
            showError(cardExpiry, 'Vui lòng nhập ngày hết hạn');
            isValid = false;
        } else if (!/^(0[1-9]|1[0-2])\/\d{2}$/.test(cardExpiry.value)) {
            showError(cardExpiry, 'Định dạng MM/YY không hợp lệ');
            isValid = false;
        }

        if (!cardCvv.value.trim()) {
            showError(cardCvv, 'Vui lòng nhập CVV');
            isValid = false;
        } else if (cardCvv.value.length < 3) {
            showError(cardCvv, 'CVV không hợp lệ');
            isValid = false;
        }

        if (!cardName.value.trim()) {
            showError(cardName, 'Vui lòng nhập tên trên thẻ');
            isValid = false;
        }
    }

    return isValid;
}

// Show error on field
function showError(field, message) {
    field.classList.add('error');
    
    let errorElement = field.nextElementSibling;
    if (!errorElement || !errorElement.classList.contains('error-message')) {
        errorElement = document.createElement('span');
        errorElement.className = 'error-message';
        field.parentNode.insertBefore(errorElement, field.nextSibling);
    }
    errorElement.textContent = message;
    errorElement.style.display = 'block';
}

// Remove error from field
function removeError(field) {
    field.classList.remove('error');
    const errorElement = field.nextElementSibling;
    if (errorElement && errorElement.classList.contains('error-message')) {
        errorElement.style.display = 'none';
    }
}

// Payment method change listener
function setupPaymentMethodListeners() {
    paymentMethodInputs.forEach(input => {
        input.addEventListener('change', (e) => {
            if (e.target.value === 'card') {
                cardDetails.classList.remove('hidden');
            } else {
                cardDetails.classList.add('hidden');
            }
        });
    });
}

// Card number formatting
function setupCardNumberFormatting() {
    const cardNumber = document.getElementById('cardNumber');
    cardNumber.addEventListener('input', (e) => {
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

// Card expiry formatting
function setupCardExpiryFormatting() {
    const cardExpiry = document.getElementById('cardExpiry');
    cardExpiry.addEventListener('input', (e) => {
        let value = e.target.value.replace(/\D/g, '');
        
        if (value.length >= 2) {
            value = value.substring(0, 2) + '/' + value.substring(2, 4);
        }
        
        e.target.value = value;
    });
}

// Back button click
backBtn.addEventListener('click', () => {
    if (currentStep > 1) {
        currentStep--;
        updateStepper();
    }
});

// Continue button click
continueBtn.addEventListener('click', () => {
    if (currentStep === 1) {
        if (validateShippingForm()) {
            currentStep = 2;
            updateStepper();
        }
    } else if (currentStep === 2) {
        if (validatePaymentForm()) {
            currentStep = 3;
            updateStepper();
            // In a real application, you would submit the form to a server here
            console.log('Order submitted successfully!');
        }
    }
});

// Update shipping fee based on delivery method
document.getElementById('deliveryMethod').addEventListener('change', (e) => {
    const shippingFee = document.getElementById('shippingFee');
    const totalAmount = document.getElementById('totalAmount');
    
    const subtotal = 7250000; // Fixed subtotal
    const tax = 725000; // Fixed tax
    
    let fee = 0;
    switch (e.target.value) {
        case 'standard':
            fee = 0;
            shippingFee.textContent = 'MIỄN PHÍ';
            break;
        case 'express':
            fee = 50000;
            shippingFee.textContent = '50.000đ';
            break;
        case 'same-day':
            fee = 100000;
            shippingFee.textContent = '100.000đ';
            break;
    }
    
    const total = subtotal + tax + fee;
    totalAmount.textContent = total.toLocaleString('vi-VN') + 'đ';
});

// Remove error on input
shippingForm.querySelectorAll('input, select, textarea').forEach(field => {
    field.addEventListener('input', () => removeError(field));
    field.addEventListener('change', () => removeError(field));
});

paymentForm.querySelectorAll('input').forEach(field => {
    field.addEventListener('input', () => removeError(field));
    field.addEventListener('change', () => removeError(field));
});
