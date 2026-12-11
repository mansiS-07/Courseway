const API_BASE_URL = "https://courseway.onrender.com";
const state = { token: localStorage.getItem('courseway_token'), user: null, courses: [], category: 'All', view: 'courses', adminTab: 'courses' };
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const escapeHtml = (value = '') => String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
let toastTimer;


async function api(path, options = {}) {
  const headers = {
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(state.token ? { Authorization: `Bearer ${state.token}` } : {}),
    ...(options.headers || {})
  };

  const response = await fetch(`${API_BASE_URL}/api${path}`, {
    ...options,
    headers
  });

  const payload = await response.json().catch(() => ({}));

  if (!response.ok) {
    if (response.status === 401 && state.token && !path.startsWith('/auth/')) {
      signOut(false);
    }
    throw new Error(payload.error || 'Something went wrong. Please try again.');
  }

  return payload;
}


function toast(message) {
  const el = $('#toast'); el.textContent = message; el.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
}

function setUser(user) {
  state.user = user;
  const chip = $('#user-chip'), account = $('#account-button'), avatar = $('#top-avatar');
  const initial = user ? (user.name || 'U').trim().charAt(0).toUpperCase() : 'G';
  $('.avatar', chip).textContent = initial; $('.user-chip-copy strong', chip).textContent = user?.name || 'Guest';
  $('.user-chip-copy span', chip).textContent = user ? (user.role === 'admin' ? 'Administrator' : 'Student account') : 'Welcome';
  account.textContent = user ? 'Sign out' : 'Sign in'; avatar.textContent = initial;
  $$('.auth-nav').forEach(el => el.classList.toggle('hidden', !user));
  $('#admin-nav-wrap').classList.toggle('hidden', user?.role !== 'admin');
  if (state.view === 'admin' && user?.role !== 'admin') showView('courses');
}

function signOut(showMessage = true) {
  localStorage.removeItem('courseway_token'); state.token = null; setUser(null);
  if (state.view !== 'courses') showView('courses');
  if (showMessage) toast('You have signed out.');
}

