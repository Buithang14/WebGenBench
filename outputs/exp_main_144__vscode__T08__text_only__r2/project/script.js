const header = document.getElementById('header');
const menuToggle = document.querySelector('.menu-toggle');
const navMenu = document.getElementById('nav-menu');

function setHeaderState() {
  header.classList.toggle('scrolled', window.scrollY > 10);
}

menuToggle.addEventListener('click', () => {
  const isOpen = menuToggle.classList.toggle('active');
  navMenu.classList.toggle('open', isOpen);
  menuToggle.setAttribute('aria-expanded', String(isOpen));
  menuToggle.setAttribute('aria-label', isOpen ? 'Đóng menu' : 'Mở menu');
});

navMenu.querySelectorAll('a').forEach((link) => {
  link.addEventListener('click', () => {
    menuToggle.classList.remove('active');
    navMenu.classList.remove('open');
    menuToggle.setAttribute('aria-expanded', 'false');
    menuToggle.setAttribute('aria-label', 'Mở menu');
  });
});

window.addEventListener('resize', () => {
  if (window.innerWidth > 820) {
    menuToggle.classList.remove('active');
    navMenu.classList.remove('open');
    menuToggle.setAttribute('aria-expanded', 'false');
  }
});

window.addEventListener('scroll', setHeaderState, { passive: true });
setHeaderState();
