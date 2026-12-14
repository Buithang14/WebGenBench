const form = document.getElementById('profile-form');
const cancelButton = document.getElementById('cancel-button');
const avatarInput = document.getElementById('avatar-input');
const avatarPreview = document.getElementById('avatar-preview');
const toast = document.getElementById('toast');
const navItems = document.querySelectorAll('.nav-item');

const originalValues = {
  fullname: form.elements.fullname.value,
  email: form.elements.email.value,
  jobtitle: form.elements.jobtitle.value,
  bio: form.elements.bio.value,
  avatar: avatarPreview.src
};

let toastTimer;

avatarInput.addEventListener('change', (event) => {
  const file = event.target.files[0];
  if (!file) return;

  if (file.size > 5 * 1024 * 1024) {
    avatarInput.value = '';
    return;
  }

  const reader = new FileReader();
  reader.onload = () => {
    avatarPreview.src = reader.result;
  };
  reader.readAsDataURL(file);
});

cancelButton.addEventListener('click', () => {
  form.elements.fullname.value = originalValues.fullname;
  form.elements.email.value = originalValues.email;
  form.elements.jobtitle.value = originalValues.jobtitle;
  form.elements.bio.value = originalValues.bio;
  avatarPreview.src = originalValues.avatar;
  avatarInput.value = '';
});

form.addEventListener('submit', (event) => {
  event.preventDefault();
  originalValues.fullname = form.elements.fullname.value;
  originalValues.email = form.elements.email.value;
  originalValues.jobtitle = form.elements.jobtitle.value;
  originalValues.bio = form.elements.bio.value;
  originalValues.avatar = avatarPreview.src;

  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3200);
});

navItems.forEach((item) => {
  item.addEventListener('click', () => {
    navItems.forEach((navItem) => navItem.classList.remove('active'));
    item.classList.add('active');

    document.querySelectorAll('.tab-panel').forEach((panel) => panel.classList.add('hidden'));
    document.getElementById(`${item.dataset.tab}-panel`).classList.remove('hidden');
  });
});
