const root = document.querySelector('#app');
const months = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const categories = [
  ['heritage', '🏛', 'Heritage'], ['beach', '🏖', 'Beaches'], ['nature', '🌿', 'Nature'],
  ['spiritual', '🙏', 'Spiritual'], ['culture', '🎨', 'Culture'], ['wildlife', '🦁', 'Wildlife'],
  ['adventure', '🧗', 'Adventure'], ['landmark', '🏟', 'Landmarks']
];
// Area-style records are not single-sight attractions; keep them explicitly labelled.
const localityBadgeLabels = {
  'town-and-regional-attraction': 'Town / locality', 'local-attraction': 'Locality / area',
  'city': 'City / town', 'hill-station': 'Hill station', 'attraction': 'Attraction / area'
};
const localityFilterLabels = {
  'town-and-regional-attraction': '🏙 Towns & localities', 'local-attraction': '🏙 Localities & areas',
  'city': '🏙 Cities & towns', 'hill-station': '⛰ Hill stations', 'attraction': '📍 General attractions'
};
const shortMonth = n => months[n - 1].slice(0, 3);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Editorial fields without a field-level source are stored as this sentinel.
const UNKNOWN_VALUE = 'Not yet documented.';
const documentedValue = value => {
  const text = String(value ?? '').trim();
  return text && text !== UNKNOWN_VALUE ? text : '';
};
const fallbackImage = state => state ? `/assets/states/${state}.jpg` : '/assets/state-cover.svg';
const image = (url, state) => url || fallbackImage(state);
// Additive WebP siblings are generated offline by scripts/build_webp.py; the
// original JPEG/PNG src stays in place for attribution and older browsers.
const webpVariant = url => (typeof url === 'string' && /^\/assets\/.+\.(jpe?g|png)$/i.test(url))
  ? url.replace(/\.(jpe?g|png)$/i, '-960.webp') : '';
const imgTag = (url, alt, attrs = '') => {
  const webp = esc(webpVariant(url));
  const tag = `<img src="${esc(url)}" alt="${esc(alt)}"${attrs ? ' ' + attrs : ''}>`;
  return webp ? `<picture><source type="image/webp" srcset="${webp}">${tag}</picture>` : tag;
};
// Capture-phase listener replaces inline onerror attributes so image fallbacks
// work under a strict CSP without any executable inline markup.
document.addEventListener('error', event => {
  const img = event.target;
  if (!(img instanceof HTMLImageElement)) return;
  if (img.dataset.fallbackSrc) {
    const fallback = img.dataset.fallbackSrc;
    delete img.dataset.fallbackSrc;
    img.src = fallback;
  } else if (img.dataset.removeOnError) {
    img.parentElement?.classList.add('image-missing');
    img.remove();
  }
}, true);
// Leaflet is loaded only on pages that show a map; client-side navigation
// fetches it on demand so non-map pages never pay for it.
// Self-hosted copies of the exact upstream releases (Leaflet 1.9.4,
// Leaflet.markercluster 1.5.3) so map pages need no third-party script/CSS origin.
const LEAFLET_ASSETS = [
  ['/vendor/leaflet/leaflet.css', 'link'],
  ['/vendor/leaflet/MarkerCluster.css', 'link'],
  ['/vendor/leaflet/MarkerCluster.Default.css', 'link'],
  ['/vendor/leaflet/leaflet.js', 'script'],
  ['/vendor/leaflet/leaflet.markercluster.js', 'script']
];
let leafletPromise = null;
function loadLeaflet() {
  if (window.L && window.L.markerClusterGroup) return Promise.resolve();
  if (leafletPromise) return leafletPromise;
  leafletPromise = Promise.all(LEAFLET_ASSETS.map(([url, tag]) => new Promise((resolve, reject) => {
    const el = document.createElement(tag);
    if (tag === 'link') { el.rel = 'stylesheet'; el.href = url; }
    else { el.src = url; el.async = true; }
    el.onload = resolve;
    el.onerror = reject;
    document.head.appendChild(el);
  }))).catch(error => { leafletPromise = null; throw error; });
  return leafletPromise;
}
const readList = key => { try { const data = JSON.parse(localStorage.getItem(key) || '[]'); return Array.isArray(data) ? data.filter(x => typeof x === 'string') : []; } catch { return []; } };
let saved = new Set(readList('india-locally-saved'));
let recent = readList('india-locally-recent');
let routeVersion = 0;

function updateCount() { const count = document.querySelector('#saved-count'); if (count) count.textContent = saved.size; }
function syncSavedButtons(scope = document) {
  scope.querySelectorAll('[data-save]').forEach(button => {
    const slug = button.dataset.save;
    const isSaved = saved.has(slug);
    const labelName = button.dataset.name
      || (button.getAttribute('aria-label') || '').replace(/^(Save|Saved|Remove from saved)\s*/i, '').trim()
      || button.closest('.card, .place-header, article')?.querySelector('h1, h2, h3')?.textContent?.trim()
      || slug;
    button.textContent = isSaved ? '♥ Saved' : '♡ Save';
    button.setAttribute('aria-pressed', isSaved ? 'true' : 'false');
    button.setAttribute('aria-label', `${isSaved ? 'Saved' : 'Save'} ${labelName}`);
  });
}
function saveRecent(slug) {
  recent = [slug, ...recent.filter(item => item !== slug)].slice(0, 5);
  try { localStorage.setItem('india-locally-recent', JSON.stringify(recent)); } catch { /* optional enhancement */ }
  renderProfile();
}

// Traveler profile: a device-local identity, not an account. Everything lives
// under india-locally-* keys so it can be cleared from the drawer.
const PROFILE_KEY = 'india-locally-profile';
const COLLECTIONS_KEY = 'india-locally-collections';
const AVATAR_PRESETS = ['🧭', '🏛', '🏖', '🌿', '🙏', '🎨', '🦁', '🧗'];
const PHOTO_AVATAR = /^data:image\/(?:jpeg|png|webp|gif);base64,/;
const emptyProfile = () => ({ name: '', interests: [], avatar: '' });
function readProfile() {
  try {
    const raw = JSON.parse(localStorage.getItem(PROFILE_KEY) || '{}');
    const avatar = typeof raw.avatar === 'string' && (PHOTO_AVATAR.test(raw.avatar) || AVATAR_PRESETS.includes(raw.avatar)) ? raw.avatar : '';
    return {
      name: typeof raw.name === 'string' ? raw.name.slice(0, 40) : '',
      interests: Array.isArray(raw.interests) ? raw.interests.filter(value => categories.some(c => c[0] === value)) : [],
      avatar
    };
  } catch { return emptyProfile(); }
}
function readCollections() {
  try {
    const data = JSON.parse(localStorage.getItem(COLLECTIONS_KEY) || '[]');
    if (!Array.isArray(data)) return [];
    return data.filter(item => item && typeof item.id === 'string' && typeof item.name === 'string').map(item => ({
      id: item.id,
      name: item.name.slice(0, 40),
      slugs: Array.isArray(item.slugs) ? item.slugs.filter(slug => typeof slug === 'string') : []
    }));
  } catch { return []; }
}
let profile = readProfile();
let collections = readCollections();
let profilePlaces = null;
let profilePlacesPromise = null;
function persistProfile() {
  try { localStorage.setItem(PROFILE_KEY, JSON.stringify(profile)); } catch { /* optional enhancement */ }
}
function persistCollections() {
  try { localStorage.setItem(COLLECTIONS_KEY, JSON.stringify(collections)); } catch { /* optional enhancement */ }
}
function profileStatus(message) {
  const status = document.querySelector('#profile-status');
  if (status) status.textContent = message;
}
async function loadPlaces() {
  if (profilePlaces) return profilePlaces;
  if (!profilePlacesPromise) {
    profilePlacesPromise = api('places')
      .then(places => { profilePlaces = places; return places; })
      .catch(error => { profilePlacesPromise = null; throw error; });
  }
  return profilePlacesPromise;
}
async function profilePlacesList() {
  return loadPlaces();
}
function profileInitial() {
  const name = profile.name.trim();
  return name ? name.charAt(0).toUpperCase() : '🧭';
}
function downscaleAvatar(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = reject;
    reader.onload = () => {
      const source = new Image();
      source.onerror = reject;
      source.onload = () => {
        const size = 128;
        const canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        const context = canvas.getContext('2d');
        const scale = Math.max(size / source.width, size / source.height);
        const width = source.width * scale;
        const height = source.height * scale;
        context.drawImage(source, (size - width) / 2, (size - height) / 2, width, height);
        resolve(canvas.toDataURL('image/jpeg', 0.82));
      };
      source.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}
async function copyText(text) {
  try {
    if (navigator.clipboard?.writeText) { await navigator.clipboard.writeText(text); return true; }
  } catch { /* fall through to the legacy path */ }
  try {
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    const copied = document.execCommand('copy');
    area.remove();
    return copied;
  } catch { return false; }
}
function renderAvatar() {
  const avatar = document.querySelector('#profile-avatar');
  if (avatar) {
    const uploaded = PHOTO_AVATAR.test(profile.avatar);
    avatar.classList.toggle('has-photo', uploaded);
    avatar.innerHTML = uploaded ? `<img src="${profile.avatar}" alt="">` : esc(profile.avatar || profileInitial());
  }
  const options = document.querySelector('#profile-avatar-options');
  if (!options) return;
  const choices = [{ value: '', label: profileInitial() }, ...AVATAR_PRESETS.map(value => ({ value, label: value }))];
  options.innerHTML = choices.map(({ value, label }) => `<button type="button" class="profile-avatar-option${profile.avatar === value ? ' active' : ''}" data-avatar="${esc(value)}" aria-pressed="${profile.avatar === value}" aria-label="${value ? `Use the ${esc(label)} avatar` : 'Use my initial as the avatar'}">${esc(label)}</button>`).join('');
}
function collectionShareUrl(collection) {
  return `${location.origin}/saved?places=${collection.slugs.map(encodeURIComponent).join(',')}&name=${encodeURIComponent(collection.name)}`;
}
function renderCollections() {
  const list = document.querySelector('#profile-collection-list');
  if (!list) return;
  list.innerHTML = collections.length ? collections.map(collection => `
    <li class="profile-collection" data-collection="${esc(collection.id)}">
      <div class="profile-collection-head"><strong>${esc(collection.name)}</strong><span class="profile-badge">${collection.slugs.length}</span></div>
      <div class="profile-collection-actions">
        <button type="button" data-collection-add="${esc(collection.id)}">Add saved places</button>
        <button type="button" data-collection-copy="${esc(collection.id)}">Copy link</button>
        <button type="button" class="profile-collection-delete" data-collection-delete="${esc(collection.id)}" aria-label="Delete ${esc(collection.name)}">Delete</button>
      </div>
    </li>`).join('') : '<li class="profile-empty">Create a collection to group saved places into a shareable route.</li>';
}
async function renderPersonalisedRow() {
  const section = document.querySelector('#personalised-section');
  const container = document.querySelector('#personalised-cards');
  const heading = document.querySelector('#personalised-heading');
  if (!section || !container) return;
  if (!profile.interests.length && !saved.size && !recent.length) {
    section.hidden = true;
    container.innerHTML = '';
    return;
  }
  try {
    const params = new URLSearchParams();
    if (profile.interests.length) params.set('interests', profile.interests.join(','));
    if (saved.size) params.set('saved', [...saved].slice(0, 10).join(','));
    if (recent.length) params.set('recent', recent.slice(0, 10).join(','));
    params.set('limit', '6');
    const data = await api('recommendations?' + params.toString());
    const matches = Array.isArray(data.items) ? data.items : [];
    if (!matches.length) { section.hidden = true; container.innerHTML = ''; return; }
    if (heading) {
      const labels = profile.interests.map(categoryLabel);
      if (labels.length) {
        const joined = labels.length === 1 ? labels[0] : `${labels.slice(0, -1).join(', ')} and ${labels[labels.length - 1]}`;
        heading.textContent = `Because you like ${joined}`;
      } else if (saved.size) {
        heading.textContent = 'More like your saved places';
      } else {
        heading.textContent = 'Related to places you viewed';
      }
    }
    container.innerHTML = matches.map(placeCard).join('');
    section.hidden = false;
    syncSavedButtons(container);
  } catch { section.hidden = true; }
}
async function renderProfile() {
  const drawer = document.querySelector('#profile-drawer');
  if (!drawer) return;
  const name = profile.name.trim();
  const display = document.querySelector('#profile-name-display');
  const nameInput = document.querySelector('#profile-name');
  const count = document.querySelector('#profile-saved-count');
  const chips = document.querySelector('#profile-interests');
  renderAvatar();
  renderCollections();
  if (display) display.textContent = name || 'Guest traveler';
  if (nameInput && document.activeElement !== nameInput) nameInput.value = profile.name;
  if (count) count.textContent = saved.size;
  if (chips && chips.dataset.ready !== 'true') {
    chips.innerHTML = categories.map(([value, icon, label]) => `<label class="profile-chip"><input type="checkbox" name="interests" value="${esc(value)}"${profile.interests.includes(value) ? ' checked' : ''}><span>${icon} ${esc(label)}</span></label>`).join('');
    chips.dataset.ready = 'true';
  }
  if (chips) chips.querySelectorAll('input').forEach(input => { input.checked = profile.interests.includes(input.value); });
  if (!drawer.classList.contains('open')) return;
  const savedList = document.querySelector('#profile-saved-list');
  const recentList = document.querySelector('#profile-recent-list');
  try {
    const places = await profilePlacesList();
    const bySlug = new Map(places.map(place => [place.slug, place]));
    const linkFor = slug => {
      const place = bySlug.get(slug);
      return `<li><a href="/place/${esc(slug)}">${esc(place ? place.name : slug.replace(/-/g, ' '))}</a></li>`;
    };
    if (savedList) savedList.innerHTML = saved.size ? [...saved].map(linkFor).join('') : '<li class="profile-empty">No saved places yet. Tap ♡ on any destination.</li>';
    if (recentList) recentList.innerHTML = recent.length ? recent.map(linkFor).join('') : '<li class="profile-empty">Places you view will appear here.</li>';
  } catch { /* the lists are optional enhancements */ }
}
function profileFocusable() {
  const drawer = document.querySelector('#profile-drawer');
  if (!drawer) return [];
  return [...drawer.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')]
    .filter(element => element.getClientRects().length > 0);
}
function setBackgroundInert(inert) {
  const drawer = document.querySelector('#profile-drawer');
  const scrim = document.querySelector('#profile-scrim');
  [...document.body.children].forEach(element => {
    if (element === drawer || element === scrim || !['MAIN', 'FOOTER', 'DIV'].includes(element.tagName)) return;
    // Keep the header interactive so the profile toggle (which becomes the close "X") still works.
    element.inert = inert;
  });
}
let profileReturnFocus = null;
function setProfileOpen(open) {
  const drawer = document.querySelector('#profile-drawer');
  const toggle = document.querySelector('#profile-toggle');
  const scrim = document.querySelector('#profile-scrim');
  if (!drawer || !toggle) return;
  if (open === drawer.classList.contains('open')) return;
  drawer.classList.toggle('open', open);
  drawer.setAttribute('aria-hidden', String(!open));
  drawer.inert = !open;
  toggle.setAttribute('aria-expanded', String(open));
  toggle.setAttribute('aria-label', open ? 'Close traveler profile' : 'Open traveler profile');
  document.body.classList.toggle('profile-open', open);
  if (scrim) scrim.hidden = !open;
  setBackgroundInert(open);
  profileStatus('');
  if (open) {
    profileReturnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : toggle;
    renderProfile();
    setTimeout(() => (profileFocusable()[0] || drawer).focus(), 60);
  } else {
    const target = profileReturnFocus && document.contains(profileReturnFocus) ? profileReturnFocus : toggle;
    profileReturnFocus = null;
    target.focus();
  }
}
function updateProfileThemeLabel() {
  const button = document.querySelector('#profile-theme');
  if (!button) return;
  button.textContent = document.body.dataset.theme === 'dark' ? '☀ Switch to light mode' : '☾ Switch to dark mode';
}
function updateThemeButtons() {
  const dark = document.body.dataset.theme === 'dark';
  const navTheme = document.querySelector('#theme-toggle');
  if (navTheme) {
    navTheme.innerHTML = dark ? '☀ <span>Light</span>' : '☾ <span>Dark</span>';
    navTheme.setAttribute('aria-label', dark ? 'Light theme' : 'Dark theme');
  }
  updateProfileThemeLabel();
}
function categoryLabel(value) { return categories.find(item => item[0] === value)?.[2] || localityBadgeLabels[value] || value || 'Destination'; }
function saveButton(p) {
  const isSaved = saved.has(p.slug);
  return `<button class="save" data-save="${esc(p.slug)}" data-name="${esc(p.name)}" aria-pressed="${isSaved}" aria-label="${isSaved ? 'Saved' : 'Save'} ${esc(p.name)}">${isSaved ? '♥ Saved' : '♡ Save'}</button>`;
}
function collapseAddressRepeats(address) {
  const parts = [];
  address.split(',').forEach(part => {
    const cleaned = part.trim();
    if (cleaned && (!parts.length || cleaned.toLowerCase() !== parts[parts.length - 1].toLowerCase())) parts.push(cleaned);
  });
  return parts.join(', ');
}
function displayLocation(p) {
  const address = collapseAddressRepeats((p.address || '').trim());
  if (address && !/^Check locally\b/i.test(address)) return address;
  const district = (p.district || '').trim();
  const state = (p.state || '').trim();
  if (district && state && district.toLowerCase() !== state.toLowerCase()) return `${district}, ${state}`;
  return district || state || '';
}
function placeCard(p) {
  let badge = categoryLabel(p.category);
  if (p.heritage_designation === 'world_heritage_site') badge = 'UNESCO World Heritage';
  else if (p.heritage_designation === 'component_site') badge = 'UNESCO Component';
  else if (p.heritage_designation === 'tentative_list') badge = 'UNESCO Tentative List';
  const placeArtwork = p.image_url || `/assets/places/${p.slug}.jpg`;
  const timing = p.best_months.length ? `Best in ${p.best_months.map(shortMonth).join(' · ')}` : '';
  const feeText = documentedValue(p.entry_fee);
  const feeBadge = feeText ? `<span class="badge fee-badge">🎟 ${esc(feeText)}</span>` : '';
  const accessibilityLabels = { accessible: '♿ Accessible', partial: '♿ Partial access', not_accessible: '♿ Not accessible' };
  const accessibilityBadge = accessibilityLabels[p.accessibility_status]
    ? `<span class="badge accessibility-badge">${accessibilityLabels[p.accessibility_status]}</span>`
    : '';
  const locationText = displayLocation(p);
  const locationDisplay = locationText ? `📍 ${esc(locationText)}` : '';
  const reason = p.reason ? `<p class="card-reason">${esc(p.reason)}</p>` : '';
  return `<article class="card place-card" data-category="${esc(p.category)}"><a href="/place/${esc(p.slug)}" class="art">${imgTag(placeArtwork, `${p.name} destination photo`, 'loading="lazy" decoding="async" data-fallback-src="/assets/places/' + esc(p.slug) + '.jpg"')}<span class="badge">${esc(badge)}</span>${feeBadge}${accessibilityBadge}</a><div class="card-body"><div class="meta">${locationDisplay}</div><h3><a href="/place/${esc(p.slug)}">${esc(p.name)}</a></h3>${reason}<p>${esc(p.description)}</p><div class="card-bottom"><span>${timing}</span>${saveButton(p)}</div></div></article>`;
}
function regionCard(r, kind) {
  const initials = r.name.split(/\s+/).map(word => word[0]).slice(0, 2).join('');
  const cover = r.cover_image_url
    ? `<div class="art">${imgTag(r.cover_image_url, `${r.name} destination image`, 'loading="lazy" decoding="async" data-remove-on-error="true"')}</div>`
    : `<div class="directory-art" aria-hidden="true"><strong>${esc(initials)}</strong></div>`;
  const sparse = r.place_count < 10;
  const sparseBadge = sparse ? '<span class="badge sparse-badge">Expanding coverage…</span>' : '';
  return `<a class="card region-card" href="/state/${esc(r.slug)}">${cover}<div class="card-body"><div class="meta">${kind} · ${r.district_count} districts</div><h3>${esc(r.name)} <span class="arrow">↗</span>${sparseBadge}</h3><p>${esc(r.description)}</p><div class="card-bottom"><span>${r.place_count} detailed places</span><span class="source">Explore</span></div></div></a>`;
}
function cards(items) { return items.length ? `<div class="cards">${items.map(placeCard).join('')}</div>` : '<p class="empty">No places match yet. Try another month or filter. Our pilot directory is still small.</p>'; }
function skeletonCards(count = 3) { return `<div class="cards skeleton-cards">${Array.from({length: count}, () => '<div class="skeleton-card"><div class="skeleton skeleton-image"></div><div class="skeleton skeleton-line"></div><div class="skeleton skeleton-line short"></div></div>').join('')}</div>`; }
function categoryChips() { return categories.map(([value, icon, label]) => `<a class="category-chip" href="/explore?category=${value}"><span>${icon}</span>${label}</a>`).join(''); }
const FESTIVAL_SOURCE_LABELS = {
  official_festival: 'Official festival page ↗',
  official_announcement: 'Official announcement ↗',
  reference: 'Reference ↗',
  state_tourism: 'State tourism site ↗'
};
function festivalSourceLabel(f) { return f.source_label || FESTIVAL_SOURCE_LABELS[f.source_kind || ''] || 'Source ↗'; }
function festivalCards(items) {
  return items.length ? `<div class="cards two">${items.map(f => {
    const locations = (f.districts || []).map(d => `<span class="festival-location">📍 <strong>${esc(d.state || '')}</strong>: <a href="/district/${esc(d.slug)}">${esc(d.name)}</a></span>`).join(' ');
    const sourceLink = f.source_url ? `<a class="source" href="${esc(f.source_url)}" target="_blank" rel="noopener noreferrer">${esc(festivalSourceLabel(f))}</a>` : '';
    const dateLabel = f.date_label || 'Recurring seasonal window; exact dates not announced';
    return `<article class="card festival-card"><div class="card-body"><div class="meta">${locations || '<span class="festival-location">📍 Pan-India</span>'}</div><h3>${esc(f.name)}</h3><p>${esc(f.description)}</p><div class="card-bottom"><span>🗓 ${esc(dateLabel)}</span>${sourceLink}</div></div></article>`;
  }).join('')}</div>` : '<p class="empty">No festivals recorded for this selection yet.</p>';
}
function breadcrumb(items) { return `<div class="breadcrumb"><a href="/">Home</a>${items.map(([label, link]) => ` / ${link ? `<a href="${link}">${esc(label)}</a>` : esc(label)}`).join('')}</div>`; }
function homeSearch() { return `<form id="home-search" class="hero-search"><span aria-hidden="true">⌕</span><input name="q" placeholder="Search destinations, states or districts…" aria-label="Search destinations"><button type="submit">Search</button></form>`; }

async function api(path) {
  const response = await fetch('/api/' + path);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === 'string' ? error.detail : 'We could not load this page. Please try again.');
  }
  return response.json();
}

