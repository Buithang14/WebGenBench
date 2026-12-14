const sidebar = document.getElementById('sidebar');
const menuButton = document.getElementById('menuButton');
const collapseButton = document.getElementById('sidebarCollapse');
const searchInput = document.getElementById('searchInput');
const transactionBody = document.getElementById('transactionBody');
const noResults = document.getElementById('noResults');

menuButton.addEventListener('click', () => {
  sidebar.classList.toggle('open');
});

collapseButton.addEventListener('click', () => {
  if (window.innerWidth <= 760) {
    sidebar.classList.remove('open');
  } else {
    document.body.classList.toggle('sidebar-collapsed');
  }
});

document.querySelectorAll('.nav-item').forEach((item) => {
  item.addEventListener('click', (event) => {
    event.preventDefault();
    document.querySelectorAll('.nav-item').forEach((link) => link.classList.remove('active'));
    item.classList.add('active');
    if (window.innerWidth <= 760) sidebar.classList.remove('open');
  });
});

searchInput.addEventListener('input', () => {
  const query = searchInput.value.trim().toLowerCase();
  let visibleCount = 0;

  transactionBody.querySelectorAll('tr').forEach((row) => {
    const matches = row.textContent.toLowerCase().includes(query);
    row.style.display = matches ? '' : 'none';
    if (matches) visibleCount += 1;
  });

  noResults.style.display = visibleCount === 0 ? 'block' : 'none';
});

window.addEventListener('resize', () => {
  if (window.innerWidth > 760) sidebar.classList.remove('open');
});
