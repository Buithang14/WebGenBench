const form = document.getElementById('profileForm');
const avatarInput = document.getElementById('avatarInput');
const avatarPreview = document.getElementById('avatarPreview');
const avatarFallback = document.getElementById('avatarFallback');
const firstName = document.getElementById('firstName');
const lastName = document.getElementById('lastName');
const displayName = document.getElementById('displayName');
const toast = document.getElementById('toast');

const defaultValues = {
  firstName: firstName.value,
  lastName: lastName.value,
  email: document.getElementById('email').value,
  timezone: document.getElementById('timezone').value,
  bio: document.getElementById('bio').value
};

let toastTimer;

function updateDisplayName() {
  const name = `${firstName.value.trim()} ${lastName.value.trim()}`.trim();
  displayName.textContent = name || 'Your Name';

  const initials = `${firstName.value.trim().charAt(0)}${lastName.value.trim().charAt(0)}`.toUpperCase();
  avatarFallback.textContent = initials || 'U';
}

firstName.addEventListener('input', updateDisplayName);
lastName.addEventListener('input', updateDisplayName);

avatarInput.addEventListener('change', (event) => {
  const file = event.target.files[0];
  if (!file || !file.type.startsWith('image/')) return;

  const reader = new FileReader();
  reader.onload = () => {
    avatarPreview.src = reader.result;
    avatarPreview.classList.add('loaded');
    avatarFallback.classList.add('hidden');
  };
  reader.readAsDataURL(file);
});

document.querySelectorAll('.tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((item) => item.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach((panel) => panel.classList.remove('active'));

    tab.classList.add('active');
    const panelId = `${tab.dataset.tab}Panel`;
    document.getElementById(panelId).classList.add('active');
  });
});

form.addEventListener('submit', (event) => {
  event.preventDefault();
  updateDisplayName();

  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3000);
});

document.getElementById('cancelBtn').addEventListener('click', () => {
  firstName.value = defaultValues.firstName;
  lastName.value = defaultValues.lastName;
  document.getElementById('email').value = defaultValues.email;
  document.getElementById('timezone').value = defaultValues.timezone;
  document.getElementById('bio').value = defaultValues.bio;
  updateDisplayName();
});

updateDisplayName();