function correctionFormHtml(slug) {
  const fields = [
    ['description', 'Description'], ['how_to_reach', 'How to reach'],
    ['practical_notes', 'Practical notes'], ['entry_fee', 'Entry fee'],
    ['address', 'Address'], ['accessibility_notes', 'Accessibility notes'],
    ['accommodation_notes', 'Accommodation notes'],
  ];
  const options = fields.map(([value, label]) => `<option value="${esc(value)}">${esc(label)}</option>`).join('');
  return `<details class="correction-panel"><summary>Suggest a correction</summary><form id="correction-form" data-slug="${esc(slug)}"><p class="notice">Submit a specific change with a source link. Edits are reviewed before publication; nothing here changes the page instantly.</p><label>Field<select name="field" required>${options}</select></label><label>Suggested text<textarea name="value" rows="3" maxlength="2000" required></textarea></label><label>Why this is wrong (optional)<textarea name="reason" rows="2" maxlength="500"></textarea></label><label>Source URL (optional)<input type="url" name="source_url" maxlength="500" placeholder="https://..."></label><div class="correction-honeypot" aria-hidden="true" inert><label>Leave this blank<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div><button class="button" type="submit">Submit correction</button><p class="correction-status" role="status" aria-live="polite"></p></form></details>`;
}

async function loadPlaceWeather(box) {
  if (box.dataset.loaded) return;
  box.dataset.loaded = '1';
  const loading = box.querySelector('.weather-loading');
  if (loading) loading.textContent = 'Checking current conditions…';
  try {
    const weather = await api(`weather?lat=${encodeURIComponent(box.dataset.lat)}&lon=${encodeURIComponent(box.dataset.lon)}`);
    box.innerHTML = '<h2>Live weather</h2>';
    const current = document.createElement('p');
    current.className = 'weather-current';
    current.textContent = `${weather.condition} · ${weather.temperature_c}°C`;
    box.appendChild(current);
    const details = document.createElement('p');
    details.className = 'meta';
    details.textContent = [
      weather.humidity_percent === null || weather.humidity_percent === undefined ? null : `${weather.humidity_percent}% humidity`,
      weather.wind_kmh === null || weather.wind_kmh === undefined ? null : `${weather.wind_kmh} km/h wind`,
    ].filter(Boolean).join(' · ');
    if (details.textContent) box.appendChild(details);
    if (Array.isArray(weather.forecast) && weather.forecast.length) {
      const list = document.createElement('ul');
      list.className = 'weather-forecast';
      weather.forecast.forEach(day => {
        const item = document.createElement('li');
        const rain = day.rain_chance === null || day.rain_chance === undefined ? '' : ` · ${day.rain_chance}% rain chance`;
        item.textContent = `${day.date}: ${day.condition}, ${day.min_c}–${day.max_c}°C${rain}`;
        list.appendChild(item);
      });
      box.appendChild(list);
    }
    const attribution = document.createElement('p');
    attribution.className = 'meta weather-attribution';
    attribution.append('Forecast estimates; verify official warnings before travel. ');
    const link = document.createElement('a');
    link.className = 'source';
    link.href = weather.attribution_url || 'https://open-meteo.com/';
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = weather.attribution || 'Weather data by Open-Meteo.com';
    attribution.appendChild(link);
    box.appendChild(attribution);
  } catch (error) {
    box.innerHTML = '<h2>Live weather</h2><p class="weather-unavailable">Live conditions are unavailable right now. Seasonal guidance and official travel advice remain above.</p>';
  }
}

function initPlaceEnhancements() {
  const box = document.getElementById('weather-box');
  if (box) loadPlaceWeather(box);
}

const HERO_SLIDES = [
  { img: '/assets/places/puri-jagannath-temple.jpg', sub: 'Puri, Odisha', title: 'Shree Jagannath Temple', href: '/place/puri-jagannath-temple', stateHref: '/state/odisha' },
  { img: '/assets/places/mysuru-palace.jpg', sub: 'Mysuru, Karnataka', title: 'Mysuru Palace', href: '/place/mysuru-palace', stateHref: '/state/karnataka' },
  { img: '/assets/places/hampi-group-of-monuments.jpg', sub: 'Vijayanagara, Karnataka', title: 'Hampi Group of Monuments', href: '/place/hampi-group-of-monuments', stateHref: '/state/karnataka' },
  { img: '/assets/places/badami-cave-temples.jpg', sub: 'Bagalkote, Karnataka', title: 'Badami Cave Temples', href: '/place/badami-cave-temples', stateHref: '/state/karnataka' },
  { img: '/assets/places/gokarna-and-om-beach.jpg', sub: 'Uttara Kannada, Karnataka', title: 'Gokarna & Om Beach', href: '/place/gokarna-and-om-beach', stateHref: '/state/karnataka' },
  { img: '/assets/places/bandipur-tiger-reserve.jpg', sub: 'Chamarajanagar, Karnataka', title: 'Bandipur Tiger Reserve', href: '/place/bandipur-tiger-reserve', stateHref: '/state/karnataka' },
  { img: '/assets/places/ananta-basudeva-temple.jpg', sub: 'Bhubaneswar, Odisha', title: 'Ananta Basudeva Temple', href: '/place/ananta-basudeva-temple', stateHref: '/state/odisha' },
  { img: '/assets/places/barehipani-waterfall.jpg', sub: 'Mayurbhanj, Odisha', title: 'Barehipani Waterfall', href: '/place/barehipani-waterfall', stateHref: '/state/odisha' },
  { img: '/assets/places/mangalajodi.jpg', sub: 'Khordha, Odisha', title: 'Mangalajodi', href: '/place/mangalajodi', stateHref: '/state/odisha' },
  { img: '/assets/places/maa-kalijai-temple.jpg', sub: 'Khordha, Odisha', title: 'Maa Kalijai Temple', href: '/place/maa-kalijai-temple', stateHref: '/state/odisha' },
  { img: '/assets/places/satapada-chilika.jpg', sub: 'Puri, Odisha', title: 'Satapada (Chilika)', href: '/place/satapada-chilika', stateHref: '/state/odisha' },
  { img: '/assets/places/udayagiri-monastery.jpg', sub: 'Jajpur, Odisha', title: 'Udayagiri Monastery', href: '/place/udayagiri-monastery', stateHref: '/state/odisha' },
];

function pictureSlideshowHtml(slides, options = {}) {
  const { id = '', className = 'hero-art', label = 'Picture slideshow', badge = '' } = options;
  const safeSlides = slides.length ? slides : [{ img: '/assets/state-cover.svg', sub: 'India', title: 'India', href: '/explore', stateHref: '/area' }];
  const idAttr = id ? ` id="${esc(id)}"` : '';
  const slidesHtml = safeSlides.map((s, i) => `<div class="hero-slide ${i === 0 ? 'active' : ''}" style="background-image:linear-gradient(180deg,rgba(13,14,13,0.14) 0%,rgba(13,14,13,0.82) 100%),url('${esc(s.img)}')" data-href="${esc(s.href)}" data-picture-slide="true" aria-hidden="${i === 0 ? 'false' : 'true'}"${i === 0 ? '' : ' inert'}><div class="hero-art-caption"><a class="hero-art-state-link" href="${esc(s.stateHref)}">${esc(s.sub)}</a><a class="hero-art-place-link" href="${esc(s.href)}">${esc(s.title)}</a><div class="hero-dots" aria-label="Slideshow navigation">${safeSlides.map((slide, index) => `<button type="button" class="hero-dot ${i === index ? 'active' : ''}" data-slide-index="${index}" data-picture-slide-dot="true" aria-label="Show slide ${index + 1}: ${esc(slide.title)}"></button>`).join('')}</div></div></div>`).join('');
  return `<div${idAttr} class="${esc(className)}" data-picture-slideshow="true" role="region" aria-label="${esc(label)}"><div class="hero-slides">${slidesHtml}</div>${badge}</div>`;
}

function heroSlidesHtml() {
  return pictureSlideshowHtml(HERO_SLIDES, { id: 'hero-slideshow', label: 'Featured destinations slideshow' });
}

const pictureSlideshowTimers = new WeakMap();

function stopPictureSlideshows(scope = document) {
  scope.querySelectorAll('[data-picture-slideshow="true"]').forEach(container => {
    const timer = pictureSlideshowTimers.get(container);
    if (timer) clearInterval(timer);
    pictureSlideshowTimers.delete(container);
    delete container.dataset.slideshowReady;
  });
}

function initPictureSlideshows(scope = document) {
  scope.querySelectorAll('[data-picture-slideshow="true"]').forEach(container => {
    if (container.dataset.slideshowReady === 'true') return;
    const slides = Array.from(container.querySelectorAll('[data-picture-slide="true"]'));
    if (slides.length <= 1) return;
    const dots = Array.from(container.querySelectorAll('[data-picture-slide-dot="true"]'));
    let current = 0;
    let timer = null;

    function update(index) {
      current = index;
      slides.forEach((s, i) => {
        s.classList.toggle('active', i === current);
        s.setAttribute('aria-hidden', i === current ? 'false' : 'true');
        s.inert = i !== current;
      });
      dots.forEach(dot => {
        const isActive = Number(dot.dataset.slideIndex) === current;
        dot.classList.toggle('active', isActive);
        if (isActive) dot.setAttribute('aria-current', 'true');
        else dot.removeAttribute('aria-current');
      });
    }

    function next() {
      update((current + 1) % slides.length);
    }

    function startTimer() {
      if (timer) clearInterval(timer);
      timer = setInterval(next, 3600);
      pictureSlideshowTimers.set(container, timer);
    }

    dots.forEach(dot => {
      dot.addEventListener('click', e => {
        e.preventDefault();
        const idx = Number(dot.dataset.slideIndex);
        if (!isNaN(idx)) {
          update(idx);
          startTimer();
        }
      });
    });

    // Keep the image click target independent from the caption links, dots and trail badge.
    container.addEventListener('click', event => {
      if (event.target.closest('.hero-art-caption, a, button')) return;
      const href = slides[current].dataset.href;
      if (href) location.href = href;
    });

    container.addEventListener('mouseenter', () => { if (timer) clearInterval(timer); });
    container.addEventListener('mouseleave', () => startTimer());
    container.dataset.slideshowReady = 'true';
    startTimer();
  });
}

const REDESIGN_REGIONS = [("North", "himachal-pradesh", "Mountains & valleys"), ("South", "karnataka", "Heritage & coast"), ("East", "odisha", "Temples & coastline"), ("West", "goa", "Beaches & culture"), ("North-East", "arunachal-pradesh", "Himalayan frontiers")];
const REDESIGN_EXPERIENCES = [("heritage", "Heritage", "amber-fort", "Monuments & forts"), ("nature", "Nature", "alappuzha-backwaters", "Valleys & water"), ("beach", "Beaches", "palolem-beach", "Coastlines"), ("wildlife", "Wildlife", "khangchendzonga-national-park", "Parks & sanctuaries"), ("spiritual", "Spiritual", "jakhu-temple", "Temples & traditions"), ("culture", "Culture", "fontainhas", "Art & local life")];
function redesignBg(imgPath) {
  const webp = imgPath.replace(/\.[^.]+$/, '-960.webp');
  return `background-image:image-set(url('${webp}') type('image/webp'), url('${imgPath}') type('image/jpeg'));`;
}

