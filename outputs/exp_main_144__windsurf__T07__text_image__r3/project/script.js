// State management
let currentStep = 1;
const totalSteps = 3;

// Form data storage
const formData = {
    shipping: {},
    payment: {}
};

// DOM Elements
const steps = document.querySelectorAll('.step');
const stepContents = document.querySelectorAll('.step-content');
const shippingForm = document.getElementById('shipping-form');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    updateStepDisplay();
});

function initializeEventListeners() {
    // Payment method selection
    const paymentMethods = document.querySelectorAll('input[name="paymentMethod"]');
    paymentMethods.forEach(method => {
        method.addEventListener('change', handlePaymentMethodChange);
    });

    // Navigation buttons
    document.getElementById('continue-btn-1').addEventListener('click', () => goToStep(2));
    document.getElementById('back-btn-2').addEventListener('click', () => goToStep(1));
    document.getElementById('continue-btn-2').addEventListener('click', completeOrder);

    // Form validation on input
    const requiredInputs = shippingForm.querySelectorAll('input[required], select[required]');
    requiredInputs.forEach(input => {
        input.addEventListener('blur', () => validateField(input));
        input.addEventListener('input', () => clearError(input));
    });

    // Card number formatting
    const cardNumber = document.getElementById('cardNumber');
    if (cardNumber) {
        cardNumber.addEventListener('input', formatCardNumber);
    }

    // Expiry date formatting
    const expiryDate = document.getElementById('expiryDate');
    if (expiryDate) {
        expiryDate.addEventListener('input', formatExpiryDate);
    }

    // CVV formatting
    const cvv = document.getElementById('cvv');
    if (cvv) {
        cvv.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '').slice(0, 4);
        });
    }

    // Phone number formatting
    const phone = document.getElementById('phone');
    if (phone) {
        phone.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '').slice(0, 11);
        });
    }

    // Postal code formatting
    const postalCode = document.getElementById('postalCode');
    if (postalCode) {
        postalCode.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '').slice(0, 6);
        });
    }
}

function handlePaymentMethodChange(e) {
    const method = e.target.value;
    const creditCardForm = document.getElementById('credit-card-form');
    const ewalletForm = document.getElementById('ewallet-form');

    // Hide all payment forms
    creditCardForm.style.display = 'none';
    ewalletForm.style.display = 'none';

    // Show selected form
    if (method === 'credit-card') {
        creditCardForm.style.display = 'block';
    } else if (method === 'ewallet') {
        ewalletForm.style.display = 'block';
    }
}

function formatCardNumber(e) {
    let value = e.target.value.replace(/\D/g, '');
    let formattedValue = '';
    
    for (let i = 0; i < value.length && i < 16; i++) {
        if (i > 0 && i % 4 === 0) {
            formattedValue += ' ';
        }
        formattedValue += value[i];
    }
    
    e.target.value = formattedValue;
}

function formatExpiryDate(e) {
    let value = e.target.value.replace(/\D/g, '');
    
    if (value.length >= 2) {
        value = value.slice(0, 2) + '/' + value.slice(2);
    }
    
    e.target.value = value.slice(0, 5);
}

function validateField(input) {
    const value = input.value.trim();
    const fieldName = input.name;
    let isValid = true;
    let errorMessage = '';

    // Required field validation
    if (input.hasAttribute('required') && !value) {
        isValid = false;
        errorMessage = 'Trường này là bắt buộc';
    }

    // Specific field validations
    if (isValid && value) {
        switch (fieldName) {
            case 'phone':
                if (!/^[0-9]{10,11}$/.test(value)) {
                    isValid = false;
                    errorMessage = 'Số điện thoại không hợp lệ';
                }
                break;
            case 'postalCode':
                if (!/^[0-9]{5,6}$/.test(value)) {
                    isValid = false;
                    errorMessage = 'Mã bưu chính không hợp lệ';
                }
                break;
            case 'cardNumber':
                const cardNum = value.replace(/\s/g, '');
                if (!/^[0-9]{16}$/.test(cardNum)) {
                    isValid = false;
                    errorMessage = 'Số thẻ phải có 16 chữ số';
                }
                break;
            case 'expiryDate':
                if (!/^(0[1-9]|1[0-2])\/[0-9]{2}$/.test(value)) {
                    isValid = false;
                    errorMessage = 'Định dạng MM/YY không hợp lệ';
                }
                break;
            case 'cvv':
                if (!/^[0-9]{3,4}$/.test(value)) {
                    isValid = false;
                    errorMessage = 'CVV phải có 3-4 chữ số';
                }
                break;
        }
    }

    // Update UI
    const errorSpan = input.parentElement.querySelector('.error-message');
    if (!isValid) {
        input.classList.add('error');
        if (errorSpan) {
            errorSpan.textContent = errorMessage;
        }
    } else {
        input.classList.remove('error');
        if (errorSpan) {
            errorSpan.textContent = '';
        }
    }

    return isValid;
}

function clearError(input) {
    input.classList.remove('error');
    const errorSpan = input.parentElement.querySelector('.error-message');
    if (errorSpan) {
        errorSpan.textContent = '';
    }
}

