// Multi-step Checkout Wizard
class CheckoutWizard {
    constructor() {
        this.currentStep = 1;
        this.totalSteps = 3;
        this.formData = {
            shipping: {},
            payment: {}
        };
        
        this.init();
    }

    init() {
        this.bindEvents();
        this.updateStepper();
    }

    bindEvents() {
        // Navigation buttons
        document.getElementById('btn-back').addEventListener('click', () => this.previousStep());
        document.getElementById('btn-continue').addEventListener('click', () => this.nextStep());

        // Payment method selection
        const paymentOptions = document.querySelectorAll('.payment-option');
        paymentOptions.forEach(option => {
            option.addEventListener('click', (e) => {
                const radio = option.querySelector('input[type="radio"]');
                if (e.target !== radio) {
                    radio.checked = true;
                    this.handlePaymentMethodChange(radio.value);
                }
            });

            option.querySelector('input[type="radio"]').addEventListener('change', (e) => {
                this.handlePaymentMethodChange(e.target.value);
            });
        });

        // Delivery method change
        document.getElementById('deliveryMethod').addEventListener('change', (e) => {
            this.updateShippingCost(e.target.value);
        });

        // Card number formatting
        document.getElementById('cardNumber').addEventListener('input', (e) => {
            let value = e.target.value.replace(/\s/g, '').replace(/\D/g, '');
            let formatted = value.match(/.{1,4}/g)?.join(' ') || value;
            e.target.value = formatted;
        });

        // Card expiry formatting
        document.getElementById('cardExpiry').addEventListener('input', (e) => {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length >= 2) {
                value = value.substring(0, 2) + '/' + value.substring(2);
            }
            e.target.value = value;
        });