async function home() {
  const [states, territories, places, festivalList, circuitList] = await Promise.all([
    api('states'), api('union-territories'), loadPlaces(), api('festivals'), api('circuits')
  ]);
  const trending = places.slice(0, 6);
  const recentPlaces = recent.length ? recent.map(slug => places.find(place => place.slug === slug)).filter(Boolean) : [];
  const featuredFestivals = (festivalList || []).filter(f => f.source_url).slice(0, 4);
  const featuredCircuits = (circuitList || []).slice(0, 3);
  const regionTiles = REDESIGN_REGIONS.map(([label, slug, tagline]) => {
    const st = states.find(s => s.slug === slug);
    const name = st ? st.name : slug.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    const cover = (st && st.cover_image_url) || fallbackImage(slug);
    return `<a class="region-tile" href="/state/${esc(slug)}" style="${redesignBg(cover)}"><small>${esc(label)}</small><strong>${esc(name)}</strong><span>${esc(tagline)}</span></a>`;
  }).join('');
  const experienceTiles = REDESIGN_EXPERIENCES.map(([category, label, slug, tagline]) =>
    `<a class="experience-tile" href="/explore?category=${category}" style="${redesignBg('/assets/places/' + slug + '.jpg')}"><span><strong>${esc(label)}</strong><small>${esc(tagline)}</small></span></a>`
  ).join('');
  const festivalCards = featuredFestivals.map(f => `<article class="card festival-card"><a class="art" href="/festivals">${imgTag(f.image_url || fallbackImage(f.state_slug), f.name, 'loading="lazy" decoding="async"')}<span class="badge">Festival</span></a><div class="card-body"><h3><a href="/festivals">${esc(f.name)}</a></h3><p>${esc(f.description || '')}</p><div class="card-bottom"><span>${esc(f.source_label || 'See official source')}</span><a href="${esc(f.source_url)}" target="_blank" rel="noopener noreferrer">Official info ↗</a></div></div></article>`).join('');
  const circuitCards = featuredCircuits.map(c => `<article class="card circuit-card"><div class="art">${circuitSlideshowHtml(c, 'art circuit-art')}</div><div class="card-body"><div class="meta">Trail · ${c.stops.length} curated stops</div><h3><a href="/circuit/${esc(c.slug)}">${esc(c.name)} ↗</a></h3><p>${esc(c.description)}</p><div class="card-bottom"><span>Confirm route details locally</span><a class="button secondary compact" href="/circuit/${esc(c.slug)}">Explore trail ↗</a></div></div></article>`).join('');
  return `<section class="hero hero-immersive">${heroSlidesHtml()}<div class="hero-immersive-content"><p class="eyebrow">Discover India, beautifully</p><h1>Discover Incredible <span>India.</span></h1><p class="hero-lead">Every destination has a story.</p>${homeSearch()}<p class="hero-search-note"><a href="/search">Ask the directory →</a> Grounded answers with citations.</p></div></section><section class="stats-strip" aria-label="Directory coverage"><div class="stats-grid"><div class="stat-item"><strong>${states.length}</strong><span>States</span></div><div class="stat-item"><strong>${territories.length}</strong><span>Union Territories</span></div><div class="stat-item"><strong>792</strong><span>Districts</span></div><div class="stat-item"><strong>${places.length}</strong><span>Destinations</span></div></div><p class="stats-caption">${places.length} detailed places, ${featuredFestivals.length} featured festivals and ${featuredCircuits.length} travel trails · <a href="/insights">source-backed directory insights</a></p></section><section class="section" id="explore-regions"><div class="section-head"><div><p class="eyebrow">Explore India</p><h2>Find your region.</h2></div><a href="/area">All ${states.length} states & ${territories.length} UTs ↗</a></div><div class="region-rail">${regionTiles}</div></section><section class="section"><div class="section-head"><div><p class="eyebrow">Explore by experience</p><h2>Travel your way.</h2></div><a href="/explore">Browse all interests ↗</a></div><div class="experience-grid">${experienceTiles}</div></section><section class="section personalised-section" id="personalised-section" hidden><div class="section-head"><div><p class="eyebrow">Based on your traveler profile</p><h2 id="personalised-heading">Picked for your interests</h2></div><a href="/explore">View all ↗</a></div><div class="cards" id="personalised-cards"></div></section><section class="section"><div class="section-head"><div><p class="eyebrow">Featured destinations</p><h2>Places worth the journey.</h2></div><a href="/explore">View all ↗</a></div><div class="cards featured-mosaic">${trending.map(placeCard).join('')}</div></section>${recentPlaces.length ? `<section class="section recent-section"><div class="section-head"><div><p class="eyebrow">Pick up where you left off</p><h2>Recently viewed destinations</h2></div></div>${cards(recentPlaces)}</section>` : ''}<section class="section"><div class="section-head"><div><p class="eyebrow">Festivals & culture</p><h2>Celebrations across India.</h2></div><a href="/festivals">Festival calendar ↗</a></div><div class="cards two">${festivalCards}</div></section><section class="section"><div class="section-head"><div><p class="eyebrow">Travel inspiration</p><h2>Curated journeys.</h2></div><a href="/circuits">All travel trails ↗</a></div><div class="cards two">${circuitCards}</div></section><section class="section"><div class="section-head"><div><p class="eyebrow">The complete directory</p><h2>Explore every state & territory.</h2></div><a href="/area">View full directory ↗</a></div><div class="cards">${states.filter(s => ['odisha', 'goa', 'himachal-pradesh', 'arunachal-pradesh', 'karnataka', 'rajasthan'].includes(s.slug)).map(s => regionCard(s, 'State')).join('')}</div></section>`;
}

function categoryFilterHtml(placesList) {
  if (placesList.length < 4) return '';
  const cats = [...new Set(placesList.map(p => p.category).filter(Boolean))].sort();
  const catLabels = {
    heritage: '🏛 Heritage & Monuments', nature: '🌿 Nature & Gardens', culture: '🎨 Culture & City',
    spiritual: '🙏 Spiritual', beach: '🏖 Beaches', wildlife: '🦁 Wildlife',
    adventure: '🧗 Adventure', landmark: '🏟 Landmarks', ...localityFilterLabels
  };
  const pills = [`<button type="button" class="cat-pill active" data-filter="all">All (${placesList.length})</button>`];
  cats.forEach(c => {
    const cnt = placesList.filter(p => p.category === c).length;
    pills.push(`<button type="button" class="cat-pill" data-filter="${c}">${catLabels[c] || c} (${cnt})</button>`);
  });
  return `<div class="category-filter-strip" id="category-filter-strip">${pills.join('')}</div>`;
}

function initCategoryFilterStrip() {
  const strip = document.getElementById('category-filter-strip');
  if (!strip) return;
  const pills = strip.querySelectorAll('.cat-pill');
  const cardElements = document.querySelectorAll('.card.place-card');
  pills.forEach(pill => {
    pill.addEventListener('click', () => {
      pills.forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      const filter = pill.dataset.filter;
      cardElements.forEach(c => {
        const cat = c.dataset.category;
        c.style.display = (filter === 'all' || cat === filter) ? '' : 'none';
      });
    });
  });
}

async function statePage(slug) {
  const s = await api('states/' + encodeURIComponent(slug));
  const cover = image(s.cover_image_url, s.slug);
  const kindLabel = s.kind === 'union_territory' ? 'Union Territory' : 'State';
  const sourceLink = s.source_url ? `<a href="${esc(s.source_url)}" target="_blank" rel="noopener noreferrer" class="region-source-link">Official Tourism Portal ↗</a>` : '';

  const headerHtml = `<header class="region-header"><div class="region-header-top"><span class="region-badge-pill">🏛 ${esc(kindLabel)} Guide</span></div><h1 class="region-title">${esc(s.name)}</h1><p class="region-lead">${esc(s.description)}</p><div class="region-meta-bar"><span class="region-meta-item">🏛 <strong>${s.districts.length}</strong> administrative districts</span><span class="region-meta-item">📍 <strong>${s.places.length}</strong> curated attractions</span>${sourceLink}<a href="#destinations" class="region-jump-link">Explore Attractions ↓</a></div></header>`;

  const placesWithImages = (s.places || []).filter(p => p.image_url);
  let visualHtml = '';
  if (placesWithImages.length > 0) {
    let items = placesWithImages.slice(0, 24);
    while (items.length < 10) {
      items = items.concat(placesWithImages.slice(0, 24));
    }
    const marqueeCard = (p, hidden) => `
      <a href="/place/${esc(p.slug)}" class="state-marquee-item"${hidden ? ' aria-hidden="true" tabindex="-1" inert' : ''} title="${esc(p.name)}">
        ${imgTag(p.image_url, p.name, 'loading="lazy" decoding="async"')}
        <div class="state-marquee-meta">
          <span class="state-marquee-title">${esc(p.name)}</span>
          <span class="state-marquee-sub">${esc(p.district || '')} · ${esc(categoryLabel(p.category))}</span>
        </div>
      </a>
    `;
    const cardsHtml = items.map(p => marqueeCard(p, false)).join('');
    const cardsDuplicate = items.map(p => marqueeCard(p, true)).join('');
    visualHtml = `<div class="state-marquee-wrap" aria-label="Attractions across ${esc(s.name)}"><div class="state-marquee-track">${cardsHtml}${cardsDuplicate}</div></div>`;
  } else {
    visualHtml = `<div class="region-visual"><a href="${esc(cover)}" target="_blank" rel="noopener noreferrer">${imgTag(cover, `${s.name} scenic landmark`, 'loading="eager" decoding="async" fetchpriority="high"')}<span class="region-visual-caption">📍 ${esc(s.name)} · View Photo ↗</span></a></div>`;
  }

  return `${breadcrumb([['States', '/area'], [s.name]])}${headerHtml}${visualHtml}<div class="section-head"><div><p class="eyebrow">Administrative directory</p><h2>All districts in ${esc(s.name)}</h2></div><span class="meta">${s.districts.length} district entries</span></div><div class="districts">${s.districts.map(d => `<a href="/district/${esc(d.slug)}">${esc(d.name)} <span>↗</span></a>`).join('')}</div><section class="section" id="destinations"><div class="section-head"><div><p class="eyebrow">Curated field guide</p><h2>Places with a story</h2></div><span class="meta">${s.places.length} attractions</span></div>${categoryFilterHtml(s.places)}${cards(s.places)}</section>`;
}
async function districtPage(slug) {
  const d = await api('districts/' + encodeURIComponent(slug));
  const cover = fallbackImage(d.state_slug);
  const sourceLink = d.source_url ? `<a href="${esc(d.source_url)}" target="_blank" rel="noopener noreferrer" class="region-source-link">Official information ↗</a>` : '';

  const headerHtml = `<header class="region-header"><div class="region-header-top"><span class="region-badge-pill">District Field Guide</span><span class="place-region-text"><a href="/state/${esc(d.state_slug)}">${esc(d.state)}</a></span></div><h1 class="region-title">${esc(d.name)}</h1><p class="region-lead">${esc(d.description)}</p><div class="region-meta-bar"><span class="region-meta-item">📍 <strong>${d.places.length}</strong> detailed attractions</span><span class="region-meta-item">🎉 <strong>${d.festivals.length}</strong> festivals</span>${sourceLink}<a href="#destinations" class="region-jump-link">Explore Attractions ↓</a></div></header>`;

  const placesWithImages = (d.places || []).filter(p => p.image_url);
  let visualHtml = '';
  if (placesWithImages.length > 0) {
    let items = placesWithImages.slice(0, 24);
    while (items.length < 10) {
      items = items.concat(placesWithImages.slice(0, 24));
    }
    const districtCard = (p, hidden) => `
      <a href="/place/${esc(p.slug)}" class="state-marquee-item"${hidden ? ' aria-hidden="true" tabindex="-1" inert' : ''} title="${esc(p.name)}">
        ${imgTag(p.image_url, p.name, 'loading="lazy" decoding="async"')}
        <div class="state-marquee-meta">
          <span class="state-marquee-title">${esc(p.name)}</span>
          <span class="state-marquee-sub">${esc(d.name)} · ${esc(categoryLabel(p.category))}</span>
        </div>
      </a>
    `;
    const cardsHtml = items.map(p => districtCard(p, false)).join('');
    const cardsDuplicate = items.map(p => districtCard(p, true)).join('');
    visualHtml = `<div class="state-marquee-wrap" aria-label="Attractions in ${esc(d.name)}"><div class="state-marquee-track">${cardsHtml}${cardsDuplicate}</div></div>`;
  } else {
    visualHtml = `<div class="region-visual"><a href="${esc(cover)}" target="_blank" rel="noopener noreferrer">${imgTag(cover, `${d.name} landmark photo`, 'loading="eager" decoding="async" fetchpriority="high"')}<span class="region-visual-caption">📍 ${esc(d.name)}, ${esc(d.state)} · View Photo ↗</span></a></div>`;
  }

  return `${breadcrumb([[d.state, '/state/' + d.state_slug], [d.name]])}${headerHtml}${visualHtml}<div class="band"><div><h3>A taste of the district</h3><p>${esc(d.food_notes)}</p></div><a class="source" href="${esc(d.source_url)}" target="_blank" rel="noopener noreferrer">Official information ↗</a></div><section class="section" id="destinations"><div class="section-head"><div><p class="eyebrow">Curated attractions</p><h2>Make a day of it</h2></div><span class="meta">${d.places.length} attractions in ${esc(d.name)}</span></div>${categoryFilterHtml(d.places)}${cards(d.places)}</section><section class="section"><h2>Local celebrations</h2><p>Typical months help with inspiration. Confirm the annual programme before making bookings.</p>${festivalCards(d.festivals)}</section>`;
}
async function placePage(slug) {
  const p = await api('places/' + encodeURIComponent(slug));
  saveRecent(p.slug);
  const monthPills = (p.best_months || []).length ? months.map((m, idx) => {
    const isBest = (p.best_months || []).includes(idx + 1);
    return `<span class="season-pill ${isBest ? 'pill-best' : 'pill-off'}" title="${m}: ${isBest ? 'Curated peak window' : 'Outside curated window'}">${m.slice(0, 3)}</span>`;
  }).join('') : '';
  const catTips = {
    heritage: 'Wear comfortable walking shoes with grip. A licensed monument guide helps unearth historical details.',
    beach: 'Swim only in designated lifeguard-patrolled zones. High-SPF sunscreen and light cottons recommended.',
    spiritual: 'Modest attire covering shoulders and knees is strictly required. Remove footwear and deposit electronics outside.',
    nature: 'Eco-sensitive sanctuary. Carry reusable water bottles, insect repellent, and avoid plastic litter.',
    culture: 'Support local artisan cooperatives and ask for permission before photographing people or private residences.'
  };
  const tip = catTips[p.category] || 'Check weather updates and confirm entry schedules with official tourism authorities.';

  let unescoBox = '';
  if (p.heritage_designation === 'world_heritage_site') {
    unescoBox = `<div class="unesco-detail-box"><span class="badge">UNESCO World Heritage Site</span><p>Officially inscribed World Heritage property: <a class="source" href="${esc(p.unesco_url)}" target="_blank" rel="noopener noreferrer">${esc(p.heritage_name)} ↗</a></p></div>`;
  } else if (p.heritage_designation === 'component_site') {
    unescoBox = `<div class="unesco-detail-box"><span class="badge">UNESCO Component Site</span><p>Component of serial World Heritage property: <a class="source" href="${esc(p.unesco_url)}" target="_blank" rel="noopener noreferrer">${esc(p.heritage_name)} ↗</a></p></div>`;
  } else if (p.heritage_designation === 'tentative_list') {
    unescoBox = `<div class="unesco-detail-box"><span class="badge">UNESCO Tentative List</span><p>Nominated on UNESCO’s Tentative List: <a class="source" href="${esc(p.unesco_url)}" target="_blank" rel="noopener noreferrer">${esc(p.heritage_name)} ↗</a></p></div>`;
  }

  const feeBox = documentedValue(p.entry_fee) ? `<div class="aside-box"><h2>Official Entry Fee</h2><p class="entry-fee-highlight">🎟 <strong>${esc(p.entry_fee)}</strong></p></div>` : '';
  const locationText = displayLocation(p);
  const addrBox = locationText ? `<div class="aside-box"><h3>Location / Address</h3><p>📍 ${esc(locationText)}</p></div>` : '';
  const accessibilityLabels = { accessible: 'Wheelchair accessible', partial: 'Partial / assisted access', not_accessible: 'Not wheelchair accessible', unknown: 'Not yet documented' };
  const accessibilityStatus = p.accessibility_status || 'unknown';
  const accessibilityLabel = accessibilityLabels[accessibilityStatus] || 'Not yet documented';
  const accessibilityBox = `<div class="aside-box"><h2>Accessibility</h2><p><strong>${esc(accessibilityLabel)}</strong></p><p>${esc(p.accessibility_notes || 'Confirm step-free access, ramps and facilities with the official source before travelling.')}</p></div>`;
  const accommodationBox = p.accommodation_notes ? `<div class="aside-box accommodation-box"><h2>Stay information</h2><p>${esc(p.accommodation_notes)}</p><p class="meta">Only details confirmed on the official destination page.${p.accommodation_verified_at ? ` Source checked: ${esc(p.accommodation_verified_at)}.` : ''}</p>${p.accommodation_source_url && p.accommodation_source_url.startsWith('https://') ? `<a class="source" href="${esc(p.accommodation_source_url)}" target="_blank" rel="noopener noreferrer">Stay details on the official page ↗</a>` : ''}</div>` : '';
  const weatherBox = `<div class="aside-box weather-box" id="weather-box" data-lat="${esc(p.latitude)}" data-lon="${esc(p.longitude)}"><h2>Live weather</h2><p class="weather-loading">Checking current conditions…</p><p class="meta">Current conditions and a short forecast only; seasonal guidance is listed separately.</p></div>`;
  const imgUrl = p.image_url || fallbackImage(p.state_slug);
  const feePill = documentedValue(p.entry_fee) ? `<span class="place-meta-item">🎟 <strong>${esc(p.entry_fee)}</strong></span>` : '';
  const addrPill = `<span class="place-meta-item">📍 ${esc(locationText)}</span>`;
  const monthsText = p.best_months && p.best_months.length ? p.best_months.map(n => months[n-1]).join(', ') : '';
  const seasonPill = monthsText ? `<span class="place-meta-item">🗓 Best in <strong>${esc(monthsText)}</strong></span>` : '<span class="place-meta-item">🗓 Seasonal guidance: Not yet documented</span>';
  const seasonBox = monthsText
    ? `<div class="aside-box"><h2>Best time to visit</h2><p>Curated peak window: <strong>${esc(monthsText)}</strong></p><div class="season-pill-strip">${monthPills}</div><div class="season-legend"><span class="legend-dot best"></span> Curated peak window <span class="legend-dot off"></span> Outside that window</div></div>`
    : '<div class="aside-box"><h2>Best time to visit</h2><p>Not yet documented. Check current official or local guidance before travelling.</p></div>';

  const placeHeader = `<header class="place-header"><div class="place-header-top"><span class="place-badge-pill">${esc(categoryLabel(p.category))}</span><span class="place-region-text"><a href="/state/${esc(p.state_slug)}">${esc(p.state)}</a> · <a href="/district/${esc(p.district_slug)}">${esc(p.district)}</a></span></div><h1 class="place-page-title">${esc(p.name)}</h1><div class="place-meta-bar">${addrPill}${feePill}${seasonPill}<button class="save" data-save="${esc(p.slug)}">♡ Save</button></div></header>`;

  const galleryImages = p.images && p.images.length > 0 ? p.images : [{ image_url: imgUrl, alt_text: `${p.name} destination photo` }];
  let gallery = '';
  if (galleryImages.length > 1) {
    const mainImg = galleryImages[0];
    const sideImgs = galleryImages.slice(1, 3);
    gallery = `<section class="place-gallery" aria-label="Photo gallery for ${esc(p.name)}"><a class="place-gallery-main" href="${esc(mainImg.image_url)}" target="_blank" rel="noopener noreferrer">${imgTag(mainImg.image_url, mainImg.alt_text, 'loading="eager" decoding="async" fetchpriority="high"')}<span class="place-gallery-caption">Photo 1 of ${galleryImages.length}</span></a><div class="place-gallery-side">${sideImgs.map((image, index) => `<a href="${esc(image.image_url)}" target="_blank" rel="noopener noreferrer">${imgTag(image.image_url, image.alt_text, 'loading="lazy" decoding="async"')}<span class="place-gallery-caption">Photo ${index + 2} of ${galleryImages.length}</span></a>`).join('')}</div></section>`;
  } else {
    const mainImg = galleryImages[0];
    gallery = `<section class="place-gallery place-gallery-single" aria-label="Photo of ${esc(p.name)}"><a class="place-gallery-main" href="${esc(mainImg.image_url)}" target="_blank" rel="noopener noreferrer">${imgTag(mainImg.image_url, mainImg.alt_text, 'loading="eager" decoding="async" fetchpriority="high"')}</a></section>`;
  }
  return `${breadcrumb([[p.state,'/state/'+p.state_slug],[p.district,'/district/'+p.district_slug],[p.name]])}${placeHeader}${gallery}<div class="detail"><div><p class="lead">${esc(p.description)}</p>${unescoBox}<h2>How to reach</h2><p>${esc(p.how_to_reach)}</p><h2>Before you go &amp; practical notes</h2><p>${esc(p.practical_notes)}</p><div class="travel-tip-card"><strong>💡 Traveler’s Protocol:</strong> ${esc(tip)}</div><p class="notice">Pilot editorial entry · ${p.verification_status === 'verified' && p.last_verified_at ? 'Official-source verified · Last checked: '+esc(p.last_verified_at) : 'Source-linked editorial entry'}. Confirm access, fees and opening hours with the linked source.</p><a class="source" href="${esc(p.source_url)}" target="_blank" rel="noopener noreferrer">Source reference ↗</a>${correctionFormHtml(p.slug)}</div><aside>${feeBox}${addrBox}${seasonBox}${accessibilityBox}${accommodationBox}${weatherBox}<div class="aside-box"><h2>Coordinates</h2><p><a class="source" href="https://www.openstreetmap.org/?mlat=${p.latitude}&mlon=${p.longitude}#map=14/${p.latitude}/${p.longitude}" target="_blank" rel="noopener noreferrer">Open on OpenStreetMap ↗</a></p>${saveButton(p)}</div></aside></div><section class="section"><h2>A little further along</h2><p>Nearby places sorted by straight-line distance, not road travel time.</p>${cards(p.nearby)}</section><section class="section"><h2>Similar places</h2><p>Ranked by stored description, category, tags and location fields — never paid placement.</p>${cards(p.similar || [])}</section>`;
}
let exploreAllPlaces = [];
const EXPLORE_BATCH = 48;

