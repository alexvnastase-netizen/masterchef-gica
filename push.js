const VAPID_PUBLIC_KEY =
  'BFtVc0Y13RyjHofhNnxOyRSOq5gRPoGn-GIwMUFix7OiGVHcyBUizqYQg2IL7ALsbEhu4cbnGU2Z-_3SpomdxtQ';

export function initPush(db) {

  function isSupported() {
    return (
      window.isSecureContext &&
      'serviceWorker' in navigator &&
      'PushManager' in window &&
      'Notification' in window
    );
  }

  function isIOS() {
    return (
      /iPad|iPhone|iPod/i.test(navigator.userAgent) ||
      (
        navigator.platform === 'MacIntel' &&
        navigator.maxTouchPoints > 1
      )
    );
  }

  function isStandalone() {
    return (
      window.matchMedia('(display-mode: standalone)').matches ||
      navigator.standalone === true
    );
  }

  function getPlatform() {
    const ua = navigator.userAgent;

    if (isIOS()) return 'ios';
    if (/Android/i.test(ua)) return 'android';
    if (/Windows/i.test(ua)) return 'windows';
    if (/Macintosh|Mac OS X/i.test(ua)) return 'macos';
    if (/Linux/i.test(ua)) return 'linux';

    return 'unknown';
  }

  function getDeviceName() {
    const names = {
      android: 'Telefon Android',
      ios: 'iPhone / iPad',
      windows: 'Calculator Windows',
      macos: 'Calculator Mac',
      linux: 'Calculator Linux',
      unknown: 'Dispozitiv necunoscut'
    };

    return names[getPlatform()];
  }

  function decodeKey(value) {
    const padding = '='.repeat(
      (4 - value.length % 4) % 4
    );

    const base64 = (value + padding)
      .replace(/-/g, '+')
      .replace(/_/g, '/');

    return Uint8Array.from(
      atob(base64),
      c => c.charCodeAt(0)
    );
  }

  function checkSupport() {

    if (isIOS() && !isStandalone()) {
      return {
        supported: false,
        message:
          'Pe iPhone, deschide Masterchef Gică de pe ecranul principal.'
      };
    }

    if (!isSupported()) {
      return {
        supported: false,
        message:
          'Acest browser nu permite notificări Web Push.'
      };
    }

    if (Notification.permission === 'denied') {
      return {
        supported: false,
        message:
          'Notificările sunt blocate. Permite-le din setările dispozitivului.'
      };
    }

    return {
      supported: true,
      message: ''
    };
  }

  async function getRegistration() {

    const registration =
      await navigator.serviceWorker.getRegistration();

    if (!registration || !registration.active) {
      throw new Error(
        'Service Worker nu este încă activ. Reîncarcă aplicația.'
      );
    }

    return registration;
  }

  async function verifyAccount(uid) {

    const {data, error} = await db.auth.getUser();

    if (error || data.user?.id !== uid) {
      throw new Error(
        'Contul autentificat s-a schimbat. Încearcă din nou.'
      );
    }
  }

  async function findDevice(uid, endpoint) {

    const {data, error} = await db
      .from('push_subscriptions')
      .select('id,enabled,device_name,platform')
      .eq('user_id', uid)
      .eq('endpoint', endpoint)
      .maybeSingle();

    if (error) throw error;

    return data;
  }

  async function getStatus(uid) {

    const support = checkSupport();

    if (!support.supported) {
      return {
        ...support,
        active: false
      };
    }

    try {

      const registration = await getRegistration();

      const subscription =
        await registration.pushManager.getSubscription();

      if (!subscription) {
        return {
          supported: true,
          active: false,
          message:
            'Notificările nu sunt activate pe acest dispozitiv.'
        };
      }

      const device = await findDevice(
        uid,
        subscription.endpoint
      );

      return {
        supported: true,
        active: Boolean(
          device?.enabled &&
          Notification.permission === 'granted'
        ),
        deviceName: device?.device_name || getDeviceName(),
        message: device?.enabled
          ? 'Dispozitiv înregistrat.'
          : 'Dispozitivul nu este înregistrat pentru acest cont.'
      };

    } catch (error) {

      return {
        supported: true,
        active: false,
        message:
          'Starea notificărilor nu a putut fi verificată.'
      };
    }
  }

  async function enable(uid) {

    if (!uid) {
      throw new Error('Autentifică-te mai întâi.');
    }

    const support = checkSupport();

    if (!support.supported) {
      throw new Error(support.message);
    }

    // Cererea trebuie inițiată direct
    // de apăsarea butonului de activare.

    const permission =
      Notification.permission === 'granted'
        ? 'granted'
        : await Notification.requestPermission();

    if (permission !== 'granted') {
      throw new Error(
        'Permisiunea pentru notificări nu a fost acordată.'
      );
    }

    await verifyAccount(uid);

    const registration = await getRegistration();

    let subscription =
      await registration.pushManager.getSubscription();

    if (subscription) {

      const existing = await findDevice(
        uid,
        subscription.endpoint
      );

      if (!existing) {

        // Nu reutilizăm automat un abonament
        // care ar putea aparține altui cont.

        const removed = await subscription.unsubscribe();

        if (!removed) {
          throw new Error(
            'Abonamentul anterior nu a putut fi eliminat.'
          );
        }

        subscription = null;
      }
    }

    if (!subscription) {

      subscription =
        await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey:
            decodeKey(VAPID_PUBLIC_KEY)
        });
    }

    const json = subscription.toJSON();

    if (
      !json.endpoint ||
      !json.keys?.p256dh ||
      !json.keys?.auth
    ) {
      throw new Error(
        'Abonamentul Push este incomplet.'
      );
    }

    await verifyAccount(uid);

    const deviceData = {
      p256dh: json.keys.p256dh,
      auth_key: json.keys.auth,
      device_name: getDeviceName(),
      platform: getPlatform(),
      enabled: true
    };

    const existing = await findDevice(
      uid,
      json.endpoint
    );

    let result;

    if (existing) {

      result = await db
        .from('push_subscriptions')
        .update({
          ...deviceData,
          updated_at: new Date().toISOString()
        })
        .eq('id', existing.id)
        .eq('user_id', uid)
        .select('id')
        .single();

    } else {

      result = await db
        .from('push_subscriptions')
        .insert({
          user_id: uid,
          endpoint: json.endpoint,
          ...deviceData
        })
        .select('id')
        .single();
    }

    if (result.error) {
      throw result.error;
    }

    await verifyAccount(uid);

    const {error} = await db
      .from('notification_preferences')
      .update({
        push_enabled: true
      })
      .eq('user_id', uid)
      .select('user_id')
      .single();

    if (error) throw error;

    return {
      active: true,
      deviceName: getDeviceName(),
      message:
        'Notificările Push au fost activate.'
    };
  }

  async function disable(uid) {

    if (!uid) {
      throw new Error('Autentifică-te mai întâi.');
    }

    await verifyAccount(uid);

    if (!('serviceWorker' in navigator)) {
      throw new Error(
        'Service Worker nu este disponibil.'
      );
    }

    const registration = await getRegistration();

    const subscription =
      await registration.pushManager.getSubscription();

    if (subscription) {

      const device = await findDevice(
        uid,
        subscription.endpoint
      );

      if (device) {

        const {error} = await db
          .from('push_subscriptions')
          .update({
            enabled: false,
            updated_at: new Date().toISOString()
          })
          .eq('id', device.id)
          .eq('user_id', uid)
          .select('id')
          .single();

        if (error) throw error;

        const removed = await subscription.unsubscribe();

        if (!removed) {
          throw new Error(
            'Dispozitivul a fost dezactivat în baza de date, dar dezabonarea locală nu a reușit.'
          );
        }

        const {error: deleteError} = await db
          .from('push_subscriptions')
          .delete()
          .eq('id', device.id)
          .eq('user_id', uid);

        if (deleteError) throw deleteError;
      }
    }

    const {count, error: countError} = await db
      .from('push_subscriptions')
      .select('id', {
        count: 'exact',
        head: true
      })
      .eq('user_id', uid)
      .eq('enabled', true);

    if (countError) throw countError;

    const {error} = await db
      .from('notification_preferences')
      .update({
        push_enabled: (count || 0) > 0
      })
      .eq('user_id', uid)
      .select('user_id')
      .single();

    if (error) throw error;

    return {
      active: false,
      message:
        'Notificările au fost dezactivate pe acest dispozitiv.'
    };
  }

  async function listDevices(uid) {

    await verifyAccount(uid);

    const {data, error} = await db
      .from('push_subscriptions')
      .select(`
        id,
        device_name,
        platform,
        enabled,
        created_at,
        last_success_at
      `)
      .eq('user_id', uid)
      .order('created_at', {
        ascending: false
      });

    if (error) throw error;

    return data || [];
  }

  return {
    isSupported,
    checkSupport,
    getStatus,
    getPlatform,
    getDeviceName,
    enable,
    disable,
    listDevices
  };
}
