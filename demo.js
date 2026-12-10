/* Takmeel Assist: static demo mode for hosting without the laptop server.
   Loaded before the app's own script. It answers the app's API calls with sample
   replies and fakes the /events WebSocket, so the UI can be tried in any browser.
   Nothing here touches a phone. */
(function () {
  const realFetch = window.fetch.bind(window);
  const sockets = [];
  let pending = null;
  let listenTurn = 0;

  class FakeSocket {
    constructor() {
      this.readyState = 1; sockets.push(this);
      setTimeout(() => this.onopen && this.onopen({}), 50);
    }
    send() {}
    close() {}
  }
  FakeSocket.OPEN = 1;
  window.WebSocket = FakeSocket;
  const emit = (type, detail) => sockets.forEach(s => s.onmessage && s.onmessage({ data: JSON.stringify({ t: Date.now(), type, detail }) }));

  const UR_NAME = { ali: 'علی', ammi: 'امی', abbu: 'ابو', bhai: 'بھائی', beti: 'بیٹی', 'doctor sahab': 'ڈاکٹر صاحب' };
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  const nameOf = t => { const m = t.match(/^\s*(doctor sahab|\w+)\s+ko\b/i); return m ? m[1].toLowerCase() : 'ali' };

  const MEMORY = {
    people: [
      { nick: 'Ali', name: 'Ali', relation: 'Dost' }, { nick: 'Ammi', name: 'Mom Jaan', relation: 'Walida' },
      { nick: 'Abbu', name: 'Abbu', relation: 'Walid' }, { nick: 'Bhai', name: 'Hamza', relation: 'Bhai' },
      { nick: 'Doctor Sahab', name: 'Dr. Aslam', relation: 'Doctor' }, { nick: 'Beti', name: 'Ayesha', relation: 'Beti' },
    ],
    facts: ['Nani ki dawai subah 9 baje'],
  };
  const ago = m => new Date(Date.now() - m * 60000).toISOString();
  const activity = [
    { t: ago(12), said: 'Battery kitni hai?', did: 'Battery 87 percent hai', ok: true, mode: 'fast', intent: 'battery' },
    { t: ago(40), said: 'Ye kya likha hai?', did: 'Scam pakra: BISP inaam wala SMS', ok: true, mode: 'read', intent: 'read_screen' },
    { t: ago(95), said: 'Kal subah 6 baje alarm lagao', did: 'Subah 6 baje ka alarm laga diya', ok: true, mode: 'fast', intent: 'alarm' },
  ];
  const log = (said, r, intent) => activity.unshift({ t: new Date().toISOString(), said, did: r.reply_roman, ok: r.ok !== false, mode: r.mode, intent });

  const base = (intent, mode, ur, roman, extra) => Object.assign({ ok: true, intent, mode, reply_ur: ur, reply_roman: roman, needs_confirm: false, confirm_text_ur: null, risk: null, reason_ur: null, advice_ur: null }, extra || {});

  function understand(text) {
    const t = text.toLowerCase();
    if (/jazz ?cash|easy ?paisa|sada ?pay|naya ?pay|bank|paise bhej|otp|\bpin\b/.test(t))
      return ['blocked', base('blocked', 'blocked', 'معاف کیجیے، آپ کی حفاظت کے لیے میں بینک اور پیسوں والی ایپس نہیں کھولتا', 'Maazrat, aap ki hifazat ke liye main bank aur paison wali apps nahi kholta', { ok: false })];
    if (/kya likha|keh raha|theek hai\?|scam|dhoka|message dekho|sahi hai/.test(t))
      return ['read_screen', base('read_screen', 'read',
        'یہ پیغام کہتا ہے کہ آپ نے بی آئی ایس پی سے پچاس ہزار روپے جیتے ہیں اور اپنا شناختی کارڈ نمبر بھیجیں۔',
        'Ye paigham kehta hai ke aap ne BISP se 50,000 rupay jeete hain aur apna CNIC bhejein.',
        { risk: 'scam', reason_ur: 'بی آئی ایس پی کبھی ایس ایم ایس پر انعام نہیں دیتا، اور شناختی کارڈ نمبر مانگا گیا ہے۔', advice_ur: 'جواب نہ دیں، کوئی نمبر یا او ٹی پی نہ بھیجیں، گھر والوں کو دکھائیں۔' })];
    if (/whatsapp|ko bolo|message bhej|paigham|sms/.test(t)) {
      const n = nameOf(text), ur = UR_NAME[n] || cap(n);
      const msg = (text.match(/\b(?:ke|keh do|bolo)\s+(.+)$/i) || [])[1] || 'main late hoon';
      pending = { kind: 'msg', who: cap(n) };
      return ['whatsapp', base('whatsapp', 'fast', `کیا میں ${ur} کو یہ پیغام بھیج دوں؟ «${msg}»`, `${cap(n)} ko ye paigham bhej doon?`, { needs_confirm: true, confirm_text_ur: `کیا میں ${ur} کو یہ پیغام بھیج دوں؟ «${msg}»` })];
    }
    if (/call|1122|phone karo/.test(t)) {
      const n = /1122|rescue/.test(t) ? 'Rescue 1122' : cap(nameOf(text)), ur = UR_NAME[n.toLowerCase()] || n;
      pending = { kind: 'call', who: n };
      return ['call', base('call', 'fast', `کیا میں ${ur} کو کال کر دوں؟`, `${n} ko call kar doon?`, { needs_confirm: true, confirm_text_ur: `کیا میں ${ur} کو کال کر دوں؟` })];
    }
    if (/alarm|baje/.test(t)) return ['alarm', base('alarm', 'fast', 'صبح 6 بجے کا الارم لگا دیا', 'Subah 6 baje ka alarm laga diya')];
    if (/timer/.test(t)) return ['timer', base('timer', 'fast', 'پانچ منٹ کا ٹائمر لگا دیا', '5 minute ka timer laga diya')];
    if (/youtube|naat|gaana/.test(t)) return ['youtube', base('youtube', 'fast', 'یوٹیوب پر نعت لگا دی', 'YouTube pe naat laga di')];
    if (/battery/.test(t)) return ['battery', base('battery', 'fast', 'بیٹری 87 فیصد ہے', 'Battery 87 percent hai')];
    if (/roshni|brightness/.test(t)) return ['brightness', base('brightness', 'fast', 'روشنی کم کر دی', 'Roshni kam kar di')];
    if (/volume|awaaz/.test(t)) return ['volume', base('volume', 'fast', 'آواز تیز کر دی', 'Awaaz tez kar di')];
    if (/bluetooth|settings|wifi|kholo/.test(t)) return ['agent', base('agent', 'agent', 'بلوٹوتھ کی سیٹنگز کھول دیں', 'Bluetooth ki settings khol di')];
    return ['chat', base('chat', 'chat', 'یہ ڈیمو ہے۔ الارم، کال، واٹس ایپ، یا "یہ کیا لکھا ہے" کہہ کر دیکھیں', 'Ye demo hai. Alarm, call, WhatsApp ya "Ye kya likha hai?" try karein')];
  }

  const wait = ms => new Promise(r => setTimeout(r, ms));
  async function run(text) {
    const [intent, r] = understand(text);
    emit('heard', text); await wait(500);
    emit('intent', intent); await wait(500);
    if (intent === 'agent') {
      emit('think', 'Pehle Settings kholni hai'); await wait(700);
      emit('action', 'open_app(settings)'); await wait(700);
      emit('action', 'tap [3] Connected devices'); await wait(700);
      emit('action', 'tap [1] Bluetooth'); await wait(600);
    }
    if (intent === 'read_screen') { emit('think', 'Screen parh raha hoon'); await wait(900) }
    emit(r.needs_confirm ? 'confirm' : 'done', r.reply_roman);
    log(text, r, intent);
    return Object.assign({ transcript: text }, r);
  }

  const json = o => new Response(JSON.stringify(o), { status: 200, headers: { 'Content-Type': 'application/json' } });
  const LISTEN = ['Kal subah 6 baje alarm lagao', 'Ali ko bolo main late hoon', 'Ye kya likha hai?', 'JazzCash kholo'];

  window.fetch = async function (input, opt) {
    const url = new URL(typeof input === 'string' ? input : input.url, location.href);
    if (url.origin !== location.origin) return realFetch(input, opt);
    const p = url.pathname;
    if (p === '/status') return json({ battery: 87, connected: true, mode: 'online', pending: !!pending });
    if (p === '/activity') return json(activity);
    if (p === '/memory') return json(MEMORY);
    if (p === '/text') { const b = JSON.parse((opt && opt.body) || '{}'); return json(await run(b.text || '')) }
    if (p === '/listen') {
      const text = LISTEN[listenTurn++ % LISTEN.length];
      setTimeout(() => window.toast && window.toast('Demo: sample command'), 400);
      return json(await run(text));
    }
    if (p === '/confirm') {
      const b = JSON.parse((opt && opt.body) || '{}'), was = pending; pending = null;
      await wait(700);
      let r;
      if (!was) r = base('chat', 'chat', 'کوئی کام انتظار میں نہیں', 'Koi kaam intezar mein nahi');
      else if (!b.yes) r = base('confirm', 'fast', 'ٹھیک ہے، نہیں کیا', 'Theek hai, cancel kar diya');
      else r = was.kind === 'call' ? base('call', 'fast', 'کال ملا دی', `${was.who} ko call mila di`) : base('whatsapp', 'fast', 'پیغام بھیج دیا', `${was.who} ko paigham bhej diya`);
      emit('done', r.reply_roman); log(b.yes ? 'Haan' : 'Nahi', r, 'confirm');
      return json(r);
    }
    return realFetch(input, opt);
  };

  addEventListener('load', () => setTimeout(() => window.toast && window.toast('Demo mode: sample replies, no phone connected'), 1600));
})();
