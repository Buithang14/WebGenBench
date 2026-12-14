(function () {
  var form = document.getElementById("login-form");
  var emailInput = document.getElementById("email");
  var passwordInput = document.getElementById("password");
  var emailError = document.getElementById("email-error");
  var passwordError = document.getElementById("password-error");
  var statusEl = document.getElementById("form-status");
  var toggleBtn = document.getElementById("toggle-password");
  var submitBtn = document.getElementById("submit-btn");
  var forgotLink = document.getElementById("forgot-password");
  var createLink = document.getElementById("create-account");

  var emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function setError(input, errorEl, message) {
    errorEl.textContent = message;
    if (message) {
      input.setAttribute("aria-invalid", "true");
    } else {
      input.removeAttribute("aria-invalid");
    }
  }

  function clearStatus() {
    statusEl.hidden = true;
    statusEl.textContent = "";
    statusEl.className = "banner";
  }

  function showStatus(kind, message) {
    statusEl.hidden = false;
    statusEl.className = "banner banner--" + kind;
    statusEl.textContent = message;
  }

  function validateEmail() {
    var value = emailInput.value.trim();
    if (!value) {
      setError(emailInput, emailError, "Email is required.");
      return false;
    }
    if (!emailPattern.test(value)) {
      setError(emailInput, emailError, "Please enter a valid email address.");
      return false;
    }
    setError(emailInput, emailError, "");
    return true;
  }

  function validatePassword() {
    var value = passwordInput.value;
    if (!value) {
      setError(passwordInput, passwordError, "Password is required.");
      return false;
    }
    if (value.length < 6) {
      setError(passwordInput, passwordError, "Password must be at least 6 characters.");
      return false;
    }
    setError(passwordInput, passwordError, "");
    return true;
  }

  toggleBtn.addEventListener("click", function () {
    var visible = passwordInput.type === "text";
    passwordInput.type = visible ? "password" : "text";
    var nowVisible = !visible;
    toggleBtn.classList.toggle("is-visible", nowVisible);
    toggleBtn.setAttribute("aria-pressed", nowVisible ? "true" : "false");
    toggleBtn.setAttribute("aria-label", nowVisible ? "Hide password" : "Show password");
  });

  emailInput.addEventListener("input", function () {
    if (emailError.textContent) validateEmail();
    clearStatus();
    submitBtn.disabled = false;
    submitBtn.textContent = "Sign In";
  });

  passwordInput.addEventListener("input", function () {
    if (passwordError.textContent) validatePassword();
    clearStatus();
    submitBtn.disabled = false;
    submitBtn.textContent = "Sign In";
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    clearStatus();

    var emailOk = validateEmail();
    var passwordOk = validatePassword();

    if (!emailOk || !passwordOk) {
      if (!emailOk) {
        emailInput.focus();
      } else {
        passwordInput.focus();
      }
      return;
    }

    var email = emailInput.value.trim();
    var remembered = document.getElementById("remember").checked;
    var message = "Signed in successfully as " + email + ".";
    if (remembered) {
      message += " This device will stay signed in for 30 days.";
    }
    showStatus("success", message);
    submitBtn.textContent = "Signed in";
    submitBtn.disabled = true;
  });

  forgotLink.addEventListener("click", function (event) {
    event.preventDefault();
    var emailOk = validateEmail();
    if (!emailOk) {
      emailInput.focus();
      clearStatus();
      return;
    }
    setError(passwordInput, passwordError, "");
    showStatus(
      "info",
      "If an account exists for " + emailInput.value.trim() + ", password reset instructions will be sent."
    );
  });

  createLink.addEventListener("click", function (event) {
    event.preventDefault();
    clearStatus();
    showStatus("info", "Account creation is not available in this demo. Use the sign-in form to continue.");
  });
})();