function renderExploreBatch(offset = 0) {
  const slice = exploreAllPlaces.slice(offset, offset + EXPLORE_BATCH);
  return slice.map(placeCard).join('');
}

function initExploreLoadMore() {
  const btn = document.getElementById('explore-load-more-btn');
  if (!btn || btn.dataset.bound) return;
  btn.dataset.bound = '1';
  btn.addEventListener('click', async () => {
    const grid = document.getElementById('explore-grid-container');
    if (!grid) return;
    let offset = parseInt(btn.dataset.offset || '0', 10);
    if (exploreAllPlaces.length) {
      grid.insertAdjacentHTML('beforeend', renderExploreBatch(offset));
      offset += EXPLORE_BATCH;
    } else {
      const query = btn.dataset.query || '';
      const base = query ? `?${query}&offset=${offset}&limit=${EXPLORE_BATCH}` : `?offset=${offset}&limit=${EXPLORE_BATCH}`;
      const qs = base + '&canonical_only=true';
      btn.disabled = true;
      btn.textContent = 'Loading…';
      try {
        const batch = await api(`places${qs}`);
        grid.insertAdjacentHTML('beforeend', batch.map(placeCard).join(''));
        offset += batch.length;
        if (batch.length < EXPLORE_BATCH) { btn.closest('.explore-load-more')?.remove(); return; }
      } catch {
        btn.textContent = 'Try again';
        btn.disabled = false;
        return;
      }
    }
    btn.dataset.offset = String(offset);
    btn.textContent = 'Show more places';
    btn.disabled = false;
    syncSavedButtons(grid);
    const shown = document.getElementById('explore-shown-count');
    if (shown) shown.textContent = String(Math.min(offset, exploreAllPlaces.length || offset));
    const total = parseInt(btn.dataset.total || '0', 10);
    if ((exploreAllPlaces.length && offset >= exploreAllPlaces.length) || (total && offset >= total)) {
      btn.closest('.explore-load-more')?.remove();
    }
  });
}

async function explorePage(query) {
  const params = new URLSearchParams(query || '');
  const placeParams = new URLSearchParams(params);
  placeParams.delete('view');
  placeParams.set('canonical_only', 'true');
  const [states, places] = await Promise.all([api('states'), api('places?' + placeParams.toString())]);
  exploreAllPlaces = places;
  const placesJson = JSON.stringify(places.map(p => ({
    slug: p.slug, name: p.name, category: p.category, lat: p.latitude, lon: p.longitude,
    image_url: p.image_url || fallbackImage(p.state_slug), district: p.district, state: p.state
  })));
  const initial = places.slice(0, EXPLORE_BATCH);
  const remaining = places.length - initial.length;
  const mapFirst = params.get('view') === 'map';
  const loadMore = remaining > 0 ? `<div class="explore-load-more" id="explore-load-more"><p class="muted">Showing <span id="explore-shown-count">${initial.length}</span> of ${places.length} places.</p><button type="button" class="button secondary" id="explore-load-more-btn" data-offset="${initial.length}" data-total="${places.length}">Show more places</button></div>` : '';
  const chipDefs = [['q', 'Search'], ['state', 'State'], ['month', 'Month'], ['category', 'Interest'], ['unesco', 'UNESCO'], ['accessibility', 'Accessibility']];
  const chips = chipDefs.filter(([key]) => params.get(key)).map(([key, label]) => {
    const next = new URLSearchParams(params);
    next.delete('view');
    next.delete(key);
    const qs = next.toString();
    const value = key === 'unesco' ? 'World Heritage only' : params.get(key);
    return `<a class="filter-chip" href="/explore${qs ? '?' + esc(qs) : ''}">${label}: ${esc(value)} <span aria-hidden="true">×</span></a>`;
  });
  const chipsHtml = chips.length ? `<div class="filter-chips" aria-label="Active filters">${chips.join('')}<a class="filter-chip clear" href="/explore">Clear all filters</a></div>` : '';
  const filtersHtml = `<form method="get" action="/explore" class="filters"><div class="filter-search"><span>⌕</span><input name="q" placeholder="Search places or districts" aria-label="Search places or districts" value="${esc(params.get('q') || '')}"></div><select name="state" aria-label="State"><option value="">All states and UTs</option>${states.map(s => `<option value="${esc(s.slug)}" ${params.get('state') === s.slug ? 'selected' : ''}>${esc(s.name)}</option>`).join('')}</select><select name="month" aria-label="Best travel month"><option value="">Any month</option>${months.map((m,i) => `<option value="${i+1}" ${params.get('month') === String(i+1) ? 'selected' : ''}>${esc(m)}</option>`).join('')}</select><select name="category" aria-label="Interest"><option value="">Any interest</option>${categories.map(([value,, label]) => `<option value="${value}" ${params.get('category') === value ? 'selected' : ''}>${esc(label)}</option>`).join('')}</select><select name="accessibility" aria-label="Accessibility"><option value="">Any accessibility</option>${[['unknown', 'Not yet documented'], ['accessible', 'Wheelchair accessible'], ['partial', 'Partial / assisted access'], ['not_accessible', 'Not wheelchair accessible']].map(([value, label]) => `<option value="${value}" ${params.get('accessibility') === value ? 'selected' : ''}>${label}</option>`).join('')}</select><label class="check"><input type="checkbox" name="unesco" value="true" ${params.get('unesco') === 'true' ? 'checked' : ''}> UNESCO only</label><button class="button">Find places</button></form>`;
  return `<section class="explore-header"><p class="eyebrow">Explore India</p><h1>Find your next destination.</h1><div class="explore-tabs" aria-label="Browse by record type"><a class="explore-tab ${params.get('q') ? '' : 'active'}" href="/explore">All places</a><a class="explore-tab" href="/search?kind=state">States & UTs</a><a class="explore-tab" href="/search?kind=district">Districts</a><a class="explore-tab" href="/explore">Places</a></div></section><div class="explore-layout"><aside class="filters-sidebar" id="explore-filters" aria-label="Destination filters"><div class="filter-drawer-head"><h2>Refine your search</h2><button type="button" class="filter-drawer-close" id="filter-drawer-close" aria-label="Close filters">×</button></div>${filtersHtml}</aside><div class="explore-results">${chipsHtml}<div class="explore-toolbar"><button type="button" class="filter-drawer-toggle" id="filter-drawer-toggle" aria-expanded="false" aria-controls="explore-filters">⌕ Filters</button><p role="status" aria-live="polite"><strong>${places.length}</strong> detailed places found <span class="muted" id="explore-map-count" style="font-weight:400;"></span></p><div class="explore-controls"><label class="visually-hidden" for="explore-sort">Sort results</label><select id="explore-sort" class="sort-select"><option value="default">Sort: Directory order</option><option value="name-asc">Name: A to Z</option><option value="name-desc">Name: Z to A</option></select><div class="view-toggles" role="group" aria-label="Explore view"><button type="button" class="view-toggle" id="explore-near-me" aria-pressed="false" title="Use your location to show nearby places on the map (stored coordinates only)">Near me</button><button type="button" class="view-toggle ${mapFirst ? '' : 'active'}" id="view-grid-btn" aria-pressed="${mapFirst ? 'false' : 'true'}">Grid view</button><button type="button" class="view-toggle" id="view-list-btn" aria-pressed="false">List view</button><button type="button" class="view-toggle ${mapFirst ? 'active' : ''}" id="view-map-btn" aria-pressed="${mapFirst ? 'true' : 'false'}">Map view</button></div></div></div><div id="explore-map-container" class="explore-map-wrap" style="display:${mapFirst ? 'block' : 'none'};" data-map-first="${mapFirst}"><p class="muted" id="explore-map-note" style="margin:0 0 .75rem;">Map shows places matching the current filters using stored coordinates. Select a marker to open the destination.</p><div id="explore-leaflet-map" class="explore-leaflet-map" data-places="${esc(placesJson)}"></div></div><h2 class="visually-hidden">Matching destinations</h2><div id="explore-grid-container" class="cards" style="display:${mapFirst ? 'none' : 'block'};">${initial.map(placeCard).join('')}</div>${loadMore}</div></div><div class="filter-backdrop" id="filter-backdrop" hidden></div>`;
}

function circuitSlides(c) {
  const stops = Array.isArray(c.stops) ? c.stops : [];
  if (!stops.length) {
    return [{ img: c.cover_image_url || '/assets/state-cover.svg', sub: 'India', title: c.name, href: `/circuit/${c.slug}`, stateHref: '/circuits' }];
  }
  return stops.map(s => ({
    img: s.image_url || fallbackImage(s.state_slug),
    sub: `${s.district}, ${s.state}`,
    title: s.name,
    href: `/place/${s.slug}`,
    stateHref: s.state_slug ? `/state/${s.state_slug}` : '/area',
  }));
}

function circuitSlideshowHtml(c, className, badge = '') {
  return pictureSlideshowHtml(circuitSlides(c), {
    className,
    label: `${c.name} trail photo slideshow`,
    badge,
  });
}

async function circuitsPage() {
  const circuits = await api('circuits');
  return `${breadcrumb([['Curated travel circuits']])}<p class="eyebrow">Themed journeys</p><h1>Curated travel trails.</h1><p class="lead">Follow hand-crafted routes connecting iconic landmarks, sacred heritage, clifftop sea bastions, and high Himalayan valleys across India.</p><div class="cards two">${circuits.map(c => `
    <article class="card circuit-card">
      ${circuitSlideshowHtml(c, 'art circuit-art', `<a class="badge" href="/circuit/${esc(c.slug)}">🧭 ${c.stops.length} stops</a>`)}
      <div class="card-body">
        <div class="meta">Trail · ${c.stops.length} curated stops</div>
        <h3><a href="/circuit/${esc(c.slug)}">${esc(c.name)} <span class="arrow">↗</span></a></h3>
        <p>${esc(c.description)}</p>
        <div class="circuit-route-preview"><strong>Stops:</strong> ${c.stops.slice(0, 3).map(s => esc(s.name)).join(' → ')}${c.stops.length > 3 ? ` and ${c.stops.length - 3} more` : ''}${c.slug === 'char-dham' ? ' · multi-region — plan separate legs' : ''}</div>
        <div class="card-bottom">
          <span>Confirm route details locally</span>
          <a class="button secondary compact" href="/circuit/${esc(c.slug)}">Explore trail ↗</a>
        </div>
      </div>
    </article>
  `).join('')}</div>`;
}

function charDhamShrinesHtml(c) {
  if (c.slug !== 'char-dham') return '';
  const details = {
    'badrinath-temple': ['Badrinath', 'North', 'Uttarakhand', 'Lord Vishnu'],
    'dwarkadhish-temple': ['Dwarka', 'West', 'Gujarat', 'Lord Krishna'],
    'puri-jagannath-temple': ['Puri', 'East', 'Odisha', 'Lord Jagannath (Krishna)'],
    'rameswaram': ['Rameswaram', 'South', 'Tamil Nadu', 'Lord Shiva'],
  };
  const items = c.stops.filter(s => details[s.slug]).map(s => {
    const [label, direction, state, deity] = details[s.slug];
    return `<li><strong>${esc(label)}</strong> (${esc(direction)}, ${esc(state)}) – Dedicated to ${esc(deity)}.</li>`;
  }).join('');
  return `<section class="section char-dham-shrines"><h2>Four cardinal-direction shrines</h2><p class="lead">Established across India’s four cardinal directions and associated with Adi Shankaracharya, these four shrines are:</p><ul class="char-dham-list">${items}</ul><p class="muted">This is not the Chota Char Dham yatra in Uttarakhand (Yamunotri → Gangotri → Kedarnath → Badrinath). For the compact Himalayan route, see <a href="/circuit/chota-char-dham-uttarakhand">Chota Char Dham, Uttarakhand</a>.</p></section>`;
}

async function circuitPage(slug) {
  const c = await api('circuits/' + encodeURIComponent(slug));
  const headerHtml = `<header class="region-header"><div class="region-header-top"><span class="region-badge-pill">Curated Trail</span></div><h1 class="region-title">${esc(c.name)}</h1><p class="region-lead">${esc(c.tagline)}</p><div class="region-meta-bar"><span class="region-meta-item">🧭 <strong>${c.stops.length}</strong> curated stops</span><span class="region-meta-item">Confirm route details locally</span></div></header>`;
  const visualHtml = circuitSlideshowHtml(c, 'region-visual circuit-visual', `<span class="region-visual-caption">📍 ${esc(c.name)} · ${c.stops.length} stops</span>`);
  return `${breadcrumb([['Travel trails', '/circuits'], [c.name]])}${headerHtml}${visualHtml}
    <div class="circuit-detail-header">
      <div class="circuit-meta-pill"><strong>Route details:</strong> confirm locally</div>
      <div class="circuit-meta-pill"><strong>Stops:</strong> ${c.stops.length} destinations</div>
    </div>
    <p class="lead">${esc(c.description)}</p>
    <p class="notice">Trail notes and “Getting there” lines are editorial guidance. Route distances, road conditions, travel times, seasonal closures and transport options have not been validated; confirm them with official sources before travel.</p>
    ${charDhamShrinesHtml(c)}
    <section class="section">
      <h2>Itinerary & stops</h2>
      <div class="circuit-timeline">
        ${c.stops.map(s => `
          <div class="timeline-stop">
            <div class="stop-badge">Stop ${s.stop_order}</div>
            <div class="stop-content">
              <h3><a href="/place/${esc(s.slug)}">${esc(s.name)} ↗</a></h3>
              <div class="meta">${esc(s.district)} · ${esc(s.state)} · ${esc(s.category.toUpperCase())}</div>
              <p>${esc(s.description)}</p>
              <div class="stop-note">💡 <strong>Trail note:</strong> ${esc(s.notes)}</div>
              <div class="stop-note">🚆 <strong>Getting there:</strong> Check locally for current transport guidance.</div>
            </div>
          </div>
        `).join('')}
      </div>
    </section>
    <section class="section">
      <h2>Destinations on this trail</h2>
      ${cards(c.stops.map(s => ({ ...s, district_slug: '', state_slug: s.state_slug || '' })))}
    </section>`;
}

function haversineKm(lat1, lon1, lat2, lon2) {
  const R = 6371;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(R * c);
}

function readTripPlan(savedKey) {
  try {
    const trip = JSON.parse(localStorage.getItem('india-locally-trip') || 'null');
    if (!trip || trip.savedKey !== savedKey || !Array.isArray(trip.days)) {
      return { savedKey, days: [], meta: [] };
    }
    return {
      savedKey,
      days: trip.days.filter(day => Array.isArray(day)),
      meta: Array.isArray(trip.meta) ? trip.meta : [],
    };
  } catch {
    return { savedKey, days: [], meta: [] };
  }
}

