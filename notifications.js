import {initPush} from './push.js';

export function initNotifications(db) {

  const pushEngine = initPush(db);

  let pushStatus = null;
  const $ = id => document.getElementById(id);

  const esc = value => String(value ?? '').replace(
    /[&<>"']/g,
    c => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;'
    }[c])
  );

  let account = null;
  let notifications = [];
  let preferences = null;
  let generation = 0;
  let busy = false;
  let opened = false;
  let currentMode = 'list';
  let errorMessage = '';

  const types = {
    weekly_menu: '📅',
    shopping_list: '🛒',
    daily_dinner: '🍽️',
    menu_changed: '🔄',
    grandmother_reminder: '👵',
    inventory_expiry: '🧊',
    missing_image: '📷',
    system: '🔔'
  };

  const settings = [
    ['in_app_enabled', 'Notificări în aplicație'],
    ['weekly_menu', 'Meniul săptămânal'],
    ['shopping_list', 'Lista de cumpărături'],
    ['daily_dinner', 'Cina zilei'],
    ['menu_changed', 'Modificări ale meniului'],
    ['grandmother_reminder', 'Alerte pentru bunica'],
    ['inventory_expiry', 'Alerte inventar'],
    ['missing_image', 'Fotografii culinare lipsă']
  ];

  const style = document.createElement('style');

  style.textContent = `
    .mc-bell {
      position: relative;
      background: #e7eddf;
      color: #36553a;
      padding: 10px;
      min-width: 44px;
      font-size: 22px;
      flex-shrink: 0;
    }

    .mc-bell-count {
      position: absolute;
      top: -5px;
      right: -5px;
      min-width: 20px;
      height: 20px;
      padding: 2px 5px;
      background: #b63838;
      color: white;
      font-size: 11px;
      border-radius: 20px;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .mc-notification-overlay {
      position: fixed;
      inset: 0;
      background: rgba(0,0,0,.35);
      z-index: 1000;
      display: flex;
      justify-content: center;
      align-items: flex-start;
      padding: 16px;
      overflow: auto;
    }

    .mc-notification-panel {
      background: #faf7f0;
      width: 100%;
      max-width: 650px;
      border-radius: 20px;
      padding: 16px;
      margin: 20px auto;
      box-shadow: 0 10px 40px rgba(0,0,0,.15);
    }

    .mc-notification-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 18px;
    }

    .mc-notification-header h2 {
      margin: 0;
    }

    .mc-notification-tools {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 16px;
    }

    .mc-notification-tools button {
      font-size: 12px;
      flex: 1;
    }

    .mc-notification-item {
      background: white;
      border: 1px solid #e5e7df;
      border-radius: 14px;
      padding: 15px;
      margin: 10px 0;
    }

    .mc-notification-item.unread {
      background: #e7eddf;
      border-left: 4px solid #36553a;
    }

    .mc-notification-item p {
      margin: 8px 0;
      font-size: 14px;
      overflow-wrap: anywhere;
    }

    .mc-notification-item small {
      display: block;
      margin: 8px 0;
    }

    .mc-notification-item button {
      font-size: 12px;
      padding: 8px 12px;
    }

    .mc-notification-row {
      display: flex;
      gap: 12px;
      align-items: flex-start;
    }

    .mc-notification-icon {
      font-size: 25px;
      flex-shrink: 0;
    }

    .mc-notification-body {
      flex: 1;
      min-width: 0;
    }

    .mc-notification-setting {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 14px 0;
      border-bottom: 1px solid #e5e7df;
      gap: 12px;
    }

    .mc-notification-setting input {
      width: 22px;
      height: 22px;
      accent-color: #36553a;
      flex-shrink: 0;
    }

    .mc-notification-error {
      background: #fff0df;
      color: #86451d;
      border-radius: 10px;
      padding: 12px;
      margin: 12px 0;
      font-size: 14px;
    }

    @media(max-width: 600px) {
      header .brand {
        flex: 1;
        min-width: 0;
      }

      header .brand h1 {
        font-size: 17px;
      }

      header .brand small {
        font-size: 10px;
      }

      header .logo {
        font-size: 23px;
        padding: 8px;
      }

      header {
        gap: 7px;
      }

      #logout {
        padding: 10px;
        font-size: 12px;
      }

      .mc-notification-overlay {
        padding: 8px;
      }

      .mc-notification-panel {
        margin: 8px auto;
      }
    }
  `;

  document.head.appendChild(style);

  const bell = document.createElement('button');

  bell.id = 'mc-notification-bell';
  bell.className = 'mc-bell hidden';
  bell.type = 'button';
  bell.setAttribute('aria-label', 'Notificări');

  bell.innerHTML = `
    🔔
    <span
      id="mc-notification-count"
      class="mc-bell-count hidden"
    >0</span>
  `;

  $('logout').before(bell);

  const overlay = document.createElement('div');

  overlay.id = 'mc-notification-overlay';
  overlay.className = 'mc-notification-overlay hidden';

  overlay.innerHTML = `
    <section
      class="mc-notification-panel"
      role="dialog"
      aria-modal="true"
      aria-label="Centrul de notificări"
    >
      <div class="mc-notification-header">
        <h2>🔔 Notificări</h2>

        <button
          class="secondary"
          data-mc-action="close"
          aria-label="Închide"
        >✕</button>
      </div>

      <div id="mc-notification-content"></div>
    </section>
  `;

  document.body.appendChild(overlay);

  function updateBadge() {
    const count = notifications.filter(
      n => !n.is_read
    ).length;

    const badge = $('mc-notification-count');

    badge.textContent = count > 99 ? '99+' : count;

    badge.classList.toggle(
      'hidden',
      count === 0
    );

    bell.setAttribute(
      'aria-label',
      count
        ? `Notificări: ${count} necitite`
        : 'Notificări'
    );
  }

  function reset() {
    pushStatus = null;
    generation++;
    notifications = [];
    preferences = null;
    errorMessage = '';
    busy = false;
    close();
    updateBadge();
  }

    function close() {
    opened = false;
    currentMode = 'list';
    overlay.classList.add('hidden');
    $('mc-notification-content').replaceChildren();
  }

  function dateLabel(value) {
    if (!value) return '';

    return new Date(value).toLocaleString(
      'ro-RO',
      {
        day: 'numeric',
        month: 'long',
        hour: '2-digit',
        minute: '2-digit',
        timeZone: 'Europe/Bucharest'
      }
    );
  }

  function showError(message) {
    errorMessage = message;
  }

    function render(mode = currentMode) {
    if (!opened || !account) return;

    currentMode = mode;

    const content = $('mc-notification-content');

    const errorHtml = errorMessage
      ? `<div class="mc-notification-error">
          ${esc(errorMessage)}
        </div>`
      : '';

    if (mode === 'settings') {
      content.innerHTML = `
        <button
          class="secondary back"
          data-mc-action="list"
        >‹ Înapoi la notificări</button>

        <h2>Preferințele mele</h2>

        ${errorHtml}

        <p class="muted">
          Aceste setări sunt individuale.
          Nu modifică preferințele celorlalți
          membri ai familiei.
        </p>

        ${preferences ? `
          <div class="card">

            ${settings.map(([key, label]) => `
              <label class="mc-notification-setting">
                <span>${esc(label)}</span>

                <input
                  type="checkbox"
                  data-mc-setting="${esc(key)}"
                  ${preferences[key] ? 'checked' : ''}
                  ${busy ? 'disabled' : ''}
                >
              </label>
            `).join('')}

          </div>
        ` : `
          <p class="muted">
            Preferințele nu sunt disponibile.
          </p>
        `}

        <div class="card">

                   <h3>📱 Notificări Push</h3>

          <p class="muted">
            Configurează notificările pentru acest
            telefon sau calculator.
          </p>

          <div class="notice">

            <strong>
              ${esc(pushEngine.getDeviceName())}
            </strong>

            <p>
              ${esc(
                pushStatus?.message ||
                'Se verifică starea dispozitivului...'
              )}
            </p>

            ${pushStatus?.active ? `
              <strong class="green">
                ✓ Notificări activate
              </strong>
            ` : ''}

          </div>

          ${pushStatus?.supported ? `

            <button
              class="full ${pushStatus.active ? 'secondary' : ''}"
              data-mc-action="${pushStatus.active ? 'push-disable' : 'push-enable'}"
              ${busy || !preferences ? 'disabled' : ''}
            >
              ${busy
                ? 'Se procesează...'
                : pushStatus.active
                  ? 'Dezactivează notificările pe acest dispozitiv'
                  : 'Activează notificările pe acest dispozitiv'
              }
            </button>

          ` : ''}

          <p class="muted" style="font-size:12px">
            Setarea este individuală pentru fiecare
            dispozitiv. Expedierea automată va fi
            disponibilă după configurarea serviciului Push.
          </p>

          <button
            class="secondary full"
            data-mc-action="push-refresh"
            ${busy ? 'disabled' : ''}
          >
            Actualizează starea dispozitivului
          </button>

          <h3 style="margin-top:20px">
            ✉️ Notificări prin e-mail
          </h3>

          <p class="muted">
            Sistemul de livrare nu este încă activ.
          </p>

          <label class="mc-notification-setting">
            <span>Activează e-mail</span>
            <input type="checkbox" disabled>
          </label>

        </div>
      `;

      return;
    }

    const unread = notifications.filter(
      n => !n.is_read
    ).length;

    content.innerHTML = `
      ${errorHtml}

      <div class="mc-notification-tools">

        <button
          class="secondary"
          data-mc-action="refresh"
          ${busy ? 'disabled' : ''}
        >Actualizează</button>

        <button
          class="secondary"
          data-mc-action="read-all"
          ${busy || !unread ? 'disabled' : ''}
        >Toate citite</button>

        <button
          class="secondary"
          data-mc-action="settings"
          ${busy ? 'disabled' : ''}
        >⚙️ Setări</button>

      </div>

      <p class="muted">
        ${unread} notificări necitite
      </p>

      ${notifications.length
        ? notifications.map(n => `
          <article
            class="mc-notification-item
              ${n.is_read ? '' : 'unread'}"
          >

            <div class="mc-notification-row">

              <div class="mc-notification-icon">
                ${types[n.notification_type] || '🔔'}
              </div>

              <div class="mc-notification-body">

                <strong>${esc(n.title)}</strong>

                <p>${esc(n.message)}</p>

                <small>
                  ${esc(dateLabel(n.created_at))}
                  · ${n.is_read ? 'Citită' : 'Nouă'}
                </small>

                <div class="actions">

                  ${!n.is_read ? `
                    <button
                      class="secondary"
                      data-mc-action="read"
                      data-mc-id="${esc(n.id)}"
                      ${busy ? 'disabled' : ''}
                    >
                      Marchează ca citită
                    </button>
                  ` : ''}

                  <button
                    data-mc-action="open"
                    data-mc-id="${esc(n.id)}"
                    ${busy ? 'disabled' : ''}
                  >
                    Deschide
                  </button>

                </div>

              </div>
            </div>

          </article>
        `).join('')
        : `
          <div class="empty">

            <div style="font-size:42px">
              🔔
            </div>

            <h3>Nu ai notificări</h3>

            <p>
              Aici vor apărea mesajele
              Masterchef Gică.
            </p>

          </div>
        `
      }
    `;
  }

  async function refresh() {
    if (!account || busy) return;

    const uid = account.id;
    const currentGeneration = generation;

    busy = true;
    errorMessage = '';

    try {
      const [n, p] = await Promise.all([

        db.from('notifications')
          .select('*')
          .eq('user_id', uid)
          .order('created_at', {
            ascending: false
          })
          .limit(100),

        db.from('notification_preferences')
          .select('*')
          .eq('user_id', uid)
          .maybeSingle()

      ]);

      if (
        generation !== currentGeneration ||
        account?.id !== uid
      ) return;

      if (n.error || p.error) {
        throw n.error || p.error;
      }

      notifications = n.data || [];
      preferences = p.data || null;

      updateBadge();

    } catch (error) {

      if (generation === currentGeneration) {
        showError(
          'Notificările nu au putut fi încărcate.'
        );

        console.warn(
          'Masterchef notifications:',
          error.message
        );
      }

    } finally {

      if (generation === currentGeneration) {
        busy = false;
        render();
      }

    }
  }

  async function markRead(id = null) {
    if (!account || busy) return false;

    const uid = account.id;
    const currentGeneration = generation;

    busy = true;
    errorMessage = '';

    try {
      let query = db
        .from('notifications')
        .update({
          is_read: true
        })
        .eq('user_id', uid)
        .eq('is_read', false);

      if (id) {
        query = query.eq('id', id);
      }

      const {error} = await query;

      if (error) throw error;

      if (
        generation !== currentGeneration ||
        account?.id !== uid
      ) return false;

      notifications = notifications.map(n => (
        !id || n.id === id
          ? {...n, is_read: true}
          : n
      ));

      updateBadge();

      return true;

    } catch (error) {

      if (generation === currentGeneration) {
        showError(
          'Notificarea nu a putut fi actualizată.'
        );
      }

      return false;

    } finally {

      if (generation === currentGeneration) {
        busy = false;
        render();
      }

    }
  }
  async function refreshPushStatus() {

    if (!account || busy) return;

    const uid = account.id;
    const currentGeneration = generation;

    busy = true;
    pushStatus = null;
    errorMessage = '';

    render('settings');

    try {

      const status = await pushEngine.getStatus(uid);

      if (
        generation !== currentGeneration ||
        account?.id !== uid
      ) return;

      pushStatus = status;

    } catch (error) {

      if (generation === currentGeneration) {

        pushStatus = null;

        showError(
          'Starea notificărilor Push nu a putut fi verificată.'
        );

      }

    } finally {

      if (generation === currentGeneration) {

        busy = false;
        render('settings');

      }

    }

  }


  async function changePushStatus(enable) {

    if (!account || busy || !preferences) return;

    const uid = account.id;
    const currentGeneration = generation;

    const logoutButton = $('logout');
    const previousLogoutState = logoutButton?.disabled;

    busy = true;
    errorMessage = '';

    if (logoutButton) {
      logoutButton.disabled = true;
    }

    render('settings');

    try {

      if (enable) {

        await pushEngine.enable(uid);

      } else {

        await pushEngine.disable(uid);

      }

    } catch (error) {

      if (generation === currentGeneration) {

        showError(
          enable
            ? 'Activarea Push nu a putut fi finalizată. Verifică permisiunile dispozitivului.'
            : 'Dezactivarea Push nu a putut fi finalizată.'
        );

      }

    } finally {

      if (
        generation === currentGeneration &&
        account?.id === uid
      ) {

        try {

          const [status, result] = await Promise.all([

            pushEngine.getStatus(uid),

            db.from('notification_preferences')
              .select('*')
              .eq('user_id', uid)
              .maybeSingle()

          ]);

          if (
            generation === currentGeneration &&
            account?.id === uid
          ) {

            pushStatus = status;

            if (!result.error) {
              preferences = result.data || null;
            } else {
              showError(
                'Preferințele nu au putut fi actualizate.'
              );
            }

          }

        } catch (error) {

          if (generation === currentGeneration) {

            pushStatus = null;

            showError(
              'Starea finală nu a putut fi verificată.'
            );

          }

        } finally {

          if (generation === currentGeneration) {

            busy = false;
            render('settings');

          }

        }

      }

      if (logoutButton) {
        logoutButton.disabled = Boolean(previousLogoutState);
      }

    }

  }
  async function saveSetting(key, value) {
    if (!account || !preferences || busy) return;

    if (!settings.some(s => s[0] === key)) return;

    const uid = account.id;
    const currentGeneration = generation;

    busy = true;
    errorMessage = '';

    render('settings');

    try {
      const {data, error} = await db
        .from('notification_preferences')
        .update({
          [key]: value
        })
        .eq('user_id', uid)
        .select()
        .single();

      if (error) throw error;

      if (
        generation !== currentGeneration ||
        account?.id !== uid
      ) return;

      preferences = data;

    } catch (error) {

      if (generation === currentGeneration) {
        showError(
          'Preferința nu a putut fi salvată.'
        );
      }

    } finally {

      if (generation === currentGeneration) {
        busy = false;
        render('settings');
      }

    }
  }

  
  async function open() {

    if (!account) return false;

    opened = true;
    currentMode = 'list';

    overlay.classList.remove('hidden');

    render('list');

    await refresh();

    return true;

  }

  bell.addEventListener('click', () => {
    open();
  });


  overlay.addEventListener('click', async event => {
    if (event.target === overlay) {
      close();
      return;
    }

    const button = event.target.closest(
      '[data-mc-action]'
    );

    if (!button) return;

    const action = button.dataset.mcAction;
    const id = button.dataset.mcId;

    if (action === 'close') {
      close();
      return;
    }

    if (busy) return;

    if (action === 'refresh') {
      await refresh();
    }

    else if (action === 'read-all') {
      await markRead();
    }

    else if (action === 'read') {
      await markRead(id);
    }

        else if (action === 'settings') {

      errorMessage = '';

      await refreshPushStatus();

    }

    else if (action === 'push-enable') {

      await changePushStatus(true);

    }

    else if (action === 'push-disable') {

      await changePushStatus(false);

    }

    else if (action === 'push-refresh') {

      await refreshPushStatus();

    }

      else if (action === 'list') {
      errorMessage = '';
      render('list');
    }

    else if (action === 'open') {
      const notification = notifications.find(
        n => n.id === id
      );

      if (!notification) return;

      const uid = account.id;
      const currentGeneration = generation;

      if (!notification.is_read) {
        const success = await markRead(id);

        if (!success) return;
      }

      if (
        generation !== currentGeneration ||
        account?.id !== uid
      ) return;

      const allowed = [
        'home',
        'menu',
        'shopping',
        'profile',
        'inventory',
        'preferences'
      ];

      const target = allowed.includes(
        notification.target_page
      )
        ? notification.target_page
        : 'home';

      close();

      const navigation = document.querySelector(
        `nav button[data-page="${target}"]`
      );

      if (navigation) {
        navigation.click();
      } else {
        document.querySelector(
          'nav button[data-page="home"]'
        )?.click();
      }
    }
  });

  overlay.addEventListener('change', async event => {
    const input = event.target;

    if (!input.dataset.mcSetting) return;

    await saveSetting(
      input.dataset.mcSetting,
      input.checked
    );
  });

  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && opened) {
      close();
    }
  });

  async function setAccount(nextAccount) {
    if (account?.id === nextAccount?.id) return;

    reset();

    account = nextAccount || null;

    bell.classList.toggle(
      'hidden',
      !account
    );

    if (account) {
      await refresh();
    }
  }

  
  // SMART NOTIFICATION REFRESH

  function syncNotifications() {

    if (!account || busy) return;

    if (!navigator.onLine) return;

    if (document.visibilityState !== 'visible') {
      return;
    }

    if (opened && currentMode === 'settings') {
      return;
    }

    refresh();

  }


  // Sincronizare la revenirea in aplicatie

  document.addEventListener(
    'visibilitychange',
    () => {

      if (document.visibilityState === 'visible') {
        syncNotifications();
      }

    }
  );


  // Sincronizare la revenirea in fereastra

  window.addEventListener(
    'focus',
    syncNotifications
  );


  // Sincronizare dupa reconectarea la internet

  window.addEventListener(
    'online',
    syncNotifications
  );


  // Sincronizare la restaurarea paginii

  window.addEventListener(
    'pageshow',
    syncNotifications
  );


  // Verificare automata la fiecare 30 secunde

  setInterval(
    syncNotifications,
    30000
  );


  // API public Notification Center

  return {

    setAccount,

    refresh,

    open,

    close

  };

}