        // CVV formatting
        document.getElementById('cardCvv').addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '');
        });

        // Phone number formatting
        document.getElementById('phone').addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '');
        });

        // Postal code formatting
        document.getElementById('postalCode').addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/\D/g, '');
        });
    }

    handlePaymentMethodChange(method) {
        // Update UI selection
        document.querySelectorAll('.payment-option').forEach(option => {
            option.classList.remove('selected');
        });
        document.querySelector(`.payment-option[data-method="${method}"]`).classList.add('selected');

        // Show/hide forms
        document.getElementById('card-form').style.display = 'none';
        document.getElementById('ewallet-form').style.display = 'none';
        document.getElementById('cod-form').style.display = 'none';

        if (method === 'card') {
            document.getElementById('card-form').style.display = 'block';
        } else if (method === 'ewallet') {
            document.getElementById('ewallet-form').style.display = 'block';
        } else if (method === 'cod') {
            document.getElementById('cod-form').style.display = 'block';
        }

        this.formData.payment.method = method;
    }

    updateShippingCost(method) {
        const shippingCostEl = document.getElementById('shipping-cost');
        const totalAmountEl = document.getElementById('total-amount');
        
        const subtotal = 269.98;
        const tax = 21.60;
        let shippingCost = 0;

        switch (method) {
            case 'standard':
                shippingCost = 0;
                shippingCostEl.textContent = 'FREE';
                break;
            case 'express':
                shippingCost = 9.99;
                shippingCostEl.textContent = '$9.99';
                break;
            case 'same-day':
                shippingCost = 19.99;
                shippingCostEl.textContent = '$19.99';
                break;
        }

        const total = subtotal + shippingCost + tax;
        totalAmountEl.textContent = '$' + total.toFixed(2);
    }

    validateStep(step) {
        let isValid = true;
        let firstErrorField = null;

        if (step === 1) {
            // Validate shipping form
            const fields = [
                { id: 'firstName', name: 'Họ' },
                { id: 'lastName', name: 'Tên' },
                { id: 'phone', name: 'Số điện thoại' },
                { id: 'address', name: 'Địa chỉ' },
                { id: 'city', name: 'Thành phố' },
                { id: 'postalCode', name: 'Mã bưu chính' },
                { id: 'deliveryMethod', name: 'Phương thức giao hàng' }
            ];

            fields.forEach(field => {
                const element = document.getElementById(field.id);
                const value = element.value.trim();
                
                this.clearError(element);

                if (!value) {
                    this.showError(element, `${field.name} không được để trống`);
                    isValid = false;
                    if (!firstErrorField) firstErrorField = element;
                } else if (field.id === 'phone' && value.length < 10) {
                    this.showError(element, 'Số điện thoại phải có ít nhất 10 số');
                    isValid = false;
                    if (!firstErrorField) firstErrorField = element;
                } else if (field.id === 'postalCode' && value.length < 5) {
                    this.showError(element, 'Mã bưu chính không hợp lệ');
                    isValid = false;
                    if (!firstErrorField) firstErrorField = element;
                }
            });

            // Save shipping data
            if (isValid) {
                this.formData.shipping = {
                    firstName: document.getElementById('firstName').value,
                    lastName: document.getElementById('lastName').value,
                    phone: document.getElementById('phone').value,
                    address: document.getElementById('address').value,
                    city: document.getElementById('city').value,
                    postalCode: document.getElementById('postalCode').value,
                    deliveryMethod: document.getElementById('deliveryMethod').value,
                    notes: document.getElementById('notes').value
                };
            }
        } else if (step === 2) {
            // Validate payment form
            const paymentMethod = document.querySelector('input[name="paymentMethod"]:checked')?.value;
            
            if (!paymentMethod) {
                alert('Vui lòng chọn phương thức thanh toán');
                isValid = false;
            } else if (paymentMethod === 'card') {
                const cardFields = [
                    { id: 'cardNumber', name: 'Số thẻ', minLength: 16 },
                    { id: 'cardName', name: 'Tên trên thẻ' },
                    { id: 'cardExpiry', name: 'Ngày hết hạn', pattern: /^(0[1-9]|1[0-2])\/\d{2}$/ },
                    { id: 'cardCvv', name: 'CVV', minLength: 3 }
                ];

                cardFields.forEach(field => {
                    const element = document.getElementById(field.id);
                    const value = element.value.trim();
                    
                    this.clearError(element);

                    if (!value) {
                        this.showError(element, `${field.name} không được để trống`);
                        isValid = false;
                        if (!firstErrorField) firstErrorField = element;
                    } else if (field.minLength && value.replace(/\s/g, '').length < field.minLength) {
                        this.showError(element, `${field.name} không hợp lệ`);
                        isValid = false;
                        if (!firstErrorField) firstErrorField = element;
                    } else if (field.pattern && !field.pattern.test(value)) {
                        this.showError(element, `${field.name} không hợp lệ (MM/YY)`);
                        isValid = false;
                        if (!firstErrorField) firstErrorField = element;
                    }
                });

                if (isValid) {
                    this.formData.payment.card = {
                        number: document.getElementById('cardNumber').value,
                        name: document.getElementById('cardName').value,
                        expiry: document.getElementById('cardExpiry').value,
                        cvv: document.getElementById('cardCvv').value
                    };
                }
            } else if (paymentMethod === 'ewallet') {
                const ewalletType = document.querySelector('input[name="ewalletType"]:checked')?.value;
                if (!ewalletType) {
                    alert('Vui lòng chọn ví điện tử');
                    isValid = false;
                } else {
                    this.formData.payment.ewallet = ewalletType;
                }
            }
        }

        // Scroll to first error
        if (firstErrorField) {
            firstErrorField.scrollIntoView({ behavior: 'smooth', block: 'center' });
            firstErrorField.focus();
        }

        return isValid;
    }

    showError(element, message) {
        element.classList.add('error');
        const formGroup = element.closest('.form-group');
        formGroup.classList.add('has-error');
        
        let errorMsg = formGroup.querySelector('.error-message');
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'error-message';
            formGroup.appendChild(errorMsg);
        }
        errorMsg.textContent = message;
    }

    clearError(element) {
        element.classList.remove('error');
        const formGroup = element.closest('.form-group');
        formGroup.classList.remove('has-error');
        const errorMsg = formGroup.querySelector('.error-message');
        if (errorMsg) {
            errorMsg.remove();
        }
    }

    nextStep() {
        if (this.currentStep === 3) return;

        if (this.validateStep(this.currentStep)) {
            // Mark current step as completed
            const currentStepEl = document.querySelector(`.step[data-step="${this.currentStep}"]`);
            currentStepEl.classList.remove('active');
            currentStepEl.classList.add('completed');

            // Update connector
            const connector = currentStepEl.nextElementSibling;
            if (connector && connector.classList.contains('step-connector')) {
                connector.classList.add('completed');
            }

            // Move to next step
            this.currentStep++;
            this.updateStepper();
            this.updateFormContent();
        }
    }

    previousStep() {
        if (this.currentStep === 1) return;

        // Mark current step as inactive
        const currentStepEl = document.querySelector(`.step[data-step="${this.currentStep}"]`);
        currentStepEl.classList.remove('active');

        // Remove completed from previous step
        const prevStepEl = document.querySelector(`.step[data-step="${this.currentStep - 1}"]`);
        prevStepEl.classList.remove('completed');
        prevStepEl.classList.add('active');

        // Update connector
        const connector = prevStepEl.nextElementSibling;
        if (connector && connector.classList.contains('step-connector')) {
            connector.classList.remove('completed');
        }

        // Move to previous step
        this.currentStep--;
        this.updateStepper();
        this.updateFormContent();
    }

    updateStepper() {
        const steps = document.querySelectorAll('.step');
        steps.forEach(step => {
            const stepNum = parseInt(step.dataset.step);
            step.classList.remove('active', 'completed');
            
            if (stepNum < this.currentStep) {
                step.classList.add('completed');
            } else if (stepNum === this.currentStep) {
                step.classList.add('active');
            }
        });

        // Update connectors
        const connectors = document.querySelectorAll('.step-connector');
        connectors.forEach((connector, index) => {
            if (index < this.currentStep - 1) {
                connector.classList.add('completed');
            } else {
                connector.classList.remove('completed');
            }
        });
    }

    updateFormContent() {
        // Hide all form steps
        document.querySelectorAll('.form-step').forEach(step => {
            step.classList.remove('active');
        });

        // Show current form step
        const currentFormStep = document.querySelector(`.form-step[data-step="${this.currentStep}"]`);
        currentFormStep.classList.add('active');

        // Update navigation buttons
        const btnBack = document.getElementById('btn-back');
        const btnContinue = document.getElementById('btn-continue');
        const navigationButtons = document.getElementById('navigation-buttons');

        if (this.currentStep === 1) {
            btnBack.style.display = 'none';
            btnContinue.textContent = 'Tiếp tục →';
        } else if (this.currentStep === 2) {
            btnBack.style.display = 'block';
            btnContinue.textContent = 'Hoàn tất đơn hàng';
        } else if (this.currentStep === 3) {
            navigationButtons.style.display = 'none';
        }

        // Scroll to top of form
        currentFormStep.scrollIntoView({ behavior: 'smooth' });
    }
}

// Initialize the checkout wizard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new CheckoutWizard();
});