function parseSharedPlan(query) {
  const params = new URLSearchParams(query || '');
  try {
    const parsed = JSON.parse(params.get('plan') || '{}');
    const days = Array.isArray(parsed.days) ? parsed.days : [];
    const meta = Array.isArray(parsed.meta) ? parsed.meta : [];
    return {
      days: days
        .filter(day => Array.isArray(day))
        .map(day => day.filter(slug => typeof slug === 'string' && /^[a-z0-9-]+$/.test(slug)).slice(0, 12))
        .filter(day => day.length)
        .slice(0, 30),
      meta: meta.slice(0, 30),
    };
  } catch {
    return { days: [], meta: [] };
  }
}

function serializeTripPlan(trip) {
  const days = (trip.days || [])
    .filter(day => Array.isArray(day) && day.length)
    .map(day => day.slice(0, 12))
    .slice(0, 30);
  if (!days.length) return '';
  return encodeURIComponent(JSON.stringify({ days, meta: (trip.meta || []).slice(0, 30) }));
}

function planSlugList(plan) {
  return [...new Set((plan.days || []).flat())];
}

function planDays(places, plan) {
  const bySlug = new Map(places.map(p => [p.slug, p]));
  const days = (plan.days || [])
    .map(day => day.map(slug => bySlug.get(slug)).filter(Boolean))
    .filter(day => day.length);
  const used = new Set(days.flat().map(p => p.slug));
  const leftovers = places.filter(p => !used.has(p.slug));
  if (days.length) {
    if (leftovers.length) {
      if (!days.length) days.push([]);
      days[days.length - 1].push(...leftovers);
    }
    return days;
  }
  const remaining = [...places];
  if (!remaining.length) return [];
  const ordered = [remaining.shift()];
  while (remaining.length) {
    const current = ordered[ordered.length - 1];
    let nearestIdx = 0;
    let nearestDist = Infinity;
    remaining.forEach((p, idx) => {
      const d = haversineKm(current.latitude, current.longitude, p.latitude, p.longitude);
      if (d < nearestDist) { nearestDist = d; nearestIdx = idx; }
    });
    ordered.push(remaining.splice(nearestIdx, 1)[0]);
  }
  const autoDays = [];
  for (let i = 0; i < ordered.length;) {
    const day = [];
    const state = ordered[i].state || '';
    while (day.length < 2 && i < ordered.length && (ordered[i].state || '') === state) {
      day.push(ordered[i++]);
    }
    autoDays.push(day);
  }
  return autoDays;
}

function dayStartValue(meta, dayIndex) {
  const value = meta && meta[dayIndex] && meta[dayIndex].start;
  return /^\d{2}:\d{2}$/.test(value || '') ? value : '09:00';
}

function addMinutes(hhmm, minutes) {
  const [hours, mins] = hhmm.split(':').map(Number);
  const total = hours * 60 + mins + minutes;
  return `${String(Math.floor(total / 60) % 24).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

function stopTime(meta, dayIndex, stopIndex) {
  return addMinutes(dayStartValue(meta, dayIndex), stopIndex * 90);
}

function itineraryShareText(days, meta, shareUrl) {
  let text = `*My India Travel Itinerary*\nGenerated with India Explorer (${shareUrl})\nTimes exclude travel; distances are straight-line estimates. Confirm transport between stops.\n\n`;
  days.forEach((dayPlaces, dayIdx) => {
    text += `*Day ${dayIdx + 1} · from ${dayStartValue(meta, dayIdx)}*\n`;
    dayPlaces.forEach((p, idx) => {
      text += `• ${stopTime(meta, dayIdx, idx)} ${p.name} (${p.district}, ${p.state})\n`;
    });
    const note = meta && meta[dayIdx] && meta[dayIdx].note;
    if (note) text += `  Note: ${note}\n`;
    text += '\n';
  });
  return text;
}

function whatsappHref(text) {
  return `https://api.whatsapp.com/send?text=${encodeURIComponent(text)}`;
}

function generateItineraryHtml(userPlaces, shareUrl = `${location.origin}/saved`, plan = { days: [], meta: [] }) {
  const days = planDays(userPlaces, plan);
  const shareText = itineraryShareText(days, plan.meta, shareUrl);
  const waUrl = whatsappHref(shareText);
  const totalStops = days.reduce((sum, day) => sum + day.length, 0);

  return `
    <div class="itinerary-card">
      <div class="itinerary-header">
        <div>
          <span class="eyebrow">Route planner</span>
          <h2>Your Custom ${days.length}-Day Route</h2>
          <p><strong>${days.length} day${days.length === 1 ? '' : 's'}</strong> · <strong>${totalStops} stop${totalStops === 1 ? '' : 's'}</strong>. Estimated times assume 90 minutes per stop and straight-line distances only; travel time between stops is not included.</p>
        </div>
        <div class="itinerary-actions">
          <a class="button" id="itinerary-wa" href="${waUrl}" target="_blank" rel="noopener noreferrer">Share to WhatsApp</a>
          <button class="button secondary" type="button" data-print="true">Print / Save as PDF</button>
        </div>
      </div>
      <div class="itinerary-days">
        ${days.map((dayPlaces, dIdx) => `
          <div class="itinerary-day-block">
            <div class="day-badge">Day ${dIdx + 1} · from ${esc(dayStartValue(plan.meta, dIdx))}</div>
            ${dayPlaces.some(p => (p.state || '') !== (dayPlaces[0].state || '')) ? '<p class="day-note">Different region — verify this leg before relying on the day plan.</p>' : ''}
            ${(plan.meta && plan.meta[dIdx] && plan.meta[dIdx].note) ? `<p class="day-note">${esc(plan.meta[dIdx].note)}</p>` : ''}
            <div class="day-places">
              ${dayPlaces.map((p, pIdx) => {
                let distNote = '';
                if (pIdx > 0) {
                  const prev = dayPlaces[pIdx - 1];
                  const dist = haversineKm(prev.latitude, prev.longitude, p.latitude, p.longitude);
                  distNote = `<span class="leg-distance">📏 ~${dist} km straight-line from previous stop</span>`;
                }
                return `
                  <div class="itinerary-stop">
                    ${imgTag(p.image_url || fallbackImage(p.state_slug), p.name, 'class="stop-thumb" loading="lazy" decoding="async"')}
                    <div>
                      <span class="stop-time">${esc(stopTime(plan.meta, dIdx, pIdx))}</span>
                      <strong><a href="/place/${esc(p.slug)}">${esc(p.name)} ↗</a></strong>
                      <div class="meta">${esc(p.district)} · ${esc(p.state)} · ${esc(p.category)}</div>
                      <p>${esc(p.description)}</p>
                      ${distNote}
                    </div>
                  </div>
                `;
              }).join('')}
            </div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

function tripPlannerHtml(userPlaces) {
  const poolItems = userPlaces.map(p => `
    <div class="trip-stop" draggable="true" data-slug="${esc(p.slug)}">
      ${imgTag(p.image_url || fallbackImage(p.state_slug), p.name, 'loading="lazy" decoding="async"')}
      <div class="trip-stop-info"><strong>${esc(p.name)}</strong><span>${esc(p.district)}, ${esc(p.state)}</span></div>
      <button class="trip-stop-remove" type="button" data-remove="${esc(p.slug)}" aria-label="Remove from plan">×</button>
    </div>`).join('');
  return `
    <div class="section trip-planner" id="trip-planner">
      <div class="trip-planner-head">
        <div><p class="eyebrow">Day-by-day planner</p><h2>Build your trip</h2><p class="lead" style="font-size:.9rem;margin:.4rem 0 0;">Drag destinations into days. Add days, reorder stops, and your plan is saved on this device. The route and day plan are included in the share link.</p><p class="muted" id="trip-plan-summary" style="margin:.5rem 0 0;"></p></div>
        <div class="trip-planner-actions">
          <button class="button secondary" type="button" id="trip-add-day">+ Add day</button>
          <button class="button secondary" type="button" id="trip-auto">Auto-plan</button>
          <button class="button secondary" type="button" id="trip-clear">Clear</button>
        </div>
      </div>
      <div class="trip-pool" id="trip-pool">
        <div class="trip-pool-head">Unscheduled (${userPlaces.length})</div>
        <div class="trip-pool-body" id="trip-pool-body" data-day="-1">${poolItems}</div>
      </div>
      <div class="trip-planner-board" id="trip-board"></div>
    </div>`;
}

function sharedPlaceSlugs(query) {
  const params = new URLSearchParams(query || '');
  return (params.get('places') || '').split(',').map(slug => slug.trim()).filter(slug => /^[a-z0-9-]+$/.test(slug)).slice(0, 30);
}
async function savedPage(query) {
  const params = new URLSearchParams(query || '');
  const savedKey = [...saved].sort().join(',');
  const sharedPlan = parseSharedPlan(query);
  const planSlugs = planSlugList(sharedPlan);
  const sharedSlugs = planSlugs.length ? planSlugs : sharedPlaceSlugs(query);
  const allPlaces = await loadPlaces();
  const bySlug = new Map(allPlaces.map(place => [place.slug, place]));
  const sharedPlaces = sharedSlugs.map(slug => bySlug.get(slug)).filter(Boolean);
  const isShared = sharedPlaces.length > 0;
  const sharedName = (params.get('name') || '').trim().slice(0, 40);
  const ownPlaces = allPlaces.filter(place => saved.has(place.slug));
  const userPlaces = isShared ? sharedPlaces : ownPlaces;
  const ownPlan = readTripPlan(savedKey);
  const activePlan = isShared ? sharedPlan : ownPlan;
  const sharedPlanParam = serializeTripPlan(sharedPlan);
  const ownPlanParam = serializeTripPlan(ownPlan);
  const shareUrl = isShared
    ? `${location.origin}/saved?places=${sharedSlugs.map(encodeURIComponent).join(',')}${sharedName ? `&name=${encodeURIComponent(sharedName)}` : ''}${sharedPlanParam ? `&plan=${sharedPlanParam}` : ''}`
    : `${location.origin}/saved?places=${ownPlaces.map(place => encodeURIComponent(place.slug)).join(',')}${ownPlanParam ? `&plan=${ownPlanParam}` : ''}`;
  const itineraryHtml = userPlaces.length >= 2 ? generateItineraryHtml(userPlaces, shareUrl, activePlan) : '';
  const banner = isShared
    ? `<div class="shared-banner"><div><p class="eyebrow">Shared itinerary</p><h2>${esc(sharedName || 'A shared India route')}</h2><p>${sharedPlaces.length} destination${sharedPlaces.length === 1 ? '' : 's'} shared with you. Save a copy to keep them in your own collection on this device.</p></div><button class="button" type="button" id="save-shared" data-shared="${esc(sharedSlugs.join(','))}">Save ${sharedPlaces.length === 1 ? 'this place' : `these ${sharedPlaces.length} places`}</button></div>`
    : '';
  const heading = isShared ? `${esc(sharedName || 'A shared India route')}.` : 'Your saved collection.';
  const lead = isShared
    ? 'This route came from another traveler’s link. Save it here to keep planning, or open any stop to explore it in full.'
    : 'Save destinations across India as you explore. Turn your collection into a day-by-day travel itinerary, see straight-line distance estimates, and share directly to WhatsApp.';
  const shareButton = (!isShared && ownPlaces.length >= 2)
    ? `<button class="button secondary" type="button" id="copy-saved-link" data-share-url="${esc(shareUrl)}">Copy shareable link</button>`
    : '';
  const backupButtons = (!isShared)
    ? `<div class="section"><div class="section-head"><div><p class="eyebrow">Backup your collection</p><h2>Export / import</h2><p class="lead" style="font-size:.9rem;">Save a JSON backup of your favorites and collections to this device, or restore one later. Nothing leaves your browser.</p></div><div style="display:flex;gap:.5rem;flex-wrap:wrap;align-items:center;"><button class="button secondary" type="button" id="export-saved">⬇ Export JSON</button><label class="button secondary" for="import-saved-file" style="cursor:pointer;margin:0;">⬆ Import JSON</label><input type="file" id="import-saved-file" accept="application/json" style="display:none;"></div></div></div>`
    : '';
  const savedMap = userPlaces.length >= 1
    ? `<div class="section"><div class="section-head"><div><p class="eyebrow">Where your places are</p><h2>Map of your collection</h2></div></div><div id="saved-map-container" class="explore-map-wrap"><div id="saved-leaflet-map" class="explore-leaflet-map" data-places="${esc(JSON.stringify(userPlaces.map(p => ({ slug: p.slug, name: p.name, lat: p.latitude, lon: p.longitude, image_url: p.image_url, category: p.category, district: p.district, state: p.state }))))}"></div></div></div>`
    : '';
  const plannerHtml = (!isShared && userPlaces.length >= 2) ? tripPlannerHtml(userPlaces) : '';
  return `${breadcrumb([[isShared ? 'Shared itinerary' : 'Saved places']])}<p class="eyebrow">Trip planning & favorites</p><h1>${heading}</h1><p class="lead">${lead}</p>${banner}${itineraryHtml}${plannerHtml}${backupButtons}<div class="section"><div class="section-head"><div><p class="eyebrow">${isShared ? 'Destinations on this shared route' : 'All saved destinations'}</p><h2>${isShared ? `Shared places (${userPlaces.length})` : `Saved places (${userPlaces.length})`}</h2></div>${shareButton}</div>${userPlaces.length ? cards(userPlaces) : '<p class="empty">Tap Save on any destination card to keep it here and build your itinerary.</p>'}</div>${savedMap}`;
}
async function festivalsPage(selectedMonth) {
  const monthNum = selectedMonth ? Number(selectedMonth) : null;
  const url = (monthNum && monthNum >= 1 && monthNum <= 12) ? 'festivals?month=' + monthNum : 'festivals';
  const festList = await api(url);
  const activeTitle = (monthNum && monthNum >= 1 && monthNum <= 12) ? `Festivals in ${months[monthNum - 1]}` : 'Festivals Across India';
  const activeHeading = (monthNum && monthNum >= 1 && monthNum <= 12) ? `Festivals in ${months[monthNum - 1]}.` : 'Celebrations across India.';
  const tabs = `<nav class="month-selector-tabs" aria-label="Filter festivals by month"><a href="/festivals" class="month-tab ${!monthNum ? 'active' : ''}">All Months</a>${months.map((m, i) => `<a href="/festivals?month=${i + 1}" class="month-tab ${monthNum === (i + 1) ? 'active' : ''}">${m.slice(0, 3)}</a>`).join('')}</nav>`;
  const notice = '<p class="notice">Festival months represent recurring seasonal windows. Always verify exact dates, venues and schedules with the linked source. Links labelled “State tourism site” lead to a general portal, not a festival-specific announcement.</p>';
  return `${breadcrumb([['Festival calendar']])}<p class="eyebrow">${activeTitle}</p><h1>${activeHeading}</h1><p class="lead">Select a month to explore vibrant traditional festivals, fairs and celebrations across Indian states and districts.</p>${tabs}${notice}<p><strong>${festList.length}</strong> celebrations found across India</p>${festivalCards(festList)}`;
}

async function monthPage(value) {
  return festivalsPage(value);
}
async function areaPage() {
  const [states, territories] = await Promise.all([api('states'), api('union-territories')]);
  const group = (items, label) => `<section class="section"><p class="eyebrow">${label}</p><h2>${label === 'States' ? 'Choose a state' : 'Choose a union territory'}</h2><div class="cards">${items.map(r => regionCard(r, label === 'States' ? 'State' : 'Union territory')).join('')}</div></section>`;
  return `${breadcrumb([['Explore by region']])}<p class="eyebrow">Start close to home</p><h1>Every corner has a story.</h1><p class="lead">Choose a state or union territory, then select a district for places, local food and celebrations.</p><div class="state-search-box"><span>⌕</span><input type="text" id="state-filter-input" placeholder="Quick find a state or territory (e.g. Odisha, Sikkim, Goa)..." aria-label="Filter states"></div><div id="states-group-wrap">${group(states, 'States')}${group(territories, 'Union territories')}</div>`;
}
function aboutPage() { return `${breadcrumb([['About']])}<p class="eyebrow">Built for curious travellers</p><h1>Travel deeper,<br>one district at a time.</h1><p class="lead">India Explorer helps you move beyond a checklist of famous landmarks. Find the local context, heritage, celebrations and practical starting points that make a destination memorable.</p><div class="about-grid"><div><h3>Explore with context</h3><p>Browse India’s states and union territories, then follow the directory into districts and detailed places.</p></div><div><h3>Save your ideas</h3><p>Favorites and recently viewed places stay on this device, so planning feels personal without an account.</p></div><div><h3>Travel responsibly</h3><p>Tourism details and festival dates can change. Use the linked official sources to confirm plans before you go.</p></div></div>`; }

function initExploreControls() {
  const grid = document.getElementById('explore-grid-container');
  const gridBtn = document.getElementById('view-grid-btn');
  const listBtn = document.getElementById('view-list-btn');
  const mapBtn = document.getElementById('view-map-btn');
  const mapWrap = document.getElementById('explore-map-container');
  const sort = document.getElementById('explore-sort');
  if (!grid) return;

  function setMode(mode) {
    if (listBtn) {
      listBtn.classList.toggle('active', mode === 'list');
      listBtn.setAttribute('aria-pressed', String(mode === 'list'));
    }
    if (gridBtn) {
      gridBtn.classList.toggle('active', mode === 'grid');
      gridBtn.setAttribute('aria-pressed', String(mode === 'grid'));
    }
    if (mapBtn) {
      mapBtn.classList.toggle('active', mode === 'map');
      mapBtn.setAttribute('aria-pressed', String(mode === 'map'));
    }
    if (mode === 'map') {
      grid.style.display = 'none';
      if (mapWrap) mapWrap.style.display = 'block';
      if (window.initExploreMapView) window.initExploreMapView();
    } else {
      grid.classList.toggle('list-view', mode === 'list');
      grid.style.display = 'block';
      if (mapWrap) mapWrap.style.display = 'none';
    }
  }

  if (gridBtn) gridBtn.onclick = () => setMode('grid');
  if (listBtn) listBtn.onclick = () => setMode('list');
  if (mapBtn) mapBtn.onclick = () => setMode('map');
  if (sort) {
    sort.onchange = () => {
      const cards = Array.from(grid.children).filter(el => el.classList.contains('place-card'));
      if (!cards.length) return;
      const mode = sort.value;
      if (mode === 'default') return;
      cards.sort((a, b) => {
        const an = (a.querySelector('h3')?.textContent || '').trim().toLowerCase();
        const bn = (b.querySelector('h3')?.textContent || '').trim().toLowerCase();
        return mode === 'name-desc' ? bn.localeCompare(an) : an.localeCompare(bn);
      });
      cards.forEach(card => grid.appendChild(card));
    };
  }
  window.__exploreSetMode = setMode;

  const sidebar = document.getElementById('explore-filters');
  const toggle = document.getElementById('filter-drawer-toggle');
  const closeBtn = document.getElementById('filter-drawer-close');
  const backdrop = document.getElementById('filter-backdrop');
  function setDrawer(open) {
    if (!sidebar) return;
    sidebar.classList.toggle('open', open);
    if (toggle) toggle.setAttribute('aria-expanded', String(open));
    if (backdrop) backdrop.hidden = !open;
    document.body.classList.toggle('filter-drawer-open', open);
  }
  if (toggle) toggle.onclick = () => setDrawer(!sidebar.classList.contains('open'));
  if (closeBtn) closeBtn.onclick = () => setDrawer(false);
  if (backdrop) backdrop.onclick = () => setDrawer(false);
  document.onkeydown = (event) => { if (event.key === 'Escape' && sidebar && sidebar.classList.contains('open')) setDrawer(false); };
}

let exploreMapInstance = null;

function initExploreMap() {
  const container = document.getElementById('explore-leaflet-map');
  const mapWrap = document.getElementById('explore-map-container');
  const gridWrap = document.getElementById('explore-grid-container');
  const gridBtn = document.getElementById('view-grid-btn');
  const mapBtn = document.getElementById('view-map-btn');

  if (!container || !window.L) return;

  const placesDataRaw = container.dataset.places;
  let placesList = [];
  try {
    placesList = JSON.parse(placesDataRaw || '[]');
  } catch (e) {
    placesList = [];
  }

  function setupMap(userLocation) {
    if (exploreMapInstance) {
      exploreMapInstance.remove();
      exploreMapInstance = null;
    }
    exploreMapInstance = L.map('explore-leaflet-map').setView([22.5, 82.0], 5);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; OpenStreetMap contributors'
    }).addTo(exploreMapInstance);

    const bounds = [];
    const cluster = (window.L && L.markerClusterGroup)
      ? L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 48, spiderfyOnMaxZoom: true })
      : null;
    const withCoords = placesList.filter(p => Number.isFinite(Number(p.lat)) && Number.isFinite(Number(p.lon)));
    let display = withCoords;
    if (userLocation) {
      display = withCoords
        .map(p => ({ ...p, _km: haversineKm(userLocation.lat, userLocation.lon, Number(p.lat), Number(p.lon)) }))
        .sort((a, b) => a._km - b._km)
        .slice(0, 60);
    }
    display.forEach(p => {
      if (p.lat && p.lon) {
        bounds.push([p.lat, p.lon]);
        const marker = L.circleMarker([p.lat, p.lon], {
          radius: 8,
          fillColor: '#b66b49',
          color: '#f6f3ec',
          weight: 2,
          opacity: 1,
          fillOpacity: 0.95
        });

        const popupContent = `
          <div class="map-popup-card">
            ${imgTag(p.image_url, p.name, 'loading="lazy" decoding="async"')}
            <div class="map-popup-body">
              <span class="badge">${(p.category || '').toUpperCase()}</span>
              <h4>${p.name}</h4>
              <p>${p.district}, ${p.state}</p>
              ${Number.isFinite(p._km) ? `<p class="muted" style="margin:.25rem 0 0;">~${p._km} km straight-line from your location</p>` : ''}
              <a href="/place/${p.slug}">View destination &rarr;</a>
            </div>
          </div>
        `;
        marker.bindPopup(popupContent);
        if (cluster) cluster.addLayer(marker); else marker.addTo(exploreMapInstance);
      }
    });
    if (cluster) exploreMapInstance.addLayer(cluster);

    const countEl = document.getElementById('explore-map-count');
    if (countEl) {
      if (userLocation) countEl.textContent = `Showing ${display.length} nearest places on map (straight-line distance).`;
      else countEl.textContent = `Showing ${display.length} mapped places for current filters.`;
    }
    const noteEl = document.getElementById('explore-map-note');
    if (noteEl && userLocation) noteEl.textContent = 'Nearest places are based on your device location and stored place coordinates (straight-line distance). Distances are not travel times.';

    if (userLocation) {
      const you = L.circleMarker([userLocation.lat, userLocation.lon], { radius: 7, fillColor: '#244b3c', color: '#f6f3ec', weight: 2, fillOpacity: 1 }).addTo(exploreMapInstance);
      you.bindPopup('<strong>Your location</strong><p class="muted" style="margin:.25rem 0 0;">Used only to find nearby stored destinations on this map.</p>');
      bounds.push([userLocation.lat, userLocation.lon]);
    }

    if (bounds.length > 0) {
      exploreMapInstance.fitBounds(bounds, { padding: [40, 40], maxZoom: 12 });
    }
  }

    window.initExploreMapView = () => {
      setupMap();
      setTimeout(() => {
        if (exploreMapInstance) exploreMapInstance.invalidateSize();
      }, 150);
    };

    if (gridBtn && mapBtn) {
      if (window.__exploreSetMode) {
        gridBtn.onclick = () => window.__exploreSetMode('grid');
        mapBtn.onclick = () => window.__exploreSetMode('map');
      } else {
        gridBtn.onclick = () => {
          gridBtn.classList.add('active');
          gridBtn.setAttribute('aria-pressed', 'true');
          mapBtn.classList.remove('active');
          mapBtn.setAttribute('aria-pressed', 'false');
          if (gridWrap) gridWrap.style.display = 'block';
          if (mapWrap) mapWrap.style.display = 'none';
        };

        mapBtn.onclick = () => {
          mapBtn.classList.add('active');
          mapBtn.setAttribute('aria-pressed', 'true');
          gridBtn.classList.remove('active');
          gridBtn.setAttribute('aria-pressed', 'false');
          if (gridWrap) gridWrap.style.display = 'none';
          if (mapWrap) mapWrap.style.display = 'block';
          setupMap();
          setTimeout(() => {
            if (exploreMapInstance) exploreMapInstance.invalidateSize();
          }, 150);
        };
      }

      if (mapWrap && mapWrap.dataset.mapFirst === 'true') mapBtn.click();

      const nearMeBtn = document.getElementById('explore-near-me');
      if (nearMeBtn) nearMeBtn.setAttribute('aria-pressed', 'false');
      if (nearMeBtn) {
        nearMeBtn.onclick = () => {
          if (!navigator.geolocation) {
            const note = document.getElementById('explore-map-note');
            if (note) note.textContent = 'Location is not available in this browser. You can still use the map filters and markers.';
            return;
          }
          nearMeBtn.disabled = true;
          nearMeBtn.textContent = 'Locating...';
          navigator.geolocation.getCurrentPosition((pos) => {
            const loc = { lat: pos.coords.latitude, lon: pos.coords.longitude };
            if (window.__exploreSetMode) window.__exploreSetMode('map'); else mapBtn.click();
            setupMap(loc);
            setTimeout(() => { if (exploreMapInstance) exploreMapInstance.invalidateSize(); }, 150);
            nearMeBtn.textContent = 'Near me';
            nearMeBtn.setAttribute('aria-pressed', 'true');
            nearMeBtn.disabled = false;
          }, () => {
            const note = document.getElementById('explore-map-note');
            if (note) note.textContent = 'Could not access your location. Map still shows places matching current filters.';
            nearMeBtn.textContent = 'Near me';
            nearMeBtn.disabled = false;
          }, { timeout: 8000, maximumAge: 300000 });
        };
      }
    }
}

