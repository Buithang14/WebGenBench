const searchInput = document.getElementById('searchInput');
const tableBody = document.getElementById('transactionTable');
const emptyState = document.getElementById('emptyState');
const menuButton = document.getElementById('menuButton');
const sidebar = document.getElementById('sidebar');
const sidebarOverlay = document.getElementById('sidebarOverlay');

function filterTransactions() {
  const query = searchInput.value.trim().toLowerCase();
  const rows = [...tableBody.querySelectorAll('tr')];
  let visibleCount = 0;

  rows.forEach((row) => {
    const matches = row.textContent.toLowerCase().includes(query);
    row.style.display = matches ? '' : 'none';
    if (matches) visibleCount += 1;
  });

  emptyState.style.display = visibleCount === 0 ? 'block' : 'none';
}

searchInput.addEventListener('input', filterTransactions);

function toggleSidebar(open) {
  sidebar.classList.toggle('open', open);
  sidebarOverlay.classList.toggle('open', open);
  menuButton.setAttribute('aria-expanded', String(open));
}

menuButton.addEventListener('click', () => {
  toggleSidebar(!sidebar.classList.contains('open'));
});

sidebarOverlay.addEventListener('click', () => toggleSidebar(false));

window.addEventListener('resize', () => {
  if (window.innerWidth > 760) toggleSidebar(false);
});

document.addEventListener('keydown', (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    searchInput.focus();
  }

  if (event.key === 'Escape') {
    searchInput.blur();
    toggleSidebar(false);
  }
});
