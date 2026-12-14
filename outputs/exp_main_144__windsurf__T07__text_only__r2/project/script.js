// Multi-step Checkout Wizard
class CheckoutWizard {
    constructor() {
        this.currentStep = 1;
        this.totalSteps = 3;
        this.init();
    }

    init() {
        this.cacheElements();
        this.bindEvents();
        this.updateUI();
    }

    cacheElements() {
        this.steps = document.querySelectorAll('.step');
        this.stepContents = document.querySelectorAll('.step-content');
        this.prevBtn = document.getElementById('prevBtn');
        this.nextBtn = document.getElementById('nextBtn');
        this.navigationButtons = document.getElementById('navigationButtons');
        this.creditCardForm = document.getElementById('creditCardForm');
        this.paymentRadios = document.querySelectorAll('input[name="paymentMethod"]');
        
        // Form elements
        this.fullNameInput = document.getElementById('fullName');
        this.phoneInput = document.getElementById('phone');
        this.addressInput = document.getElementById('address');
        
        // Credit card form elements
        this.cardNumberInput = document.getElementById('cardNumber');
        this.expiryDateInput = document.getElementById('expiryDate');
        this.cvvInput = document.getElementById('cvv');
        this.cardNameInput = document.getElementById('cardName');
    }

    bindEvents() {
        this.prevBtn.addEventListener('click', () => this.prevStep());
        this.nextBtn.addEventListener('click', () => this.nextStep());
        
        // Payment method change
        this.paymentRadios.forEach(radio => {
            radio.addEventListener('change', () => this.handlePaymentMethodChange());
        });

        // Card number formatting
        this.cardNumberInput.addEventListener('input', (e) => {
            let value = e.target.value.replace(/\s/g, '').replace(/\D/g, '');
            let formatted = value.match(/.{1,4}/g)?.join(' ') || value;
            e.target.value = formatted.substring(0, 19);
        });

        // Expiry date formatting
        this.expiryDateInput.addEventListener('input', (e) => {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length >= 2) {
                value = value.substring(0, 2) + '/' + value.substring(2, 4);
            }
            e.target.value = value.substring(0, 5);
        });