function showView(view) {
  if (view === 'mine' && !state.user) { openAuth(); return; }
  if (view === 'admin' && state.user?.role !== 'admin') { toast('Administrator access is required.'); return; }
  state.view = view;
  $$('.view').forEach(el => el.classList.toggle('active', el.id === `view-${view}`));
  $$('.nav-item[data-view]').forEach(el => el.classList.toggle('active', el.dataset.view === view));
  $('#crumb').textContent = ({ courses: 'Explore courses', mine: 'My learning', admin: 'Admin dashboard' })[view];
  if (view === 'mine') loadMine();
  if (view === 'admin') loadAdmin();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function loadCourses() {
  try {
    const data = await api('/courses'); state.courses = data.courses || []; renderCategories(); renderCourses();
  } catch (error) { $('#course-grid').innerHTML = `<div class="empty-state"><strong>Courses could not load</strong>${escapeHtml(error.message)}</div>`; }
}

function renderCategories() {
  const categories = ['All', ...new Set(state.courses.map(course => course.category))];
  $('#category-filters').innerHTML = categories.map(category => `<button class="filter-chip ${category === state.category ? 'active' : ''}" data-category="${escapeHtml(category)}">${escapeHtml(category)}</button>`).join('');
}

function courseCard(course, enrolled = false) {
  const full = course.available_seats <= 0;
  const action = enrolled
    ? `<button class="course-action link-action" data-drop="${course.id}">Leave course</button>`
    : `<button class="course-action" data-enroll="${course.id}" ${full ? 'disabled' : ''}>${full ? 'Full' : 'Enroll ↗'}</button>`;
  return `<article class="course-card"><div class="course-card-top"><span class="category-pill">${escapeHtml(course.category)}</span><span class="seats">${enrolled ? 'You’re enrolled' : full ? 'No seats left' : `${course.available_seats} seats left`}</span></div><h3>${escapeHtml(course.title)}</h3><p>${escapeHtml(course.description)}</p><div class="course-card-foot"><span class="instructor">with ${escapeHtml(course.instructor)}</span>${action}</div></article>`;
}

function renderCourses() {
  const term = $('#course-search').value.trim().toLowerCase();
  const courses = state.courses.filter(course => (state.category === 'All' || course.category === state.category) && (!term || `${course.title} ${course.description} ${course.instructor} ${course.category}`.toLowerCase().includes(term)));
  $('#result-count').textContent = `${courses.length} ${courses.length === 1 ? 'course' : 'courses'}`;
  $('#course-grid').innerHTML = courses.length ? courses.map(course => courseCard(course)).join('') : '<div class="empty-state"><strong>No courses found</strong>Try a different search or category.</div>';
}


async function loadMine() {
  const container = $('#my-enrollments');
  container.innerHTML = '<div class="empty-state">Loading your courses…</div>';

  try {
    const data = await api('/enrollments/mine');

    container.innerHTML = data.enrollments.length
      ? data.enrollments.map(item => courseCard({
          ...item,
          id: item.course_id,
          title: item.course_title,
          instructor: 'Enrolled student',
          description: `You joined this course on ${new Date(item.enrolled_at).toLocaleDateString()}.`,
          category: 'My course',
          available_seats: 0
        }, true)).join('')
      : '<div class="empty-state"><strong>Your learning journey is ready</strong>You have not enrolled in a course yet. Explore the catalog to find a good fit.</div>';

  } catch (error) {
    container.innerHTML = `<div class="empty-state"><strong>Could not load enrollments</strong>${escapeHtml(error.message)}</div>`;
  }
}


async function enroll(courseId) {
  if (!state.user) { openAuth(); return; }
  try { await api(`/enrollments/${courseId}`, { method: 'POST', body: '{}' }); toast('You are enrolled. Nice choice!'); await loadCourses(); if (state.view === 'mine') loadMine(); }
  catch (error) { toast(error.message); }
}

async function dropCourse(courseId) {
  try { await api(`/enrollments/${courseId}`, { method: 'DELETE' }); toast('You have left the course.'); loadMine(); loadCourses(); }
  catch (error) { toast(error.message); }
}

function openAuth(mode = 'login') {
  $('#auth-modal').classList.remove('hidden'); setAuthMode(mode); $('#auth-error').textContent = '';
}
function closeModal(modal) { modal.classList.add('hidden'); }
function setAuthMode(mode) {
  const registering = mode === 'register';
  $$('.auth-mode').forEach(button => button.classList.toggle('active', button.dataset.mode === mode));
  $('#name-field').classList.toggle('hidden', !registering);
  $('#name-field input').required = registering;
  $('#auth-title').textContent = registering ? 'Start something good.' : 'Good to have you here.';
  $('#auth-subtitle').textContent = registering ? 'Create an account and find your next course.' : 'Sign in to save your spot in a course.';
  $('#auth-submit').innerHTML = `${registering ? 'Create account' : 'Sign in'} <span>↗</span>`;
  $('#auth-form').dataset.mode = mode;
  $('#auth-form [name=password]').autocomplete = registering ? 'new-password' : 'current-password';
}

$('#auth-form').addEventListener('submit', async event => {
  event.preventDefault(); const form = new FormData(event.currentTarget), mode = event.currentTarget.dataset.mode;
  const body = { email: form.get('email'), password: form.get('password') };
  if (mode === 'register') body.name = form.get('name');
  const button = $('#auth-submit'); button.disabled = true; $('#auth-error').textContent = '';
  try {
    const data = await api(`/auth/${mode}`, { method: 'POST', body: JSON.stringify(body) });
    state.token = data.access_token; localStorage.setItem('courseway_token', state.token); setUser(data.user);
    closeModal($('#auth-modal')); event.currentTarget.reset(); toast(`Welcome${data.user.name ? `, ${data.user.name.split(' ')[0]}` : ''}!`);
    await loadCourses(); if (state.view === 'mine') loadMine();
  } catch (error) { $('#auth-error').textContent = error.message; }
  finally { button.disabled = false; }
});

async function loadAdmin() {
  try {
    const [overview, courses] = await Promise.all([api('/admin/overview'), api('/admin/courses')]);
    $('#admin-stats').innerHTML = [['Total courses', overview.stats.courses], ['Active courses', overview.stats.active_courses], ['Students', overview.stats.students], ['Active enrollments', overview.stats.enrollments]].map((item, index) => `<div class="stat-card"><span>${item[0]}</span><strong class="${index === 3 ? 'stat-accent' : ''}">${item[1]}</strong></div>`).join('');
    state.adminCourses = courses.courses;
    if (state.adminTab === 'courses') renderAdminCourses(); else loadAdminEnrollments();
  } catch (error) { $('#admin-panel').innerHTML = `<div class="empty-state"><strong>Dashboard could not load</strong>${escapeHtml(error.message)}</div>`; }
}

function renderAdminCourses() {
  const rows = state.adminCourses || [];
  $('#admin-panel').innerHTML = `<div class="table-wrap"><table class="data-table"><thead><tr><th>Course</th><th>Category</th><th>Instructor</th><th>Seats</th><th>Status</th><th>Actions</th></tr></thead><tbody>${rows.map(course => `<tr><td>${escapeHtml(course.title)}</td><td>${escapeHtml(course.category)}</td><td>${escapeHtml(course.instructor)}</td><td>${course.enrolled_count} / ${course.capacity}</td><td><span class="status-pill ${course.is_active ? '' : 'inactive'}">${course.is_active ? 'Active' : 'Hidden'}</span></td><td><button class="table-action" data-edit="${course.id}">Edit</button><button class="table-action danger" data-hide="${course.id}" ${course.is_active ? '' : 'disabled'}>Hide</button></td></tr>`).join('') || '<tr><td colspan="6">No courses yet.</td></tr>'}</tbody></table></div>`;
}

async function loadAdminEnrollments() {
  $('#admin-panel').innerHTML = '<div class="empty-state">Loading records…</div>';
  try {
    const data = await api('/admin/enrollments');
    $('#admin-panel').innerHTML = `<div class="table-wrap"><table class="data-table"><thead><tr><th>Student</th><th>Email</th><th>Course</th><th>Status</th><th>Enrolled</th></tr></thead><tbody>${data.enrollments.map(row => `<tr><td>${escapeHtml(row.student_name)}</td><td>${escapeHtml(row.student_email)}</td><td>${escapeHtml(row.course_title)}</td><td><span class="status-pill ${row.status === 'dropped' ? 'dropped' : ''}">${escapeHtml(row.status)}</span></td><td>${new Date(row.enrolled_at).toLocaleDateString()}</td></tr>`).join('') || '<tr><td colspan="5">No enrollment records yet.</td></tr>'}</tbody></table></div>`;
  } catch (error) { $('#admin-panel').innerHTML = `<div class="empty-state"><strong>Records could not load</strong>${escapeHtml(error.message)}</div>`; }
}

function openCourseForm(course = null) {
  const form = $('#course-form'); form.reset();
  $('#course-form-title').textContent = course ? 'Edit course' : 'Add a course';
  form.elements.id.value = course?.id || ''; form.elements.title.value = course?.title || '';
  form.elements.description.value = course?.description || ''; form.elements.category.value = course?.category || '';
  form.elements.instructor.value = course?.instructor || ''; form.elements.capacity.value = course?.capacity || 30;
  $('#course-form-error').textContent = ''; $('#course-modal').classList.remove('hidden');
}

$('#course-form').addEventListener('submit', async event => {
  event.preventDefault(); const form = event.currentTarget;
  const id = form.elements.id.value;
  const body = Object.fromEntries(['title','description','category','instructor'].map(name => [name, form.elements[name].value]));
  body.capacity = Number(form.elements.capacity.value);
  const button = form.querySelector('[type=submit]'); button.disabled = true;
  try { await api(id ? `/admin/courses/${id}` : '/admin/courses', { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) }); closeModal($('#course-modal')); toast(id ? 'Course details updated.' : 'Course added to the catalog.'); await loadAdmin(); await loadCourses(); }
  catch (error) { $('#course-form-error').textContent = error.message; }
  finally { button.disabled = false; }
});

