(() => {
  const root = document.documentElement;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const nav = document.getElementById('nav');
  let lenis = null;

  // Formspree endpoint shared by the assessment, partner and booking forms.
  const FORMSPREE_ENDPOINT = 'https://formspree.io/f/mbgdapyj';
  // reCAPTCHA v3 (public site key). Skipped on localhost, which it rejects.
  const RECAPTCHA_SITE_KEY = '6LcA--stAAAAAOlO7rUGPXRGFtpC5zwwVLiCXly5';
  const isLocalDev = /^(localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)$/.test(location.hostname);
  let recaptchaPromise = null;

  const STORE_KEY = 'ls-assessment';
  const readAnswers = () => {
    try { return JSON.parse(sessionStorage.getItem(STORE_KEY)) || {}; } catch (e) { return {}; }
  };
  const saveAnswers = (data) => {
    try { sessionStorage.setItem(STORE_KEY, JSON.stringify({ ...readAnswers(), ...data })); } catch (e) { /* private mode */ }
  };

  // Your kit: one template, filled per sector (defined before the init calls use it).
  const KIT = {
    law: {
      who: 'law firms',
      proof: 'Proof for law firms: practice-area pages, lawyer bios, and articles or case summaries you are allowed to share',
      rows: [['A clear page for each practice area', 'Relying on referrals as they slow down'], ['Lawyer bios that show who does what', 'Looking like the firm down the street'], ['Articles that answer the questions clients search', "A website that hasn't changed in years"]],
    },
    consultants: {
      who: 'consulting firms',
      proof: 'Proof for consultants: client stories, a clear offer page, and articles that show your method',
      rows: [["A clear statement of what they're known for", 'A reputation that travels only by word of mouth'], ['Articles built from what they know', "Nobody knowing what you're actually known for"], ['Client stories buyers can find', 'Being too busy delivering to market yourself']],
    },
    npo: {
      who: 'community organizations',
      lose: 'donors and partners',
      proof: 'Proof for NPOs: impact stories, yearly results in plain words, and partner logos you have permission to show',
      rows: [['One clear story of their impact', "Impact donors and partners can't see"], ['The same voice in English and French', 'Nobody on staff running marketing'], ['Pages donors and partners can find', 'Rewriting the story for every report']],
    },
    engineering: {
      who: 'engineering firms',
      proof: 'Proof for engineering firms: project pages with photos, scope and outcomes you can share',
      rows: [['Finished projects shown as proof', "Clients choosing the name they've heard of"], ['Articles on the problems they solve', 'Best work sitting in a drawer'], ['A name buyers have heard of', "Competitors publishing while you don't"]],
    },
    financial: {
      who: 'financial advisory firms',
      proof: "Proof for financial advisors: advisor bios with designations, and content checked against what you're allowed to say",
      rows: [['Advice prospects find before they compare fees', 'Referrals that start strong, then stop'], ['Bios that build trust', 'Being compared on fees alone'], ['Content that stays within the rules', "Not knowing what you're allowed to say online"]],
    },
    accounting: {
      who: 'accounting practices',
      proof: 'Proof for accounting practices: service pages by client type, and the guides clients look for',
      rows: [['Marketing that keeps running through busy season', 'Busy season eating the marketing'], ['Service pages for each type of client', 'New clients from referrals only'], ['Guides clients search for', "A site that looks like everyone else's"]],
    },
    mep: {
      who: 'MEP home services firms',
      proof: 'Proof for MEP home services: before-and-after job photos, service areas, licences and reviews',
      rows: [['Their best jobs shown where owners search', 'Customers picking whoever shows up first on Google'], ['A strong Google Business Profile', 'Great jobs with no photos online'], ['Fast follow-up on every lead', 'Leads going cold before the call back']],
    },
    other: {
      who: 'firms like yours',
      proof: 'Proof: case stories, testimonials and examples of the work you do best',
      rows: [["A clear statement of what they're known for", 'Relying on referrals alone'], ['Articles that answer the questions buyers search', "A website buyers can't tell apart from competitors'"], ['Fast follow-up on every enquiry', 'Leads that go cold before anyone calls back']],
    },
  };

  initMenu();
  initMotion();
  initCost();
  initPriceSwitch();
  initForms();
  initAssessment();
  initKit();
  initBook();
  initQuestionnaire();
  initProofCounters();

  // ---------- Smooth scroll and reveals (GSAP + Lenis, as on the current site) ----------
  const hasGsap = window.gsap && window.ScrollTrigger;
  if (!hasGsap || reducedMotion) {
    root.classList.remove('js');
    trackNav();
    initAnchors();
    initStatCounters(false);
    return;
  }

  gsap.registerPlugin(ScrollTrigger);
  if (window.Lenis) {
    lenis = new Lenis({ lerp: 0.09, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add((time) => lenis.raf(time * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  trackNav();
  initAnchors();

  ScrollTrigger.batch('.reveal', {
    start: 'top 90%',
    once: true,
    onEnter: (els) => gsap.to(els, {
      opacity: 1,
      y: 0,
      duration: 1.1,
      ease: 'power3.out',
      stagger: 0.08,
      overwrite: true,
    }),
  });
  // Anything already above the fold when the page opens (e.g. after a reload).
  ScrollTrigger.refresh();
  initStatCounters(true);

  // ---------- Navigation ----------
  function trackNav() {
    if (!nav) return;
    const update = (y) => nav.classList.toggle('is-scrolled', y > 21);
    if (lenis) lenis.on('scroll', (e) => update(e.scroll));
    else window.addEventListener('scroll', () => update(window.scrollY), { passive: true });
    update(window.scrollY);
  }

  function initMenu() {
    const btn = document.getElementById('menu-btn');
    const panel = document.getElementById('menu');
    if (!btn || !panel || !nav) return;
    const setOpen = (open) => {
      btn.setAttribute('aria-expanded', String(open));
      btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      nav.classList.toggle('is-open', open);
      if (open) {
        panel.hidden = false;
        requestAnimationFrame(() => panel.classList.add('is-open'));
      } else {
        panel.classList.remove('is-open');
        setTimeout(() => { if (!panel.classList.contains('is-open')) panel.hidden = true; }, 300);
      }
    };
    btn.addEventListener('click', () => setOpen(btn.getAttribute('aria-expanded') !== 'true'));
    panel.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && btn.getAttribute('aria-expanded') === 'true') { setOpen(false); btn.focus(); }
    });
    document.addEventListener('click', (e) => {
      if (btn.getAttribute('aria-expanded') === 'true' && !nav.contains(e.target)) setOpen(false);
    });
  }

  // In-page links glide with Lenis and land below the fixed nav.
  function initAnchors() {
    document.addEventListener('click', (e) => {
      const a = e.target.closest('a[href^="#"]');
      if (!a || a.getAttribute('href').length < 2) return;
      const target = document.querySelector(a.getAttribute('href'));
      if (!target) return;
      e.preventDefault();
      scrollToEl(target);
    });
  }

  function scrollToEl(el) {
    if (lenis) lenis.scrollTo(el, { offset: -89 });
    else window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 89, behavior: reducedMotion ? 'auto' : 'smooth' });
  }

  // ---------- Looping animations only run while on screen ----------
  function initMotion() {
    const els = [...document.querySelectorAll('[data-motion]')];
    if (!els.length) return;
    if (!('IntersectionObserver' in window)) { els.forEach((el) => el.classList.add('is-playing')); return; }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => entry.target.classList.toggle('is-playing', entry.isIntersecting));
    }, { rootMargin: '0px 0px -10% 0px' });
    els.forEach((el) => io.observe(el));
  }

  // ---------- Home: cost bars grow in when they come into view ----------
  function initCost() {
    const box = document.querySelector('.cost');
    if (!box) return;
    if ('IntersectionObserver' in window && !reducedMotion) {
      const io = new IntersectionObserver(([entry]) => {
        if (entry.isIntersecting) { box.classList.add('is-in'); io.disconnect(); }
      }, { threshold: 0.35 });
      io.observe(box);
    } else {
      box.classList.add('is-in');
    }
  }

  // ---------- Pricing: list / founding switch ----------
  function initPriceSwitch() {
    const box = document.querySelector('[data-price-switch]');
    if (!box) return;
    const buttons = [...box.querySelectorAll('[data-show]')];
    const show = (which) => {
      buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.show === which)));
      box.querySelectorAll('[data-col]').forEach((cell) => cell.classList.toggle('is-hidden', cell.dataset.col !== which));
    };
    buttons.forEach((b) => b.addEventListener('click', () => show(b.dataset.show)));
    show('founding');
  }

  // ---------- Counting numbers ----------
  function countTo(el, to, duration, suffix = '%') {
    if (reducedMotion) { el.textContent = to + suffix; return; }
    const start = performance.now();
    const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      el.textContent = Math.round(to * ease(t)) + suffix;
      if (t < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  // Home proof strip: count up once when it scrolls in.
  function initStatCounters(animate) {
    const nums = [...document.querySelectorAll('.stat__num[data-count]')];
    if (!nums.length || !animate || !('IntersectionObserver' in window)) return;
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        countTo(entry.target, Number(entry.target.dataset.count), 1600);
        io.unobserve(entry.target);
      });
    }, { threshold: 0.6 });
    nums.forEach((n) => io.observe(n));
  }

  // Animations page: the ring numbers count in step with each loop of the rings.
  function initProofCounters() {
    document.querySelectorAll('.a3-arc').forEach((arc) => {
      const num = arc.parentNode.querySelector('.a3-num');
      if (!num) return;
      const to = Number(num.dataset.count);
      const run = () => {
        num.textContent = '0%';
        setTimeout(() => countTo(num, to, 3800), 480);
      };
      arc.addEventListener('animationstart', run);
      arc.addEventListener('animationiteration', run);
    });
  }

  // ---------- Forms (Formspree + reCAPTCHA v3) ----------
  function loadRecaptcha() {
    if (window.grecaptcha && window.grecaptcha.execute) {
      return new Promise((resolve) => window.grecaptcha.ready(() => resolve(window.grecaptcha)));
    }
    if (!recaptchaPromise) {
      recaptchaPromise = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'https://www.google.com/recaptcha/api.js?render=' + RECAPTCHA_SITE_KEY;
        script.async = true;
        script.onload = () => (window.grecaptcha
          ? window.grecaptcha.ready(() => resolve(window.grecaptcha))
          : reject(new Error('reCAPTCHA unavailable')));
        script.onerror = () => reject(new Error('reCAPTCHA failed to load'));
        document.head.appendChild(script);
      });
    }
    return recaptchaPromise;
  }

  function recaptchaToken() {
    if (isLocalDev || !RECAPTCHA_SITE_KEY) return Promise.resolve(null);
    return loadRecaptcha().then((gre) => gre.execute(RECAPTCHA_SITE_KEY, { action: 'submit' }));
  }

  function postToFormspree(form, endpoint) {
    return recaptchaToken()
      .catch(() => null)
      .then((token) => {
        const data = new FormData(form);
        if (token) data.append('g-recaptcha-response', token);
        return fetch(endpoint || form.getAttribute('action') || FORMSPREE_ENDPOINT, {
          method: 'POST',
          body: data,
          headers: { Accept: 'application/json' },
        });
      })
      .then((res) => {
        if (res.ok) return;
        return res.json().catch(() => ({})).then((data) => {
          const msg = data && data.errors && data.errors[0] && data.errors[0].message;
          throw new Error(msg || 'Something went wrong. Please try again.');
        });
      });
  }

  const showStatus = (el, msg, isError) => {
    if (!el) return;
    el.textContent = msg;
    el.classList.toggle('is-error', !!isError);
    el.hidden = false;
  };

  // Partner and booking forms.
  function initForms() {
    document.querySelectorAll('form[data-form]').forEach((form) => {
      const button = form.querySelector('[type="submit"]');
      const status = form.querySelector('.form-status');
      const label = button ? button.textContent : '';
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        if (!form.reportValidity()) return;
        if (button) { button.disabled = true; button.textContent = 'Sending…'; }
        if (status) status.hidden = true;
        postToFormspree(form)
          .then(() => {
            if (form.hasAttribute('data-book-form')) { showBooked(form); return; }
            form.reset();
            showStatus(status, "Thanks. We'll be in touch soon.");
          })
          .catch((err) => showStatus(status, err.message || 'Something went wrong. Please try again.', true))
          .finally(() => { if (button) { button.disabled = false; button.textContent = label; } });
      });
    });
  }

  // ---------- The assessment ----------
  function initAssessment() {
    const form = document.getElementById('assessment');
    if (!form) return;
    const intro = document.querySelector('[data-quiz-intro]');
    const start = document.querySelector('[data-quiz-start]');
    const screens = [...form.querySelectorAll('.quiz__screen')];
    const bar = form.querySelector('.quiz__bar i');
    const count = form.querySelector('.quiz__count');
    const back = form.querySelector('[data-quiz-back]');
    const submit = form.querySelector('[data-quiz-submit]');
    const status = form.querySelector('.form-status');
    const result = document.querySelector('[data-quiz-result]');
    const total = screens.length;
    let step = 0;
    let timer = null;

    const show = (i) => {
      step = i;
      screens.forEach((s, k) => { s.hidden = k !== i; });
      bar.style.setProperty('--p', `${Math.round((i / total) * 100)}%`);
      count.textContent = `Screen ${i + 1} of ${total}`;
      back.style.visibility = i === 0 ? 'hidden' : 'visible';
      submit.hidden = i !== total - 1;
      const h = screens[i].querySelector('h2');
      if (h) h.focus({ preventScroll: true });
    };

    const begin = () => {
      form.hidden = false;
      show(0);
      scrollToEl(form);
    };

    // Sector carries over when the page is opened with ?sector=law etc.
    const preset = new URLSearchParams(location.search).get('sector');
    if (preset) {
      const opt = form.querySelector(`[data-name="sector"] .quiz__option[data-value="${CSS.escape(preset)}"]`);
      if (opt) pick(opt, false);
    }

    function pick(option, advance = true) {
      const screen = option.closest('.quiz__screen');
      screen.querySelectorAll('.quiz__option').forEach((o) => o.setAttribute('aria-pressed', String(o === option)));
      screen.querySelector('input[type="hidden"]').value = option.dataset.value;
      saveAnswers({ [screen.dataset.name]: option.dataset.value });
      if (!advance) return;
      clearTimeout(timer);
      const from = screens.indexOf(screen);
      timer = setTimeout(() => { if (step === from && from < total - 1) show(from + 1); }, reducedMotion ? 0 : 380);
    }

    start.addEventListener('click', begin);
    form.addEventListener('click', (e) => {
      const option = e.target.closest('.quiz__option');
      if (option) pick(option);
    });
    back.addEventListener('click', () => { if (step > 0) show(step - 1); });

    // Phone number only when they choose to be reached by text.
    const phone = form.querySelector('[data-phone]');
    form.querySelectorAll('input[name="reach_by"]').forEach((radio) => {
      radio.addEventListener('change', () => {
        const byText = form.querySelector('input[name="reach_by"]:checked').value === 'Text';
        phone.hidden = !byText;
        phone.querySelector('input').required = byText;
      });
    });

    // Prefill contact details if they've been here before in this tab.
    const saved = readAnswers();
    ['name', 'email', 'website'].forEach((k) => {
      const input = form.querySelector(`input[name="${k}"]`);
      if (input && saved[k] && !input.value) input.value = saved[k];
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      // Every question needs an answer: jump back to the first one that's missing.
      const missing = screens.findIndex((s) => {
        const hidden = s.querySelector('input[type="hidden"]');
        return hidden && !hidden.value;
      });
      if (missing !== -1) { show(missing); return; }
      if (!form.reportValidity()) return;

      const data = Object.fromEntries(new FormData(form).entries());
      saveAnswers({ name: data.name, email: data.email, website: data.website });
      submit.disabled = true;
      submit.textContent = 'Sending…';
      status.hidden = true;
      postToFormspree(form)
        .then(() => {
          const thin = ['An agency or freelancers', 'A mix'].includes(data.spending);
          form.hidden = true;
          if (intro) intro.hidden = true;
          result.hidden = false;
          const card = result.querySelector(`[data-result="${thin ? 'thin' : 'missed'}"]`);
          card.hidden = false;
          const kit = result.querySelector('a[href*="kit/"]');
          if (kit && data.sector) kit.href = kit.getAttribute('href').split('?')[0] + '?sector=' + encodeURIComponent(data.sector);
          scrollToEl(result);
          card.querySelector('h2').focus({ preventScroll: true });
        })
        .catch((err) => showStatus(status, err.message || 'Something went wrong. Please try again.', true))
        .finally(() => { submit.disabled = false; submit.textContent = 'See where I stand'; });
    });
  }


  function initKit() {
    const picker = document.querySelector('[data-kit-picker]');
    if (!picker) return;
    const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
    const render = (key) => {
      const kit = KIT[key] || KIT.other;
      document.querySelectorAll('[data-kit="who"]').forEach((el) => { el.textContent = kit.who; });
      document.querySelectorAll('[data-kit="lose"]').forEach((el) => { el.textContent = kit.lose || 'buyers'; });
      const proof = document.querySelector('[data-kit="proof"]');
      if (proof) proof.textContent = kit.proof;
      const rows = document.querySelector('[data-kit="rows"]');
      if (rows) rows.innerHTML = kit.rows.map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join('');
      picker.querySelectorAll('[data-sector]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.sector === key)));
    };
    const param = new URLSearchParams(location.search).get('sector');
    const initial = KIT[param] ? param : (KIT[readAnswers().sector] ? readAnswers().sector : 'other');
    render(initial);
    picker.addEventListener('click', (e) => {
      const b = e.target.closest('[data-sector]');
      if (!b) return;
      render(b.dataset.sector);
      const url = new URL(location.href);
      url.searchParams.set('sector', b.dataset.sector);
      history.replaceState(null, '', url);
    });
    const print = document.querySelector('[data-print]');
    if (print) print.addEventListener('click', () => window.print());
  }

  // ---------- Book 20 minutes ----------
  function initBook() {
    const form = document.querySelector('[data-book-form]');
    if (!form) return;
    // The next five business days.
    const days = form.querySelector('[data-days]');
    const out = [];
    const d = new Date();
    while (out.length < 5) {
      d.setDate(d.getDate() + 1);
      if (d.getDay() !== 0 && d.getDay() !== 6) out.push(new Date(d));
    }
    days.innerHTML = out.map((day, i) => {
      const label = day.toLocaleDateString('en-CA', { weekday: 'short', month: 'short', day: 'numeric' });
      const value = day.toLocaleDateString('en-CA', { weekday: 'long', month: 'long', day: 'numeric' });
      return `<label class="chip"><input type="radio" name="day" value="${value}"${i === 0 ? ' checked' : ''} required>${label}</label>`;
    }).join('');

    // Carry over what they told us in the assessment.
    const saved = readAnswers();
    ['sector', 'size', 'goal'].forEach((k) => { if (saved[k]) form.querySelector(`input[name="${k}"]`).value = saved[k]; });
    [['name', 'name'], ['email', 'email'], ['website', 'website']].forEach(([k, n]) => {
      const input = form.querySelector(`input[name="${n}"]`);
      if (input && saved[k] && !input.value) input.value = saved[k];
    });
  }

  function showBooked(form) {
    const data = new FormData(form);
    const hero = document.querySelector('[data-book]');
    const done = document.querySelector('[data-book-done]');
    const when = done.querySelector('[data-book-when]');
    when.textContent = `${data.get('day')} at ${data.get('time')} (Eastern). A confirmation is on its way to ${data.get('email')}.`;
    hero.hidden = true;
    done.hidden = false;
    if (lenis) lenis.scrollTo(0, { immediate: true }); else window.scrollTo(0, 0);
    done.querySelector('h2').focus({ preventScroll: true });
    history.replaceState(null, '', '#confirmation');
  }

  // ---------- Brand questionnaire (private client page) ----------
  function initQuestionnaire() {
    const form = document.getElementById('brand-questionnaire');
    if (!form) return;
    const done = document.getElementById('brand-questionnaire-done');
    const button = form.querySelector('.questionnaire__submit');
    const status = form.querySelector('.questionnaire__status');
    const label = button.textContent;
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      if (button.disabled) return;
      status.hidden = true;
      const empty = [...form.querySelectorAll('[required]')].find((el) => !el.value.trim());
      if (empty) {
        empty.focus();
        showStatus(status, 'Please fill in the fields marked with *.', true);
        return;
      }
      button.disabled = true;
      button.textContent = 'Sending…';
      postToFormspree(form, form.getAttribute('action'))
        .then(() => {
          form.reset();
          form.hidden = true;
          if (done) { done.hidden = false; done.focus(); }
        })
        .catch((err) => showStatus(status, err.message || 'Something went wrong. Please try again.', true))
        .finally(() => { button.disabled = false; button.textContent = label; });
    });
  }
})();