let circuitMapInstance = null;
let savedMapInstance = null;
function wireSavedBackup() {
  const exportBtn = document.getElementById('export-saved');
  const importInput = document.getElementById('import-saved-file');
  if (exportBtn) {
    exportBtn.onclick = () => {
      const backup = {
        version: 1,
        exportedAt: new Date().toISOString(),
        saved: [...saved],
        collections: collections
      };
      const blob = new Blob([JSON.stringify(backup, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'india-explorer-backup.json';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      profileStatus('Backup downloaded.');
    };
  }
  if (importInput) {
    importInput.onchange = async (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      try {
        const text = await file.text();
        const data = JSON.parse(text);
        if (data.saved && Array.isArray(data.saved)) {
          data.saved.forEach(slug => { if (typeof slug === 'string') saved.add(slug); });
          try { localStorage.setItem('india-locally-saved', JSON.stringify([...saved])); } catch { /* optional */ }
        }
        if (data.collections && Array.isArray(data.collections)) {
          const existingIds = new Set(collections.map(c => c.id));
          data.collections.forEach(item => {
            if (item && typeof item.id === 'string' && typeof item.name === 'string') {
              if (!existingIds.has(item.id)) {
                collections.push({ id: item.id, name: String(item.name).slice(0, 40), slugs: Array.isArray(item.slugs) ? item.slugs.filter(s => typeof s === 'string') : [] });
                existingIds.add(item.id);
              }
            }
          });
          persistCollections();
        }
        updateCount();
        renderProfile();
        hydrateSavedPage();
        profileStatus('Backup restored.');
      } catch (err) {
        profileStatus('Import failed: invalid file.');
      }
      e.target.value = '';
    };
  }
}

function initSavedMap() {
  const container = document.getElementById('saved-leaflet-map');
  if (!container || !window.L) return;

  let placesList = [];
  try { placesList = JSON.parse(container.dataset.places || '[]'); } catch { placesList = []; }

  if (savedMapInstance) { savedMapInstance.remove(); savedMapInstance = null; }
  savedMapInstance = L.map('saved-leaflet-map').setView([22.5, 82.0], 5);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '© OpenStreetMap contributors'
  }).addTo(savedMapInstance);

  const bounds = [];
  placesList.forEach(p => {
    if (p.lat && p.lon) {
      bounds.push([p.lat, p.lon]);
      const marker = L.circleMarker([p.lat, p.lon], {
        radius: 8, fillColor: '#d46a3b', color: '#ffffff', weight: 2, opacity: 1, fillOpacity: 0.95
      }).addTo(savedMapInstance);
      const popupContent = `
        <div class="map-popup-card">
          ${imgTag(p.image_url, p.name, 'loading="lazy" decoding="async"')}
          <div class="map-popup-body">
            <span class="badge">${(p.category || '').toUpperCase()}</span>
            <h4>${p.name}</h4>
            <p>${p.district}, ${p.state}</p>
            <a href="/place/${p.slug}">View destination ↗</a>
          </div>
        </div>`;
      marker.bindPopup(popupContent);
    }
  });
  if (bounds.length > 0) {
    savedMapInstance.fitBounds(bounds, { padding: [40, 40], maxZoom: 12 });
  }
  setTimeout(() => { if (savedMapInstance) savedMapInstance.invalidateSize(); }, 150);
}

function initTripPlanner() {
  const root = document.getElementById('trip-planner');
  if (!root) return;
  const poolBody = document.getElementById('trip-pool-body');
  const board = document.getElementById('trip-board');
  const addDayBtn = document.getElementById('trip-add-day');
  const autoBtn = document.getElementById('trip-auto');
  const clearBtn = document.getElementById('trip-clear');
  if (!poolBody || !board) return;

  const savedKey = [...saved].sort().join(',');
  const trip = readTripPlan(savedKey);
  // ensure at least one day if there are saved places
  if (saved.size > 0 && trip.days.length === 0) trip.days.push([]);

  let allPlaces = [];
  let bySlug = new Map();
  loadPlaces().then(places => {
    allPlaces = places;
    bySlug = new Map(places.map(p => [p.slug, p]));
    render();
  }).catch(() => {});

  function persist() { try { localStorage.setItem('india-locally-trip', JSON.stringify(trip)); } catch {} }

  function placeOf(slug) { return bySlug.get(slug); }

  function unscheduledSlugs() {
    const used = new Set(trip.days.flat());
    return [...saved].filter(s => !used.has(s));
  }

  function render() {
    // pool
    const poolSlugs = unscheduledSlugs();
    const poolHead = root.querySelector('.trip-pool-head');
    if (poolHead) poolHead.textContent = `Unscheduled (${poolSlugs.length})`;
    poolBody.innerHTML = poolSlugs.map(slug => stopHtml(slug, -1)).join('');
    // days
    const plannedCount = trip.days.reduce((n,d)=>n+d.length,0);
    const summary = root.querySelector('#trip-plan-summary');
    if (summary) summary.textContent = `${trip.days.length} day${trip.days.length===1?'':'s'} planned ? ${plannedCount} stop${plannedCount===1?'':'s'} scheduled`;
    board.innerHTML = trip.days.map((day, di) => `
      <div class="trip-day" data-day="${di}">
        <div class="trip-day-head">Day ${di + 1}<button class="trip-day-remove" type="button" data-remove-day="${di}" aria-label="Remove day">Remove day</button></div>
        <div class="trip-day-meta">
          <label>Start <input type="time" data-day-start="${di}" value="${esc(dayStartValue(trip.meta, di))}" aria-label="Day ${di + 1} start time"></label>
          <label>Note <input type="text" maxlength="120" data-day-note="${di}" value="${esc((trip.meta[di] && trip.meta[di].note) || '')}" placeholder="e.g. market morning" aria-label="Day ${di + 1} note"></label>
        </div>
        <div class="trip-day-body" data-day="${di}">
          ${day.length ? day.map((slug, si) => {
            const p = placeOf(slug);
            const prev = si > 0 ? placeOf(day[si-1]) : null;
            const leg = (prev && p) ? `<div class="trip-leg">📏 ~${haversineKm(prev.latitude, prev.longitude, p.latitude, p.longitude)} km straight-line from previous</div>` : '';
            return stopHtml(slug, di) + `<span class="trip-stop-time">${esc(stopTime(trip.meta, di, si))}</span>` + leg;
          }).join('') : '<div class="trip-day-empty">Drop places here</div>'}
        </div>
      </div>`).join('');
    wireDrag();
    wireDayMeta();
  }

  function refreshItinerary() {
    const builder = document.getElementById('saved-itinerary-builder');
    const userPlaces = allPlaces.filter(p => saved.has(p.slug));
    if (!builder || userPlaces.length < 2) return;
    const planParam = serializeTripPlan(trip);
    const shareUrl = `${location.origin}/saved?places=${userPlaces.map(p => encodeURIComponent(p.slug)).join(',')}${planParam ? `&plan=${planParam}` : ''}`;
    builder.innerHTML = generateItineraryHtml(userPlaces, shareUrl, trip);
    const copyLink = document.getElementById('copy-saved-link');
    if (copyLink) copyLink.dataset.shareUrl = shareUrl;
    const planned = (trip.days || []).flat().map(slug => bySlug.get(slug)).filter(Boolean);
    if (planned.length >= 2) {
      const byDay = (trip.days || []).map(day => day.map(slug => bySlug.get(slug)).filter(Boolean)).filter(day => day.length);
      let totalDistance = 0;
      byDay.forEach(day => { totalDistance += pathDistance(day); });
      const counts = byDay.map(d => d.length);
      const mean = counts.reduce((a, b) => a + b, 0) / (counts.length || 1);
      const variance = counts.length > 1 ? counts.reduce((sum, c) => sum + Math.pow(c - mean, 2), 0) / counts.length : 0;
      const balance = counts.length > 1 && mean ? Math.max(0, 1 - (Math.sqrt(variance) / mean)) : 1;
      const categories = new Set(planned.map(p => p.category).filter(Boolean));
      showTripScore({
        days: byDay,
        totalDistanceKm: Math.round(totalDistance * 10) / 10,
        categoryDiversity: Math.round((categories.size / Math.max(1, planned.length)) * 1000) / 1000,
        dayBalance: Math.round(balance * 1000) / 1000,
        mixedStateDays: byDay.filter(d => new Set(d.map(p => p.state)).size > 1).length,
      });
    } else {
      showTripScore(null);
    }
  }

  function wireDayMeta() {
    root.querySelectorAll('[data-day-start], [data-day-note]').forEach(input => {
      input.onchange = () => {
        const di = Number(input.dataset.dayStart ?? input.dataset.dayNote);
        if (!trip.meta[di]) trip.meta[di] = {};
        if (input.dataset.dayStart !== undefined) {
          trip.meta[di].start = /^\d{2}:\d{2}$/.test(input.value) ? input.value : '09:00';
        } else {
          trip.meta[di].note = input.value.trim().slice(0, 120);
        }
        persist();
        render();
        refreshItinerary();
      };
    });
  }

  function stopHtml(slug, dayIdx) {
    const p = placeOf(slug);
    if (!p) return '';
    return `<div class="trip-stop" draggable="true" data-slug="${esc(slug)}" data-day="${dayIdx}">
      ${imgTag(p.image_url || fallbackImage(p.state_slug), p.name, 'loading="lazy" decoding="async"')}
      <div class="trip-stop-info"><strong>${esc(p.name)}</strong><span>${esc(p.district)}, ${esc(p.state)}</span></div>
      <button class="trip-stop-remove" type="button" data-remove="${esc(slug)}" aria-label="Remove">×</button>
    </div>`;
  }

  function wireDrag() {
    // dragstart
    board.querySelectorAll('.trip-stop, #trip-pool-body .trip-stop').forEach(el => {
      el.addEventListener('dragstart', e => {
        e.dataTransfer.setData('text/plain', el.dataset.slug);
        e.dataTransfer.effectAllowed = 'move';
        el.classList.add('dragging');
      });
      el.addEventListener('dragend', () => el.classList.remove('dragging'));
    });
    // remove buttons
    root.querySelectorAll('.trip-stop-remove').forEach(btn => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const slug = btn.dataset.remove;
        // remove from any day
        trip.days.forEach(day => {
          const i = day.indexOf(slug);
          if (i !== -1) day.splice(i, 1);
        });
        persist();
        render();
        refreshItinerary();
      };
    });
    // day remove
    root.querySelectorAll('.trip-day-remove').forEach(btn => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const di = Number(btn.dataset.removeDay);
        // move its places back to pool (just remove the day)
        trip.days.splice(di, 1);
        persist();
        render();
        refreshItinerary();
      };
    });
    // drop targets
    const targets = [...root.querySelectorAll('.trip-day-body'), poolBody];
    targets.forEach(t => {
      t.addEventListener('dragover', e => { e.preventDefault(); t.classList.add('drag-over'); e.dataTransfer.dropEffect = 'move'; });
      t.addEventListener('dragleave', () => t.classList.remove('drag-over'));
      t.addEventListener('drop', e => {
        e.preventDefault();
        t.classList.remove('drag-over');
        const slug = e.dataTransfer.getData('text/plain');
        if (!slug) return;
        const targetDay = t.dataset.day;
        // remove from source
        trip.days.forEach(day => {
          const i = day.indexOf(slug);
          if (i !== -1) day.splice(i, 1);
        });
        if (targetDay === '-1') {
          // pool: already removed, nothing to add
        } else {
          const di = Number(targetDay);
          if (!trip.days[di]) trip.days[di] = [];
          trip.days[di].push(slug);
        }
        // remove empty trailing days? keep
        persist();
        render();
        refreshItinerary();
      });
    });
  }

  if (addDayBtn) addDayBtn.onclick = () => { trip.days.push([]); persist(); render(); refreshItinerary(); };
  function haversineDistance(a, b) {
    return haversineKm(a.latitude, a.longitude, b.latitude, b.longitude);
  }
  function pathDistance(items) {
    let total = 0;
    for (let i = 1; i < items.length; i++) total += haversineDistance(items[i - 1], items[i]);
    return total;
  }
  function nearestOrder(items, start) {
    const remaining = items.slice();
    if (!remaining.length) return [];
    let first = start;
    if (!first) first = remaining.slice().sort((a, b) => (a.latitude - b.latitude) || (a.longitude - b.longitude))[0];
    const ordered = [first];
    for (let i = remaining.length - 1; i >= 0; i--) if (remaining[i].slug === first.slug) remaining.splice(i, 1);
    while (remaining.length) {
      const current = ordered[ordered.length - 1];
      let best = 0, bestDist = Infinity;
      remaining.forEach((p, idx) => {
        const d = haversineDistance(current, p);
        if (d < bestDist || (d === bestDist && p.name < remaining[best].name)) { bestDist = d; best = idx; }
      });
      ordered.push(remaining.splice(best, 1)[0]);
    }
    return ordered;
  }
  function twoOpt(items) {
    const best = items.slice();
    if (best.length < 4) return best;
    let improved = true;
    while (improved) {
      improved = false;
      for (let i = 1; i < best.length - 2; i++) {
        for (let j = i + 1; j < best.length; j++) {
          if (j - i === 1) continue;
          const candidate = best.slice(0, i).concat(best.slice(i, j).reverse(), best.slice(j));
          if (pathDistance(candidate) + 0.01 < pathDistance(best)) {
            best.splice(0, best.length, ...candidate);
            improved = true;
          }
        }
      }
    }
    return best;
  }
  function clusterPlaces(items, dayCount) {
    const remaining = items.slice();
    if (!remaining.length) return [];
    const k = Math.max(1, Math.min(dayCount, remaining.length));
    const seeds = [remaining.slice().sort((a, b) => (a.latitude - b.latitude) || (a.longitude - b.longitude))[0]];
    let pool = remaining.filter(p => p.slug !== seeds[0].slug);
    while (seeds.length < k && pool.length) {
      let next = pool[0], nextScore = -1;
      pool.forEach(p => {
        const score = Math.min(...seeds.map(s => haversineDistance(p, s)));
        if (score > nextScore) { nextScore = score; next = p; }
      });
      seeds.push(next);
      pool = pool.filter(p => p.slug !== next.slug);
    }
    const clusters = seeds.map(s => [s]);
    const maxSize = Math.ceil(items.length / k);
    pool.sort((a, b) => (a.latitude - b.latitude) || (a.longitude - b.longitude)).forEach(place => {
      let best = 0, bestCost = Infinity;
      clusters.forEach((cluster, idx) => {
        const full = cluster.length >= maxSize ? 1 : 0;
        const dist = Math.min(...cluster.map(p => haversineDistance(place, p)));
        const cost = full * 100000 + dist + cluster.length * 0.01;
        if (cost < bestCost) { bestCost = cost; best = idx; }
      });
      clusters[best].push(place);
    });
    return clusters.filter(c => c.length);
  }
  function optimizeTrip(places, requestedDays) {
    const n = places.length;
    const dayCount = Math.max(1, Math.min(requestedDays || Math.max(1, Math.ceil(n / 3)), n, 14));
    const clusters = clusterPlaces(places, dayCount).sort((a, b) => {
      const alat = Math.min(...a.map(p => p.latitude)), blat = Math.min(...b.map(p => p.latitude));
      if (alat !== blat) return alat - blat;
      return Math.min(...a.map(p => p.longitude)) - Math.min(...b.map(p => p.longitude));
    });
    let previousEnd = null;
    let totalDistance = 0;
    const days = clusters.map(cluster => {
      const start = previousEnd ? cluster.slice().sort((a, b) => haversineDistance(previousEnd, a) - haversineDistance(previousEnd, b))[0] : null;
      const ordered = twoOpt(nearestOrder(cluster, start));
      const distance = Math.round(pathDistance(ordered) * 10) / 10;
      totalDistance += distance;
      previousEnd = ordered[ordered.length - 1];
      return { stops: ordered.map(p => p.slug), distance, categories: [...new Set(ordered.map(p => p.category).filter(Boolean))], states: [...new Set(ordered.map(p => p.state).filter(Boolean))] };
    });
    const counts = days.map(d => d.stops.length);
    const mean = counts.reduce((a, b) => a + b, 0) / (counts.length || 1);
    const variance = counts.length > 1 ? counts.reduce((sum, c) => sum + Math.pow(c - mean, 2), 0) / counts.length : 0;
    const balance = counts.length > 1 && mean ? Math.max(0, 1 - (Math.sqrt(variance) / mean)) : 1;
    const categories = new Set(days.flatMap(d => d.categories));
    return {
      days,
      totalDistanceKm: Math.round(totalDistance * 10) / 10,
      categoryDiversity: Math.round((categories.size / Math.max(1, n)) * 1000) / 1000,
      dayBalance: Math.round(balance * 1000) / 1000,
      mixedStateDays: days.filter(d => d.states.length > 1).length,
    };
  }
  function showTripScore(score) {
    let el = document.getElementById('trip-score');
    if (!el) {
      el = document.createElement('div');
      el.id = 'trip-score';
      el.className = 'trip-score';
      const board = document.getElementById('trip-board');
      if (board) board.insertAdjacentElement('beforebegin', el);
    }
    if (!score) { el.innerHTML = ''; return; }
    const warnings = [];
    if (score.mixedStateDays) warnings.push(`Some days include stops in different states. Check transport and route feasibility before relying on that grouping.`);
    warnings.push('Distances are straight-line estimates between coordinates, not road, rail, ferry or travel-time routes.');
    el.innerHTML = `
      <div class="trip-score-grid">
        <div><strong>${score.totalDistanceKm} km</strong><span>Total straight-line distance</span></div>
        <div><strong>${score.days.length}</strong><span>Days</span></div>
        <div><strong>${Math.round(score.dayBalance * 100)}%</strong><span>Day balance</span></div>
        <div><strong>${Math.round(score.categoryDiversity * 100)}%</strong><span>Category diversity</span></div>
      </div>
      <p class="trip-score-method">Optimized by balanced geographic clustering + nearest-neighbour ordering with 2-opt improvement.</p>
      ${warnings.map(w => `<p class="trip-score-warning">${esc(w)}</p>`).join('')}
    `;
  }

  if (autoBtn) autoBtn.onclick = () => {
    const selected = allPlaces.filter(p => saved.has(p.slug));
    if (selected.length < 2) return;
    const result = optimizeTrip(selected);
    trip.days = result.days.map(d => d.stops);
    persist();
    render();
    refreshItinerary();
    showTripScore(result);
  };
  if (clearBtn) clearBtn.onclick = () => {
    if (!confirm('Clear the day plan? Saved places stay in your favorites.')) return;
    trip.days = [];
    trip.meta = [];
    persist();
    render();
    refreshItinerary();
  };

  render();
  refreshItinerary();
}