document.addEventListener('click', async event => {
  const backdrop = event.target.closest('.modal-backdrop');
  if (backdrop) { closeModal(backdrop.closest('.modal')); return; }
  const target = event.target.closest('button'); if (!target) return;
  if (target.dataset.view) showView(target.dataset.view);
  if (target.dataset.go) showView(target.dataset.go);
  if (target.hasAttribute('data-close')) closeModal(target.closest('.modal'));
  if (target.dataset.mode) setAuthMode(target.dataset.mode);
  if (target.dataset.category) { state.category = target.dataset.category; renderCategories(); renderCourses(); }
  if (target.dataset.enroll) enroll(target.dataset.enroll);
  if (target.dataset.drop) dropCourse(target.dataset.drop);
  if (target.dataset.adminTab) { state.adminTab = target.dataset.adminTab; $$('.admin-tab').forEach(btn => btn.classList.toggle('active', btn === target)); state.adminTab === 'courses' ? renderAdminCourses() : loadAdminEnrollments(); }
  if (target.id === 'account-button') state.user ? signOut() : openAuth();
  if (target.id === 'top-avatar') state.user ? signOut() : openAuth();
  if (target.id === 'browse-button') $('#course-search').focus();
  if (target.id === 'add-course') openCourseForm();
  if (target.dataset.edit) openCourseForm(state.adminCourses.find(course => course.id === target.dataset.edit));
  if (target.dataset.hide) {
    if (confirm('Hide this course from the student catalog? Existing enrollment records will stay available.')) {
      try { await api(`/admin/courses/${target.dataset.hide}`, { method: 'DELETE' }); toast('Course hidden from the catalog.'); await loadAdmin(); await loadCourses(); }
      catch (error) { toast(error.message); }
    }
  }
});

$('#course-search').addEventListener('input', renderCourses);
document.addEventListener('keydown', event => { if (event.key === 'Escape') $$('.modal:not(.hidden)').forEach(closeModal); });

async function init() {
  await loadCourses();
  if (state.token) {
    try { const data = await api('/auth/me'); setUser(data.user); }
    catch { localStorage.removeItem('courseway_token'); state.token = null; setUser(null); }
  }
}
init();
