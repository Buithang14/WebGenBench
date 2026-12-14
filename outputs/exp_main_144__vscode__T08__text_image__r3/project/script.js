const menuToggle = document.querySelector('.menu-toggle');
const navMenu = document.querySelector('.nav-menu');
const navLinks = document.querySelectorAll('.nav-links a');

function closeMenu() {
  menuToggle.classList.remove('active');
  navMenu.classList.remove('open');
  menuToggle.setAttribute('aria-expanded', 'false');
  menuToggle.setAttribute('aria-label', 'Mở menu');
}

menuToggle.addEventListener('click', () => {
  const isOpen = navMenu.classList.toggle('open');
  menuToggle.classList.toggle('active', isOpen);
  menuToggle.setAttribute('aria-expanded', String(isOpen));
  menuToggle.setAttribute('aria-label', isOpen ? 'Đóng menu' : 'Mở menu');
});

navLinks.forEach((link) => link.addEventListener('click', closeMenu));

window.addEventListener('resize', () => {
  if (window.innerWidth > 760) closeMenu();
});

const demoButton = document.getElementById('demo-button');
const demoModal = document.getElementById('demo-modal');
const modalClose = document.querySelector('.modal-close');
const modalAction = document.querySelector('.modal-action');

function openDemo() {
  demoModal.hidden = false;
  document.body.style.overflow = 'hidden';
  modalClose.focus();
}

function closeDemo() {
  demoModal.hidden = true;
  document.body.style.overflow = '';
  demoButton.focus();
}

demoButton.addEventListener('click', openDemo);
modalClose.addEventListener('click', closeDemo);
modalAction.addEventListener('click', closeDemo);
demoModal.addEventListener('click', (event) => {
  if (event.target === demoModal) closeDemo();
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && !demoModal.hidden) closeDemo();
});