        // CVV formatting
        this.cvvInput.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '').substring(0, 4);
        });

        // Input validation on blur
        this.fullNameInput.addEventListener('blur', () => this.validateField(this.fullNameInput));
        this.phoneInput.addEventListener('blur', () => this.validateField(this.phoneInput));
        this.addressInput.addEventListener('blur', () => this.validateField(this.addressInput));
        this.cardNumberInput.addEventListener('blur', () => this.validateField(this.cardNumberInput));
        this.expiryDateInput.addEventListener('blur', () => this.validateField(this.expiryDateInput));
        this.cvvInput.addEventListener('blur', () => this.validateField(this.cvvInput));
        this.cardNameInput.addEventListener('blur', () => this.validateField(this.cardNameInput));
    }

    handlePaymentMethodChange() {
        const selectedMethod = document.querySelector('input[name="paymentMethod"]:checked').value;
        
        if (selectedMethod === 'credit-card') {
            this.creditCardForm.style.display = 'block';
        } else {
            this.creditCardForm.style.display = 'none';
        }
    }

    validateField(input) {
        const value = input.value.trim();
        const errorSpan = input.parentElement.querySelector('.error-message');
        let isValid = true;
        let errorMessage = '';

        // Remove existing error state
        input.classList.remove('error');
        if (errorSpan) {
            errorSpan.textContent = '';
        }

        switch(input.id) {
            case 'fullName':
                if (!value) {
                    isValid = false;
                    errorMessage = 'Vui lòng nhập họ tên';
                } else if (value.length < 2) {
                    isValid = false;
                    errorMessage = 'Họ tên phải có ít nhất 2 ký tự';
                }
                break;
            case 'phone':
                if (!value) {
                    isValid = false;
                    errorMessage = 'Vui lòng nhập số điện thoại';
                } else if (!/^[0-9]{10,11}$/.test(value)) {
                    isValid = false;
                    errorMessage = 'Số điện thoại không hợp lệ (10-11 số)';
                }
                break;
            case 'address':
                if (!value) {
                    isValid = false;
                    errorMessage = 'Vui lòng nhập địa chỉ nhận hàng';
                } else if (value.length < 5) {
                    isValid = false;
                    errorMessage = 'Địa chỉ phải có ít nhất 5 ký tự';
                }
                break;
            case 'cardNumber':
                if (this.creditCardForm.style.display !== 'none') {
                    const cardValue = value.replace(/\s/g, '');
                    if (!cardValue) {
                        isValid = false;
                        errorMessage = 'Vui lòng nhập số thẻ';
                    } else if (!/^[0-9]{13,19}$/.test(cardValue)) {
                        isValid = false;
                        errorMessage = 'Số thẻ không hợp lệ (13-19 số)';
                    }
                }
                break;
            case 'expiryDate':
                if (this.creditCardForm.style.display !== 'none') {
                    if (!value) {
                        isValid = false;
                        errorMessage = 'Vui lòng nhập ngày hết hạn';
                    } else if (!/^(0[1-9]|1[0-2])\/\d{2}$/.test(value)) {
                        isValid = false;
                        errorMessage = 'Định dạng MM/YY không hợp lệ';
                    } else {
                        // Check if date is in the future
                        const [month, year] = value.split('/');
                        const expiry = new Date(2000 + parseInt(year), parseInt(month) - 1);
                        const now = new Date();
                        if (expiry < now) {
                            isValid = false;
                            errorMessage = 'Thẻ đã hết hạn';
                        }
                    }
                }
                break;
            case 'cvv':
                if (this.creditCardForm.style.display !== 'none') {
                    if (!value) {
                        isValid = false;
                        errorMessage = 'Vui lòng nhập CVV';
                    } else if (!/^[0-9]{3,4}$/.test(value)) {
                        isValid = false;
                        errorMessage = 'CVV không hợp lệ (3-4 số)';
                    }
                }
                break;
            case 'cardName':
                if (this.creditCardForm.style.display !== 'none') {
                    if (!value) {
                        isValid = false;
                        errorMessage = 'Vui lòng nhập tên trên thẻ';
                    } else if (value.length < 2) {
                        isValid = false;
                        errorMessage = 'Tên phải có ít nhất 2 ký tự';
                    }
                }
                break;
        }

        if (!isValid) {
            input.classList.add('error');
            if (errorSpan) {
                errorSpan.textContent = errorMessage;
            }
        }

        return isValid;
    }

    validateStep1() {
        const isFullNameValid = this.validateField(this.fullNameInput);
        const isPhoneValid = this.validateField(this.phoneInput);
        const isAddressValid = this.validateField(this.addressInput);

        return isFullNameValid && isPhoneValid && isAddressValid;
    }

    validateStep2() {
        const selectedMethod = document.querySelector('input[name="paymentMethod"]:checked').value;
        
        if (selectedMethod === 'credit-card') {
            const isCardNumberValid = this.validateField(this.cardNumberInput);
            const isExpiryValid = this.validateField(this.expiryDateInput);
            const isCvvValid = this.validateField(this.cvvInput);
            const isCardNameValid = this.validateField(this.cardNameInput);

            return isCardNumberValid && isExpiryValid && isCvvValid && isCardNameValid;
        }

        return true;
    }

    nextStep() {
        if (this.currentStep === 1) {
            if (!this.validateStep1()) {
                return;
            }
        } else if (this.currentStep === 2) {
            if (!this.validateStep2()) {
                return;
            }
        }

        if (this.currentStep < this.totalSteps) {
            this.currentStep++;
            this.updateUI();

            if (this.currentStep === 3) {
                this.showCompleteStep();
            }
        }
    }

    prevStep() {
        if (this.currentStep > 1) {
            this.currentStep--;
            this.updateUI();
        }
    }

    updateUI() {
        // Update stepper
        this.steps.forEach(step => {
            const stepNumber = parseInt(step.dataset.step);
            step.classList.remove('active', 'completed');
            
            if (stepNumber === this.currentStep) {
                step.classList.add('active');
            } else if (stepNumber < this.currentStep) {
                step.classList.add('completed');
            }
        });

        // Update step content
        this.stepContents.forEach(content => {
            content.classList.remove('active');
            if (parseInt(content.dataset.step) === this.currentStep) {
                content.classList.add('active');
            }
        });

        // Update navigation buttons
        this.prevBtn.disabled = this.currentStep === 1;
        
        if (this.currentStep === this.totalSteps) {
            this.navigationButtons.style.display = 'none';
        } else {
            this.navigationButtons.style.display = 'flex';
            this.nextBtn.textContent = this.currentStep === this.totalSteps - 1 ? 'Hoàn tất' : 'Tiếp tục';
        }
    }

    showCompleteStep() {
        // Set order time
        const now = new Date();
        const orderTimeElement = document.getElementById('orderTime');
        if (orderTimeElement) {
            orderTimeElement.textContent = now.toLocaleString('vi-VN');
        }

        // Generate random order number
        const orderNumber = 'ORD-' + now.getFullYear() + '-' + Math.floor(100000 + Math.random() * 900000);
        const orderInfo = document.querySelector('.order-info p:first-child');
        if (orderInfo) {
            orderInfo.innerHTML = `<strong>Mã đơn hàng:</strong> #${orderNumber}`;
        }
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new CheckoutWizard();
});
