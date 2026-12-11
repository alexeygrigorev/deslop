/* Unslop waitlist: Relay public double opt-in. No subscriber data is kept in this browser. */
(function () {
  'use strict';

  var RELAY = 'https://relay.datatalks.club/api/public/lists/unslop';
  var url = new URL(window.location.href);

  // Message match: the headline follows the variant the post or email opened with.
  var VARIANTS = {
    'which-sentences': 'See which sentences in your draft sound like a chatbot wrote them'
  };
  var headline = document.getElementById('headline');
  var variant = url.searchParams.get('utm_content');
  if (headline && variant && Object.prototype.hasOwnProperty.call(VARIANTS, variant)) {
    headline.textContent = VARIANTS[variant];
    headline.setAttribute('data-variant', variant);
  }

  // The bottom button moves focus to the form at the top.
  var jump = document.querySelector('[data-focus-email]');
  if (jump) {
    jump.addEventListener('click', function () {
      var field = document.getElementById('signup-email');
      if (field) setTimeout(function () { field.focus({ preventScroll: true }); }, 300);
    });
  }

  var form = document.getElementById('waitlist');
  if (!form) return;
  var input = document.getElementById('signup-email');
  var consent = document.getElementById('signup-consent');
  var honeypot = document.getElementById('signup-company');
  var button = document.getElementById('signup-submit');
  var status = document.getElementById('signup-status');
  if (!input || !consent || !button || !status) return;
  var label = button.textContent;
  var pending = false;
  var enabled = form.dataset.enabled === 'true' && form.dataset.relayList === RELAY;

  // Confirmation page: <base>/confirm/?token=... (works at /unslop/ and on a local preview)
  var confirmationPage = /\/confirm(\/|\/index\.html)?$/.test(url.pathname);
  var token = confirmationPage ? url.searchParams.get('token') : null;
  if (token) {
    url.searchParams.delete('token');
    window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash);
  }

  function show(message, kind) {
    status.hidden = false;
    status.textContent = message;
    status.classList.toggle('is-error', kind === 'error');
    status.classList.toggle('is-ok', kind === 'ok');
  }

  function setPending(value, text) {
    pending = value;
    button.disabled = value;
    input.disabled = value;
    consent.disabled = value;
    form.setAttribute('aria-busy', value ? 'true' : 'false');
    button.textContent = value ? text : label;
  }

  async function post(path, body) {
    var controller = new AbortController();
    var timer = setTimeout(function () { controller.abort(); }, 15000);
    try {
      var response = await fetch(RELAY + path, {
        method: 'POST',
        credentials: 'omit',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(body),
        signal: controller.signal
      });
      var payload = {};
      try { payload = await response.json(); } catch (_) { /* handled below */ }
      return { code: response.status, status: payload && payload.status };
    } finally {
      clearTimeout(timer);
    }
  }

  function failure(result, confirming) {
    if (result.code === 429) return 'Too many tries. Please wait a bit and try again.';
    if (confirming) return 'That confirmation link is invalid or expired. Enter your email again to get a new one.';
    if (result.code === 400) return 'Please enter a valid email address.';
    return 'Something went wrong on my side. Please try again later.';
  }

  async function confirmToken() {
    setPending(true, 'Confirming...');
    show('Confirming your email...', '');
    try {
      var result = await post('/confirm', { token: token });
      if (result.code === 200 && result.status === 'subscribed') {
        show('Done, you\'re on the Unslop waitlist. I\'ll email you when there\'s something you can try.', 'ok');
      } else {
        show(failure(result, true), 'error');
      }
    } catch (error) {
      show('I couldn\'t reach the signup service. Please try the link again in a minute.', 'error');
    } finally {
      token = null;
      setPending(false);
    }
  }

  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    if (pending) return;
    if (!enabled) {
      show('The waitlist isn\'t open yet. Please check back soon.', 'error');
      return;
    }
    input.value = input.value.trim();
    if (!input.value || !input.checkValidity()) {
      show('Please enter a valid email address.', 'error');
      input.focus();
      return;
    }
    if (!consent.checked) {
      show('Please tick the box so I can email you about Unslop.', 'error');
      consent.focus();
      return;
    }
    setPending(true, 'Sending...');
    try {
      var result = await post('/subscribe', {
        email: input.value,
        page: window.location.href,
        company: honeypot ? honeypot.value : ''
      });
      if (result.code === 200 && (result.status === 'verification_requested' || result.status === 'subscribed')) {
        show('Thanks. Check your inbox and click the link to confirm your email.', 'ok');
        input.value = '';
        consent.checked = false;
      } else if (result.code === 200 && result.status === 'already_subscribed') {
        show('You\'re already on the waitlist.', 'ok');
      } else if (result.code === 200 && result.status === 'not_resubscribed') {
        show('This address unsubscribed earlier, so I can\'t add it from this form. Email me at alexey@datatalks.club if you want back in.', 'error');
      } else {
        show(failure(result, false), 'error');
      }
    } catch (error) {
      show('I couldn\'t reach the signup service. Check your connection and try again.', 'error');
    } finally {
      setPending(false);
    }
  });

  if (confirmationPage) {
    if (!token) show('This page needs the link from your confirmation email.', 'error');
    else if (!enabled) show('The waitlist isn\'t open yet, so this link can\'t be confirmed.', 'error');
    else void confirmToken();
  }
})();
