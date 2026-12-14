const tabs = document.querySelectorAll('.nav-item');
const panels = {
  profile: document.getElementById('profilePanel'),
  security: document.getElementById('securityPanel'),
  notifications: document.getElementById('notificationsPanel')
};
const pageTitle = document.getElementById('pageTitle');
const titles = {
  profile: 'Thông tin chung',
  security: 'Bảo mật',
  notifications: 'Thông báo'
};

const form = document.getElementById('profileForm');
const avatarInput = document.getElementById('avatarInput');
const avatarPreview = document.getElementById('avatarPreview');
const miniAvatar = document.getElementById('miniAvatar');
const toast = document.getElementById('toast');
const bio = document.getElementById('bio');
const bioCount = document.getElementById('bioCount');
let toastTimer;

const originalState = {
  fullName: document.getElementById('fullName').value,
  email: document.getElementById('email').value,
  jobTitle: document.getElementById('jobTitle').value,
  bio: bio.value,
  avatar: avatarPreview.src
};

function updateBioCount() {
  bioCount.textContent = `${bio.value.length}/300`;
}

bio.addEventListener('input', updateBioCount);
updateBioCount();

tabs.forEach(tab => {
  tab.addEventListener('click', () => {
    const selected = tab.dataset.tab;
    tabs.forEach(item => {
      const isActive = item === tab;
      item.classList.toggle('active', isActive);
      item.setAttribute('aria-selected', String(isActive));
    });
    Object.entries(panels).forEach(([name, panel]) => {
      panel.classList.toggle('active', name === selected);
    });
    pageTitle.textContent = titles[selected];
  });
});

avatarInput.addEventListener('change', event => {
  const file = event.target.files[0];
  if (!file) return;

  if (!['image/jpeg', 'image/png'].includes(file.type)) {
    alert('Vui lòng chọn ảnh JPG hoặc PNG.');
    avatarInput.value = '';
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    alert('Ảnh phải nhỏ hơn 5MB.');
    avatarInput.value = '';
    return;
  }

  const reader = new FileReader();
  reader.onload = e => {
    avatarPreview.src = e.target.result;
    miniAvatar.src = e.target.result;
  };
  reader.readAsDataURL(file);
});

form.addEventListener('submit', event => {
  event.preventDefault();
  clearTimeout(toastTimer);
  toast.classList.add('show');
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3200);

  originalState.fullName = document.getElementById('fullName').value;
  originalState.email = document.getElementById('email').value;
  originalState.jobTitle = document.getElementById('jobTitle').value;
  originalState.bio = bio.value;
  originalState.avatar = avatarPreview.src;
});

document.getElementById('cancelBtn').addEventListener('click', () => {
  document.getElementById('fullName').value = originalState.fullName;
  document.getElementById('email').value = originalState.email;
  document.getElementById('jobTitle').value = originalState.jobTitle;
  bio.value = originalState.bio;
  avatarPreview.src = originalState.avatar;
  miniAvatar.src = originalState.avatar;
  avatarInput.value = '';
  updateBioCount();
});
