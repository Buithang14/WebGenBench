// Multi-step Checkout Wizard

document.addEventListener('DOMContentLoaded', function() {
    // State
    let currentStep = 1;
    const totalSteps = 3;

    // DOM Elements
    const steps = document.querySelectorAll('.step');
    const formSteps = document.querySelectorAll('.form-step');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const formNavigation = document.getElementById('formNavigation');
    const paymentMethods = document.querySelectorAll('input[name="paymentMethod"]');
    const creditCardForm = document.getElementById('creditCardForm');

    // Initialize
    init();

    function init() {
        // Event Listeners
        prevBtn.addEventListener('click', handlePrev);
        nextBtn.addEventListener('click', handleNext);
        
        // Payment method change
        paymentMethods.forEach(method => {
            method.addEventListener('change', handlePaymentMethodChange);
        });

        // Format card number input
        const cardNumberInput = document.getElementById('cardNumber');
        cardNumberInput.addEventListener('input', formatCardNumber);

        // Format expiry date input
        const expiryDateInput = document.getElementById('expiryDate');
        expiryDateInput.addEventListener('input', formatExpiryDate);

        // Format CVV input
        const cvvInput = document.getElementById('cvv');
        cvvInput.addEventListener('input', function(e) {
            this.value = this.value.replace(/\D/g, '');
        });

        // Set order time on complete
        const orderTime = document.getElementById('orderTime');
        if (orderTime) {
            orderTime.textContent = new Date().toLocaleString('vi-VN');
        }

        // Initial state
        updateUI();
    }

    function handlePrev() {
        if (currentStep > 1) {
            currentStep--;
            updateUI();
        }
    }

    function handleNext() {
        // Validate current step before proceeding
        if (validateStep(currentStep)) {
            if (currentStep < totalSteps) {
                currentStep++;
                updateUI();
            }
        }
    }

    function validateStep(step) {
        let isValid = true;

        // Clear previous errors
        clearErrors();

        if (step === 1) {
            // Validate shipping form
            const fullName = document.getElementById('fullName');
            const phone = document.getElementById('phone');
            const address = document.getElementById('address');

            if (!fullName.value.trim()) {
                showError(fullName, 'Vui lòng nhập họ tên');
                isValid = false;
            }

            if (!phone.value.trim()) {
                showError(phone, 'Vui lòng nhập số điện thoại');
                isValid = false;
            } else if (!validatePhone(phone.value)) {
                showError(phone, 'Số điện thoại không hợp lệ');
                isValid = false;
            }

            if (!address.value.trim()) {
                showError(address, 'Vui lòng nhập địa chỉ nhận hàng');
                isValid = false;
            }
        } else if (step === 2) {
            // Validate payment method
            const selectedPayment = document.querySelector('input[name="paymentMethod"]:checked').value;

            if (selectedPayment === 'credit-card') {
                const cardNumber = document.getElementById('cardNumber');
                const expiryDate = document.getElementById('expiryDate');
                const cvv = document.getElementById('cvv');
                const cardName = document.getElementById('cardName');

                if (!cardNumber.value.trim()) {
                    showError(cardNumber, 'Vui lòng nhập số thẻ');
                    isValid = false;
                } else if (cardNumber.value.replace(/\s/g, '').length < 16) {
                    showError(cardNumber, 'Số thẻ phải có 16 chữ số');
                    isValid = false;
                }

                if (!expiryDate.value.trim()) {
                    showError(expiryDate, 'Vui lòng nhập ngày hết hạn');
                    isValid = false;
                } else if (!validateExpiryDate(expiryDate.value)) {
                    showError(expiryDate, 'Ngày hết hạn không hợp lệ (MM/YY)');
                    isValid = false;
                }

                if (!cvv.value.trim()) {
                    showError(cvv, 'Vui lòng nhập CVV');
                    isValid = false;
                } else if (cvv.value.length < 3) {
                    showError(cvv, 'CVV phải có ít nhất 3 chữ số');
                    isValid = false;
                }

                if (!cardName.value.trim()) {
                    showError(cardName, 'Vui lòng nhập tên trên thẻ');
                    isValid = false;
                }
            }
        }

        return isValid;
    }

    function validatePhone(phone) {
        // Vietnamese phone number validation (10 or 11 digits)
        const phoneRegex = /(84|0[3|5|7|8|9])+([0-9]{8,9})\b/;
        return phoneRegex.test(phone.replace(/\s/g, ''));
    }

    function validateExpiryDate(expiry) {
        const regex = /^(0[1-9]|1[0-2])\/([0-9]{2})$/;
        if (!regex.test(expiry)) return false;

        const [month, year] = expiry.split('/').map(Number);
        const currentDate = new Date();
        const currentYear = currentDate.getFullYear() % 100;
        const currentMonth = currentDate.getMonth() + 1;

        if (year < currentYear || (year === currentYear && month < currentMonth)) {
            return false;
        }

        return true;
    }

    function showError(input, message) {
        input.classList.add('error');
        const errorSpan = input.parentElement.querySelector('.error-message');
        if (errorSpan) {
            errorSpan.textContent = message;
        }
    }

    function clearErrors() {
        const inputs = document.querySelectorAll('.form-group input, .form-group textarea');
        inputs.forEach(input => {
            input.classList.remove('error');
        });

        const errorMessages = document.querySelectorAll('.error-message');
        errorMessages.forEach(msg => {
            msg.textContent = '';
        });
    }

    function handlePaymentMethodChange(e) {
        const selectedMethod = e.target.value;

        if (selectedMethod === 'credit-card') {
            creditCardForm.classList.remove('hidden');
        } else {
            creditCardForm.classList.add('hidden');
            // Clear credit card errors when switching away
            const cardInputs = creditCardForm.querySelectorAll('input');
            cardInputs.forEach(input => {
                input.classList.remove('error');
                const errorSpan = input.parentElement.querySelector('.error-message');
                if (errorSpan) {
                    errorSpan.textContent = '';
                }
            });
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
            value = value.substring(0, 2) + '/' + value.substring(2, 4);
        }

        e.target.value = value;
    }

    function updateUI() {
        // Update stepper
        steps.forEach((step, index) => {
            const stepNumber = index + 1;
            step.classList.remove('active', 'completed');

            if (stepNumber < currentStep) {
                step.classList.add('completed');
            } else if (stepNumber === currentStep) {
                step.classList.add('active');
            }
        });

        // Update form steps
        formSteps.forEach((formStep, index) => {
            const stepNumber = index + 1;
            formStep.classList.remove('active');

            if (stepNumber === currentStep) {
                formStep.classList.add('active');
            }
        });

        // Update navigation buttons
        prevBtn.disabled = currentStep === 1;

        if (currentStep === totalSteps) {
            nextBtn.textContent = 'Hoàn tất';
            formNavigation.classList.add('hidden');
        } else {
            nextBtn.textContent = 'Tiếp tục';
            formNavigation.classList.remove('hidden');
        }

        // Scroll to top of form
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }
});