function initCircuitMap() {
  const container = document.getElementById('circuit-leaflet-map');
  if (!container || !window.L) return;

  let stops = [];
  try {
    stops = JSON.parse(container.dataset.stops || '[]');
  } catch (e) {
    stops = [];
  }
  if (!stops.length) return;

  if (circuitMapInstance) {
    circuitMapInstance.remove();
    circuitMapInstance = null;
  }

  circuitMapInstance = L.map('circuit-leaflet-map').setView([stops[0].lat, stops[0].lon], 6);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18,
    attribution: '© OpenStreetMap contributors'
  }).addTo(circuitMapInstance);

  const latlngs = [];
  stops.forEach(s => {
    latlngs.push([s.lat, s.lon]);
    const stopIcon = L.divIcon({
      className: 'circuit-stop-marker',
      html: `<div style="background:#9d6752;color:#fbf9f8;font-weight:700;font-size:12px;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;border:2px solid #fbf9f8;box-shadow:0 2px 8px rgba(13,14,13,0.35);">${s.order}</div>`,
      iconSize: [26, 26],
      iconAnchor: [13, 13]
    });
    // Markers are visual; the stop list below provides the keyboard-accessible route to each place.
    const marker = L.marker([s.lat, s.lon], { icon: stopIcon, keyboard: false }).addTo(circuitMapInstance);
    const popupContent = `
      <div class="map-popup-card">
        ${imgTag(s.image_url, s.name, 'loading="lazy" decoding="async"')}
        <div class="map-popup-body">
          <span class="badge">STOP ${s.order} · ${esc(s.category).toUpperCase()}</span>
          <h4>${esc(s.name)}</h4>
          <p>${esc(s.district)}, ${esc(s.state)}</p>
          <a href="/place/${esc(s.slug)}">Explore destination ↗</a>
        </div>
      </div>
    `;
    marker.bindPopup(popupContent);
  });

  if (latlngs.length > 1) {
    L.polyline(latlngs, {
      color: '#627b93',
      weight: 4,
      dashArray: '8, 8',
      opacity: 0.85
    }).addTo(circuitMapInstance);
    circuitMapInstance.fitBounds(L.latLngBounds(latlngs), { padding: [40, 40] });
  }
}

function initRecentTracker() {
  const m = window.location.pathname.match(/^\/place\/([a-z0-9-]+)/);
  if (m) {
    saveRecent(m[1]);
  }
}

async function initRecentPlacesHome() {
  const section = document.getElementById('recent-places-section');
  const cardsContainer = document.getElementById('recent-places-cards');
  if (!section || !cardsContainer || !recent.length) return;

  try {
    const allPlaces = await loadPlaces();
    const recentItems = recent.map(slug => allPlaces.find(p => p.slug === slug)).filter(Boolean);
    if (!recentItems.length) return;

    cardsContainer.innerHTML = recentItems.map(placeCard).join('');
    section.hidden = false;
  } catch (e) {
    /* silent fallback */
  }
}

function initAreaFilter() {
  const input = document.getElementById('state-filter-input');
  const sortSelect = document.getElementById('state-sort-select');
  if (!input && !sortSelect) return;

  function applyFilterAndSort() {
    const term = input ? input.value.trim().toLowerCase() : '';
    const sortBy = sortSelect ? sortSelect.value : 'name';

    document.querySelectorAll('#states-group-wrap .cards').forEach(container => {
      const cards = Array.from(container.querySelectorAll('.region-card'));
      cards.sort((a, b) => {
        if (sortBy === 'places') {
          return (Number(b.dataset.places) || 0) - (Number(a.dataset.places) || 0);
        }
        if (sortBy === 'districts') {
          return (Number(b.dataset.districts) || 0) - (Number(a.dataset.districts) || 0);
        }
        return (a.dataset.name || '').localeCompare(b.dataset.name || '');
      });
      cards.forEach(card => {
        const text = (card.textContent || '').toLowerCase();
        card.style.display = (!term || text.includes(term)) ? '' : 'none';
        container.appendChild(card);
      });
    });
  }

  if (input) input.oninput = applyFilterAndSort;
  if (sortSelect) sortSelect.onchange = applyFilterAndSort;
}

async function route() {
  const version = ++routeVersion;
  const rawRoute = location.hash.slice(1) || (location.pathname + location.search) || '/';
  const [path, query] = rawRoute.split('?');
  const [, type, slug] = path.split('/');
  stopPictureSlideshows(root);
  root.innerHTML = `<section class="loading-shell" aria-live="polite"><div class="skeleton skeleton-kicker"></div><div class="skeleton skeleton-title"></div><div class="skeleton skeleton-copy"></div>${skeletonCards(3)}<p class="loading-message">Connecting to the travel database…</p></section>`;
  try {
    let html;
    if (!type) html = await home();
    else if (type === 'state') html = await statePage(slug);
    else if (type === 'district') html = await districtPage(slug);
    else if (type === 'place') html = await placePage(slug);
    else if (type === 'explore') html = await explorePage(query);
    else if (type === 'circuits') html = await circuitsPage();
    else if (type === 'circuit') html = await circuitPage(slug);
    else if (type === 'festivals') {
      const params = new URLSearchParams(query || '');
      html = await festivalsPage(params.get('month'));
    }
    else if (type === 'month') html = await monthPage(slug);
    else if (type === 'area') html = await areaPage();
    else if (type === 'about') html = aboutPage();
    else if (type === 'saved') html = await savedPage(query);
    else throw new Error('That page does not exist.');
    if (version !== routeVersion) return;
    if (type === 'saved' || type === 'explore' || type === 'circuit') {
      try { await loadLeaflet(); } catch { /* map degrades to the list view */ }
    }
    if (version !== routeVersion) return;
    root.innerHTML = html;
    initPictureSlideshows(root);
    if (!type) renderPersonalisedRow();
    if (type === 'saved') { renderProfile(); initSavedMap(); wireSavedBackup(); initTripPlanner(); }
    if (type === 'place') initPlaceEnhancements();
    if (type === 'explore') { initExploreControls(); initExploreMap(); initExploreLoadMore(); }
    if (type === 'circuit') initCircuitMap();
    if (type === 'area') initAreaFilter();
    if (type === 'state' || type === 'district') initCategoryFilterStrip();
  } catch (error) {
    if (version !== routeVersion) return;
    root.innerHTML = `<div class="error-state"><h1>A small detour.</h1><p role="alert">${esc(error.message)}</p><a class="button" href="/">Back to exploring</a></div>`;
  }
  syncSavedButtons();
  updateCount();
  window.scrollTo(0,0);
}

// Spotlight Search Controller
let cachedPlaces = null;
let cachedStates = null;
let cachedFestivals = null;
let cachedFood = null;
let spotlightDataPromise = null;

function spotlightDataReady() {
  return !!(cachedPlaces && cachedStates && cachedFestivals && cachedFood);
}

async function loadSpotlightData() {
  if (spotlightDataReady()) return true;
  if (spotlightDataPromise) return spotlightDataPromise;
  spotlightDataPromise = Promise.all([
    api('places'),
    api('states'),
    api('festivals'),
    api('food')
  ]).then(([p, s, f, food]) => {
    cachedPlaces = p;
    cachedStates = s;
    cachedFestivals = f;
    cachedFood = food;
    return true;
  }).catch(err => {
    console.error('Failed to preload spotlight data', err);
    return false;
  }).finally(() => {
    spotlightDataPromise = null;
  });
  return spotlightDataPromise;
}

function spotlightIsOpen() {
  const overlay = document.getElementById('spotlight-overlay');
  return !!(overlay && overlay.style.display !== 'none' && overlay.getAttribute('aria-hidden') === 'false');
}

function openSpotlight(initialQuery = '') {
  const overlay = document.getElementById('spotlight-overlay');
  const input = document.getElementById('spotlight-input');
  if (!overlay || !input) return;
  overlay.style.display = 'flex';
  overlay.setAttribute('aria-hidden', 'false');
  overlay.inert = false;
  document.body.style.overflow = 'hidden';
  input.value = initialQuery || '';
  input.focus({ preventScroll: true });
  renderSpotlightResults(input.value);
  loadSpotlightData().then(ready => {
    if (ready && spotlightIsOpen()) renderSpotlightResults(document.getElementById('spotlight-input')?.value || '');
  });
}

function closeSpotlight() {
  const overlay = document.getElementById('spotlight-overlay');
  if (!overlay) return;
  overlay.style.display = 'none';
  overlay.setAttribute('aria-hidden', 'true');
  overlay.inert = true;
  document.body.style.overflow = '';
}

function spotlightItems() {
  return [...document.querySelectorAll('#spotlight-results .spotlight-item')];
}

function moveSpotlightFocus(direction) {
  const items = spotlightItems();
  const input = document.getElementById('spotlight-input');
  if (!items.length) { input?.focus(); return; }
  const active = document.activeElement;
  const index = items.indexOf(active);
  if (direction > 0) {
    if (index < 0) items[0].focus();
    else if (index < items.length - 1) items[index + 1].focus();
    else input?.focus();
  } else {
    if (index < 0) items[items.length - 1].focus();
    else if (index > 0) items[index - 1].focus();
    else input?.focus();
  }
}