function validateShippingForm() {
    const requiredInputs = shippingForm.querySelectorAll('input[required], select[required]');
    let isValid = true;

    requiredInputs.forEach(input => {
        if (!validateField(input)) {
            isValid = false;
        }
    });

    return isValid;
}

function validatePaymentForm() {
    const paymentMethod = document.querySelector('input[name="paymentMethod"]:checked');
    
    if (!paymentMethod) {
        alert('Vui lòng chọn phương thức thanh toán');
        return false;
    }

    const method = paymentMethod.value;

    if (method === 'credit-card') {
        const cardNumber = document.getElementById('cardNumber');
        const cardName = document.getElementById('cardName');
        const expiryDate = document.getElementById('expiryDate');
        const cvv = document.getElementById('cvv');

        let isValid = true;

        if (!validateField(cardNumber)) isValid = false;
        if (!validateField(cardName)) isValid = false;
        if (!validateField(expiryDate)) isValid = false;
        if (!validateField(cvv)) isValid = false;

        if (!isValid) {
            return false;
        }
    } else if (method === 'ewallet') {
        const ewalletProvider = document.querySelector('input[name="ewalletProvider"]:checked');
        if (!ewalletProvider) {
            alert('Vui lòng chọn ví điện tử');
            return false;
        }
    }

    return true;
}

function goToStep(step) {
    // Validate before moving forward
    if (step > currentStep) {
        if (currentStep === 1 && !validateShippingForm()) {
            return;
        }
        if (currentStep === 2 && !validatePaymentForm()) {
            return;
        }
    }

    // Save form data
    if (currentStep === 1) {
        saveShippingData();
    }

    currentStep = step;
    updateStepDisplay();
}

function saveShippingData() {
    const formData = new FormData(shippingForm);
    formData.shipping = Object.fromEntries(formData);
}

function updateStepDisplay() {
    // Update stepper
    steps.forEach((step, index) => {
        const stepNum = index + 1;
        step.classList.remove('active', 'completed');
        
        if (stepNum === currentStep) {
            step.classList.add('active');
        } else if (stepNum < currentStep) {
            step.classList.add('completed');
        }
    });

    // Update step content
    stepContents.forEach((content, index) => {
        const stepNum = index + 1;
        content.classList.remove('active');
        
        if (stepNum === currentStep) {
            content.classList.add('active');
        }
    });

    // Update delivery fee based on selection
    updateShippingFee();
}

function updateShippingFee() {
    const deliveryMethod = document.getElementById('deliveryMethod');
    const shippingFeeEl = document.getElementById('shipping-fee');
    const totalEl = document.getElementById('total');
    
    const subtotal = 7150000; // 7.150.000đ
    const tax = 715000; // 715.000đ (10%)
    
    let shippingFee = 0;
    let shippingFeeText = 'MIỄN PHÍ';

    if (deliveryMethod && deliveryMethod.value) {
        switch (deliveryMethod.value) {
            case 'standard':
                shippingFee = 0;
                shippingFeeText = 'MIỄN PHÍ';
                break;
            case 'express':
                shippingFee = 50000;
                shippingFeeText = '50.000đ';
                break;
            case 'same-day':
                shippingFee = 100000;
                shippingFeeText = '100.000đ';
                break;
        }
    }

    if (shippingFeeEl) {
        shippingFeeEl.textContent = shippingFeeText;
    }

    const total = subtotal + tax + shippingFee;
    if (totalEl) {
        totalEl.textContent = formatCurrency(total);
    }
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('vi-VN').format(amount) + 'đ';
}

function completeOrder() {
    if (!validatePaymentForm()) {
        return;
    }

    // Save payment data
    const paymentMethod = document.querySelector('input[name="paymentMethod"]:checked').value;
    formData.payment.method = paymentMethod;

    if (paymentMethod === 'credit-card') {
        formData.payment.cardNumber = document.getElementById('cardNumber').value;
        formData.payment.cardName = document.getElementById('cardName').value;
    } else if (paymentMethod === 'ewallet') {
        formData.payment.ewalletProvider = document.querySelector('input[name="ewalletProvider"]:checked').value;
    }

    // Display final shipping info
    displayFinalShippingInfo();

    // Move to completion step
    currentStep = 3;
    updateStepDisplay();

    // Update stepper to show all completed
    steps.forEach((step, index) => {
        step.classList.remove('active');
        step.classList.add('completed');
    });
}

function displayFinalShippingInfo() {
    const finalInfo = document.getElementById('final-shipping-info');
    const firstName = document.getElementById('firstName').value;
    const lastName = document.getElementById('lastName').value;
    const phone = document.getElementById('phone').value;
    const address = document.getElementById('address').value;
    const city = document.getElementById('city').value;
    const deliveryMethod = document.getElementById('deliveryMethod');
    const deliveryText = deliveryMethod.options[deliveryMethod.selectedIndex].text;

    finalInfo.innerHTML = `
        <p><strong>Người nhận:</strong> ${firstName} ${lastName}</p>
        <p><strong>Số điện thoại:</strong> ${phone}</p>
        <p><strong>Địa chỉ:</strong> ${address}, ${city}</p>
        <p><strong>Phương thức giao hàng:</strong> ${deliveryText}</p>
    `;
}

// Update shipping fee when delivery method changes
document.getElementById('deliveryMethod')?.addEventListener('change', updateShippingFee);