function renderSpotlightResults(query) {
  const container = document.getElementById('spotlight-results');
  if (!container) return;
  const q = query.trim().toLowerCase();

  if (!q) {
    const totalPlaces = (cachedPlaces && cachedPlaces.length) ? cachedPlaces.length : 3568;
    const totalFood = (cachedFood && cachedFood.length) ? cachedFood.length : '';
    container.innerHTML = `<div class="spotlight-hint">Type to instantly search across ${totalPlaces} destinations, ${totalFood ? `${totalFood} local-food notes, ` : ''}regions, and festivals...</div>`;
    return;
  }

  if (!spotlightDataReady()) {
    container.innerHTML = `<div class="spotlight-hint" role="status">Loading search index…</div>`;
    return;
  }

  const matchedPlaces = cachedPlaces.filter(p =>
    p.name.toLowerCase().includes(q) ||
    p.district.toLowerCase().includes(q) ||
    p.state.toLowerCase().includes(q) ||
    p.category.toLowerCase().includes(q)
  ).slice(0, 8);

  const matchedStates = cachedStates.filter(s =>
    s.name.toLowerCase().includes(q) ||
    s.description.toLowerCase().includes(q)
  ).slice(0, 4);

  const matchedFestivals = cachedFestivals.filter(f =>
    f.name.toLowerCase().includes(q) ||
    f.description.toLowerCase().includes(q)
  ).slice(0, 4);

  const matchedFood = cachedFood.filter(item =>
    item.district.toLowerCase().includes(q) ||
    item.state.toLowerCase().includes(q) ||
    item.food_notes.toLowerCase().includes(q)
  ).slice(0, 5);

  let html = '';

  if (matchedPlaces.length > 0) {
    html += `<div class="spotlight-group-title">Destinations (${matchedPlaces.length})</div>`;
    html += matchedPlaces.map(p => `
      <a href="/place/${esc(p.slug)}" class="spotlight-item">
        ${imgTag(p.image_url || fallbackImage(p.state_slug), '', 'class="spotlight-thumb" loading="lazy" decoding="async"')}
        <div class="spotlight-info">
          <div class="spotlight-name">${esc(p.name)} <span class="spotlight-cat-tag">${esc(p.category)}</span></div>
          <div class="spotlight-sub">${esc(p.district)}, ${esc(p.state)} ${documentedValue(p.entry_fee) ? `· 🎟 ${esc(p.entry_fee)}` : ''}</div>
        </div>
        <span class="spotlight-arrow" aria-hidden="true">↗</span>
      </a>
    `).join('');
  }

  if (matchedStates.length > 0) {
    html += `<div class="spotlight-group-title">States & Territories (${matchedStates.length})</div>`;
    html += matchedStates.map(s => `
      <a href="/state/${esc(s.slug)}" class="spotlight-item">
        <div class="spotlight-avatar" aria-hidden="true">🏛</div>
        <div class="spotlight-info">
          <div class="spotlight-name">${esc(s.name)} <span class="spotlight-cat-tag">${esc(s.kind === 'union_territory' ? 'UT' : 'State')}</span></div>
          <div class="spotlight-sub">${s.district_count} districts · ${esc(s.description.slice(0, 75))}...</div>
        </div>
        <span class="spotlight-arrow" aria-hidden="true">↗</span>
      </a>
    `).join('');
  }

  if (matchedFestivals.length > 0) {
    html += `<div class="spotlight-group-title">Festivals (${matchedFestivals.length})</div>`;
    html += matchedFestivals.map(f => `
      <a href="/festivals" class="spotlight-item">
        <div class="spotlight-avatar" aria-hidden="true">🎉</div>
        <div class="spotlight-info">
          <div class="spotlight-name">${esc(f.name)}</div>
          <div class="spotlight-sub">${esc(f.description.slice(0, 80))}...</div>
        </div>
        <span class="spotlight-arrow" aria-hidden="true">↗</span>
      </a>
    `).join('');
  }

  if (matchedFood.length > 0) {
    html += `<div class="spotlight-group-title">Local food (${matchedFood.length})</div>`;
    html += matchedFood.map(item => {
      const note = item.food_notes || '';
      const idx = note.toLowerCase().indexOf(q);
      const snippet = idx >= 0
        ? `${idx > 24 ? '…' : ''}${note.slice(Math.max(0, idx - 24), idx + q.length + 70)}${idx + q.length + 70 < note.length ? '…' : ''}`
        : note.slice(0, 94);
      return `
        <a href="/district/${esc(item.slug)}" class="spotlight-item">
          <div class="spotlight-avatar" aria-hidden="true">🍲</div>
          <div class="spotlight-info">
            <div class="spotlight-name">${esc(item.district)} <span class="spotlight-cat-tag">${esc(item.state)}</span></div>
            <div class="spotlight-sub">${esc(snippet)}</div>
          </div>
          <span class="spotlight-arrow" aria-hidden="true">↗</span>
        </a>
      `;
    }).join('');
  }

  const allResultsLink = `<a href="/search?q=${encodeURIComponent(query.trim())}" class="spotlight-item spotlight-all">
        <div class="spotlight-avatar" aria-hidden="true">⌕</div>
        <div class="spotlight-info">
          <div class="spotlight-name">Search all matches for “${esc(query.trim())}”</div>
          <div class="spotlight-sub">Grounded results and citations across the directory</div>
        </div>
        <span class="spotlight-arrow" aria-hidden="true">↗</span>
      </a>`;

  if (!html) {
    container.innerHTML = `<div class="spotlight-no-results">No destinations, states, festivals, or local-food notes found matching "<strong>${esc(query)}</strong>". Try searching for "Taj Mahal", "Chandigarh", "Puri", or "dosa".</div>` + allResultsLink;
  } else {
    container.innerHTML = html + allResultsLink;
  }
}

// Spotlight Keyboard & Click Events
document.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault();
    openSpotlight();
    return;
  }
  if (e.key === '/' && document.activeElement.tagName !== 'INPUT' && document.activeElement.tagName !== 'TEXTAREA') {
    e.preventDefault();
    openSpotlight();
    return;
  }
  if (!spotlightIsOpen()) return;
  if (e.key === 'Escape') {
    e.preventDefault();
    closeSpotlight();
    return;
  }
  if (e.key === 'ArrowDown') { e.preventDefault(); moveSpotlightFocus(1); return; }
  if (e.key === 'ArrowUp') { e.preventDefault(); moveSpotlightFocus(-1); return; }
  if (e.key === 'Tab') {
    const overlay = document.getElementById('spotlight-overlay');
    const focusable = overlay ? [...overlay.querySelectorAll('input, button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])')].filter(el => el.offsetParent !== null) : [];
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }
});

document.addEventListener('click', e => {
  const spotlightBtn = e.target.closest('#spotlight-btn');
  if (spotlightBtn) {
    e.preventDefault();
    openSpotlight();
    return;
  }
  const closeBtn = e.target.closest('#spotlight-close');
  if (closeBtn) {
    closeSpotlight();
    return;
  }
  const tagBtn = e.target.closest('.spotlight-tag');
  if (tagBtn) {
    const q = tagBtn.dataset.q;
    const input = document.getElementById('spotlight-input');
    if (input) {
      input.value = q;
      input.focus({ preventScroll: true });
      renderSpotlightResults(q);
    }
    return;
  }
  const overlay = document.getElementById('spotlight-overlay');
  if (e.target === overlay) {
    closeSpotlight();
    return;
  }
  if (e.target.closest('#spotlight-results .spotlight-item')) {
    closeSpotlight();
  }
});

const spotlightInput = document.getElementById('spotlight-input');
if (spotlightInput) {
  spotlightInput.addEventListener('input', e => {
    renderSpotlightResults(e.target.value);
  });
}

function submitSearch(form) { const params = new URLSearchParams(); for (const [key, value] of new FormData(form)) if (value) params.set(key, value); location.hash = '/explore' + (params.toString() ? `?${params}` : ''); }
document.addEventListener('submit', event => { if (event.target.id === 'filters' || event.target.id === 'home-search' || event.target.id === 'nav-search') { event.preventDefault(); submitSearch(event.target); } });

document.addEventListener('submit', async event => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement) || form.id !== 'correction-form') return;
  event.preventDefault();
  const status = form.querySelector('.correction-status');
  const body = new FormData(form);
  const payload = {
    place_slug: form.dataset.slug,
    field: String(body.get('field') || ''),
    value: String(body.get('value') || '').trim(),
    reason: String(body.get('reason') || '').trim(),
    source_url: String(body.get('source_url') || '').trim(),
    website: String(body.get('website') || ''),
  };
  if (status) status.textContent = 'Sending for review…';
  try {
    const response = await fetch('/api/corrections', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail || 'We could not submit that correction. Please try again.');
    if (status) status.textContent = result.message || 'Thanks — sent for editorial review.';
    form.reset();
  } catch (error) {
    if (status) status.textContent = error.message;
  }
});

root.addEventListener('click', event => {
  const printBtn = event.target.closest('[data-print]');
  if (printBtn) { window.print(); return; }
  const sharedSave = event.target.closest('#save-shared');
  if (sharedSave) {
    const slugs = (sharedSave.dataset.shared || '').split(',').filter(Boolean);
    slugs.forEach(slug => {
      saved.add(slug);
      document.querySelectorAll(`[data-save="${slug}"]`).forEach(button => {
        button.textContent = '♥ Saved';
        button.setAttribute('aria-pressed', 'true');
      });
    });
    try { localStorage.setItem('india-locally-saved', JSON.stringify([...saved])); } catch { /* optional enhancement */ }
    const sharedPlan = parseSharedPlan(location.search.replace(/^\?/, '') || location.hash.split('?')[1] || '');
    if (sharedPlan.days.length) {
      try {
        localStorage.setItem('india-locally-trip', JSON.stringify({
          savedKey: [...saved].sort().join(','),
          days: sharedPlan.days,
          meta: sharedPlan.meta,
        }));
      } catch { /* optional enhancement */ }
    }
    updateCount();
    renderProfile();
    renderPersonalisedRow();
    sharedSave.textContent = 'Saved to your collection ✓';
    sharedSave.disabled = true;
    return;
  }
  const copyLink = event.target.closest('#copy-saved-link');
  if (copyLink) {
    copyText(copyLink.dataset.shareUrl || location.href).then(copied => {
      copyLink.textContent = copied ? '✓ Link copied' : 'Copy failed — use your browser share menu';
    });
    return;
  }
  const button = event.target.closest('[data-save]');
  if (button) {
    const slug = button.dataset.save;
    if (saved.has(slug)) saved.delete(slug); else saved.add(slug);
    try { localStorage.setItem('india-locally-saved', JSON.stringify([...saved])); }
    catch { button.textContent = 'Storage unavailable'; return; }
    syncSavedButtons();
    updateCount();
    renderProfile();
    renderPersonalisedRow();
    if (location.hash === '#/saved' || currentPath === '/saved') route();
  }
});
document.querySelector('#theme-toggle').addEventListener('click', () => { const dark = document.body.dataset.theme !== 'dark'; document.body.dataset.theme = dark ? 'dark' : 'light'; localStorage.setItem('india-locally-theme', dark ? 'dark' : 'light'); updateThemeButtons(); });
document.querySelector('#menu-toggle').addEventListener('click', () => { const nav = document.querySelector('#nav-links'); const open = nav.classList.toggle('open'); document.querySelector('#menu-toggle').setAttribute('aria-expanded', open); });
document.querySelector('#nav-links').addEventListener('click', event => { if (event.target.closest('a')) document.querySelector('#nav-links').classList.remove('open'); });
const profileToggle = document.querySelector('#profile-toggle');
if (profileToggle) {
  profileToggle.addEventListener('click', () => setProfileOpen(!document.querySelector('#profile-drawer').classList.contains('open')));
  document.querySelector('#profile-close')?.addEventListener('click', () => setProfileOpen(false));
  document.querySelector('#profile-scrim')?.addEventListener('click', () => setProfileOpen(false));
  document.querySelector('#profile-drawer')?.addEventListener('click', event => { if (event.target.closest('a')) setProfileOpen(false); });
  document.addEventListener('keydown', event => {
    const drawer = document.querySelector('#profile-drawer');
    if (!drawer || !drawer.classList.contains('open')) return;
    if (event.key === 'Escape') { event.preventDefault(); setProfileOpen(false); return; }
    if (event.key !== 'Tab') return;
    const focusable = profileFocusable();
    if (!focusable.length) { event.preventDefault(); drawer.focus(); return; }
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && (document.activeElement === first || document.activeElement === drawer)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
  document.querySelector('#profile-avatar-options')?.addEventListener('click', event => {
    const choice = event.target.closest('[data-avatar]');
    if (!choice) return;
    profile.avatar = choice.dataset.avatar || '';
    persistProfile();
    renderAvatar();
    profileStatus('Avatar saved on this device.');
  });
  document.querySelector('#profile-avatar-upload')?.addEventListener('change', event => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (!file.type.startsWith('image/')) { profileStatus('Choose an image file to use as your avatar.'); return; }
    downscaleAvatar(file)
      .then(dataUrl => { profile.avatar = dataUrl; persistProfile(); renderAvatar(); profileStatus('Photo saved on this device.'); })
      .catch(() => profileStatus('That image could not be read. Try a different file.'));
  });
  document.querySelector('#collection-form')?.addEventListener('submit', event => {
    event.preventDefault();
    const input = document.querySelector('#collection-name');
    const name = input.value.trim().slice(0, 40);
    if (!name) { input.focus(); return; }
    collections.push({ id: `c${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, name, slugs: [...saved] });
    persistCollections();
    renderCollections();
    input.value = '';
    profileStatus(`“${name}” created with ${saved.size} saved place${saved.size === 1 ? '' : 's'}.`);
  });
  document.querySelector('#profile-collection-list')?.addEventListener('click', async event => {
    const addButton = event.target.closest('[data-collection-add]');
    const copyButton = event.target.closest('[data-collection-copy]');
    const deleteButton = event.target.closest('[data-collection-delete]');
    const collection = id => collections.find(item => item.id === id);
    if (addButton) {
      const item = collection(addButton.dataset.collectionAdd);
      if (!item) return;
      item.slugs = [...new Set([...item.slugs, ...saved])];
      persistCollections();
      renderCollections();
      profileStatus(`Added your saved places to “${item.name}”.`);
      return;
    }
    if (copyButton) {
      const item = collection(copyButton.dataset.collectionCopy);
      if (!item) return;
      const copied = await copyText(collectionShareUrl(item));
      copyButton.textContent = copied ? '✓ Link copied' : 'Copy failed';
      profileStatus(copied ? 'Shareable link copied to your clipboard.' : 'Could not copy the link on this browser.');
      return;
    }
    if (deleteButton) {
      const item = collection(deleteButton.dataset.collectionDelete);
      if (!item) return;
      if (!confirm(`Delete the collection “${item.name}”? Saved places stay in your favorites.`)) return;
      collections = collections.filter(entry => entry.id !== item.id);
      persistCollections();
      renderCollections();
      profileStatus('Collection deleted.');
    }
  });
  document.querySelector('#profile-form')?.addEventListener('submit', event => {
    event.preventDefault();
    profile = {
      name: document.querySelector('#profile-name').value.trim().slice(0, 40),
      interests: [...document.querySelectorAll('#profile-interests input:checked')].map(input => input.value),
      avatar: profile.avatar
    };
    persistProfile();
    renderProfile();
    renderPersonalisedRow();
    profileStatus('Profile saved on this device.');
  });
  document.querySelector('#profile-theme')?.addEventListener('click', () => document.querySelector('#theme-toggle').click());
  document.querySelector('#profile-reset')?.addEventListener('click', () => {
    if (!confirm('Reset your traveler profile, saved places, collections and history on this device?')) return;
    try { ['india-locally-profile', 'india-locally-saved', 'india-locally-recent', 'india-locally-theme', COLLECTIONS_KEY].forEach(key => localStorage.removeItem(key)); } catch { /* optional enhancement */ }
    profile = emptyProfile(); collections = []; saved = new Set(); recent = []; updateCount();
    document.body.dataset.theme = 'light';
    updateThemeButtons();
    renderProfile();
    renderPersonalisedRow();
    profileStatus('Local data cleared.');
  });
}
document.body.dataset.theme = localStorage.getItem('india-locally-theme') || 'light';
updateThemeButtons();
updateCount();
syncSavedButtons();
initPictureSlideshows();
initExploreControls();
initExploreMap();
initExploreLoadMore();
initAreaFilter();
initCategoryFilterStrip();
initPlaceEnhancements();
function initScrollChrome() {
  const navEl = document.querySelector('.nav');
  const backToTop = document.getElementById('back-to-top');
  const onScroll = () => {
    const y = window.scrollY || document.documentElement.scrollTop;
    if (navEl) navEl.classList.toggle('scrolled', y > 10);
    if (backToTop) backToTop.classList.toggle('visible', y > 560);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (backToTop) backToTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}
initScrollChrome();
initCircuitMap();
initRecentTracker();
initRecentPlacesHome();
renderPersonalisedRow();
const serverRendered = document.body.dataset.serverRendered === 'true';
const currentPath = location.pathname.replace(/\/+$/, '') || '/';

async function hydrateSavedPage() {
  const version = ++routeVersion;
  try {
    const html = await savedPage(location.search.replace(/^\?/, ''));
    if (version !== routeVersion) return;
    stopPictureSlideshows(root);
    root.innerHTML = html;
    renderProfile();
    initSavedMap();
    wireSavedBackup();
    initTripPlanner();
  } catch (error) {
    if (version !== routeVersion) return;
    root.innerHTML = `<div class="error-state"><h1>A small detour.</h1><p role="alert">${esc(error.message)}</p><a class="button" href="/">Back to exploring</a></div>`;
  }
}
if (!serverRendered) {
  window.addEventListener('hashchange', route);
  route();
} else if (currentPath === '/saved') {
  // Favorites live in localStorage, so the server can only render the shell.
  // Hydrate the device-specific collection after the shell loads.
  hydrateSavedPage();
}
