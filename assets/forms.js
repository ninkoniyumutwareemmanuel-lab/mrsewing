/* Only a random token/reference is retained while acceptance is uncertain.
 * Contact fields and private body fingerprints stay in memory, never storage.
 */
window.MrEnquirySubmission||=function(storageKey){
 const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,reference=/^MSQ-\d{8}-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
 let pending=null,requestId='',requestKey='';
 try{const value=JSON.parse(sessionStorage.getItem(storageKey)||'null');if(value&&typeof value.requestId==='string'&&uuid.test(value.requestId)&&(value.reference===undefined||typeof value.reference==='string'&&reference.test(value.reference)))pending={requestId:value.requestId,...(value.reference?{reference:value.reference}:{})};}catch{}
 function write(){try{if(pending)sessionStorage.setItem(storageKey,JSON.stringify(pending));else sessionStorage.removeItem(storageKey);}catch{}}
 function tokenized(value){const key=JSON.stringify(value);if(requestKey!==key){requestKey=key;requestId=id();}return{...value,requestId};}
 function id(){if(crypto.randomUUID)return crypto.randomUUID();const bytes=crypto.getRandomValues(new Uint8Array(16));bytes[6]=(bytes[6]&15)|64;bytes[8]=(bytes[8]&63)|128;const hex=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');return hex.slice(0,8)+'-'+hex.slice(8,12)+'-'+hex.slice(12,16)+'-'+hex.slice(16,20)+'-'+hex.slice(20);}
 return{get locked(){return !!pending;},body:tokenized,providerBody(value){const {requestId,...fields}=tokenized(value);return{...fields,'Request Token':requestId};},providerOutcome(response,value){if(response?.ok===true&&value?.success===true)return 'accepted';if(Number.isInteger(response?.status)&&response.status>=200&&response.status<500&&value?.success===false)return 'rejected';return 'uncertain';},mark(value){pending={requestId:requestId||pending?.requestId||id(),...(typeof value==='string'&&reference.test(value)?{reference:value}:{})};write();},clear(){pending=null;write();},accepted(value){return value?.success===true&&typeof value.reference==='string'&&reference.test(value.reference);},retryable(value){return value?.success===false&&value.retryAllowed===true&&value.operatorFollowUp===false&&['SUBMISSION_REJECTED','SUBMISSION_NOT_SENT'].includes(value.code);},notice(){return 'Acceptance could not be confirmed. Your request may have arrived. Contact Customer Support before another submission to avoid a duplicate enquiry.'+(pending?.reference?' Support reference: '+pending.reference:pending?.requestId?' Request token: '+pending.requestId:'');}};
};

/* Shared consultation/measurement submission controller. */
(() => {
 function initialise(){
  const form = document.querySelector('#bookingForm, #submissionForm');
  if (!form) return;
  const selection = new URLSearchParams(location.search);
  if (selection.get('design')) {
    const design = selection.get('design').slice(0, 300);
    const summary = document.createElement('p');
    summary.textContent = 'Design enquiry: ' + design;
    form.prepend(summary);
    for (const [name, value] of [['Selected Design', design], ['Selected Photograph', selection.get('photo') || '']]) {
      const input = document.createElement('input');
      input.type = 'hidden'; input.name = name; input.value = value.slice(0, 2000); form.append(input);
    }
  }
  const button = form.querySelector('button[type="submit"]');
  const terms = form.querySelector('#agreeTerms, #formTermsAgree');
  const success = document.getElementById('successBox');
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  status.style.color = '#d4af37';
  form.append(status);
  const phone = form.querySelector('#phone');
  if (phone) {
    const validatePhone = () => {
      const value = phone.value.trim();
      const count = value.replace(/\D/g, '').length;
      phone.setCustomValidity(/^[0-9+\-\s().]+$/.test(value) && count >= 7 && count <= 15 ? '' : 'Please enter a valid phone number starting with your country code.');
    };
    phone.addEventListener('input', validatePhone);
    validatePhone();
  }
  // Kigali dates are calendar dates, not browser-local time-zone instants.
  const dateInput = form.querySelector('#preferredDate');
  const timeInput = form.querySelector('#preferredTime');
  let validateHours = () => {};
  if (dateInput && timeInput && window.MrSewingHours) {
    const hours = window.MrSewingHours;
    const note = document.getElementById('business-hours-note') || document.createElement('p');
    note.id = 'business-hours-note'; note.setAttribute('role', 'status');
    note.style.cssText = 'color:#cccccc;font-size:.85rem;line-height:1.5;margin-top:8px';
    if (!note.isConnected) dateInput.insertAdjacentElement('afterend', note);
    dateInput.setAttribute('aria-describedby', [...new Set((dateInput.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean).concat(note.id))].join(' '));
    timeInput.setAttribute('aria-describedby', [...new Set((timeInput.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean).concat(note.id))].join(' '));
    validateHours = () => {
      timeInput.setCustomValidity(hours.timeAllowed(dateInput.value, timeInput.value) ? '' : 'On Umuganda, please choose a time between 12:00 PM and 5:00 PM; an advance appointment is required.');
    };
    const updateHours = () => {
      const day = hours.availability(dateInput.value);
      for (const option of timeInput.options) option.disabled = !hours.timeAllowed(dateInput.value, option.value);
      if (timeInput.selectedOptions[0]?.disabled) timeInput.value = [...timeInput.options].find(option => !option.disabled)?.value || '';
      note.textContent = !day ? 'Ordinary Saturdays: 9 AM–5 PM, no appointment needed. Umuganda: noon–5 PM by advance appointment. Sunday: by appointment only.'
        : day.kind === 'umuganda' ? 'Umuganda (last Saturday): 12 PM–5 PM, strictly by advance appointment. Please obtain confirmation before visiting; custom requests must also be within these hours.'
        : day.kind === 'sunday' ? 'Sunday is by appointment only, with no fixed opening hours. Your proposed time must be confirmed before visiting.'
        : day.kind === 'saturday' ? 'Saturday: 9 AM–5 PM. Ordinary Saturday visits do not require an appointment; you may still request a consultation.'
        : 'Monday–Friday: 9 AM–5 PM. Your booking request is subject to confirmation.';
      validateHours();
    };
    dateInput.addEventListener('change', updateHours);
    dateInput.addEventListener('input', updateHours);
    timeInput.addEventListener('change', validateHours);
    updateHours();
  }
  let pending = false, submitted = false, submission;
  const guard = () => submission || (submission = window.MrEnquirySubmission?.('mrsewing:direct-enquiry-pending:' + location.pathname + ':' + form.id));
  const initial = guard();
  if (initial?.locked) { button.disabled = true; status.textContent = initial.notice(); }
  const label = button.textContent;
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (pending || submitted) return;
    const state = guard();
    if (!state) { button.disabled = true; status.textContent = 'Submission is unavailable. Please contact Customer Support.'; return; }
    if (state.locked) { button.disabled = true; status.textContent = state.notice(); return; }
    validateHours();
    if (!form.reportValidity() || (terms && !terms.checked)) return;
    if (form.id === 'submissionForm') {
      const hasSize = document.getElementById('standardSize').value.trim();
      const hasMeasurement = Array.from({ length:12 }, (_, i) => document.getElementById('m' + (i + 1))).some(input => input.value.trim());
      const sizingError = document.getElementById('sizingErrorMsg');
      sizingError.style.display = hasSize || hasMeasurement ? 'none' : 'block';
      if (!hasSize && !hasMeasurement) {
        status.textContent = 'Please provide a standard size or at least one measurement.';
        document.getElementById('standardSize').focus();
        return;
      }
    }
    let data = Object.fromEntries(new FormData(form));
    const emailField = form.id === 'submissionForm' ? 'Email' : 'Email Address';
    const email = (data[emailField] || '').trim();
    data[emailField] = email || 'Not provided';
    if (email) data.replyto = email;
    if ('Customer Message' in data && !data['Customer Message'].trim()) data['Customer Message'] = 'No message provided';
    try{data=window.MrTermsConsent.providerFields(form,data);}catch(error){status.textContent=error.message;return;}
    data = state.providerBody(data);
    state.mark();
    pending = true;
    button.disabled = true;
    button.textContent = 'Sending…';
    form.setAttribute('aria-busy', 'true');
    status.textContent = 'Sending your request. Please wait.';
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(form.action, {
        method:'POST', headers:{ 'Content-Type':'application/json', Accept:'application/json' },
        body:JSON.stringify(data), signal:controller.signal
      });
      const result = await response.json();
      const outcome = state.providerOutcome(response, result);
      if (outcome !== 'accepted') throw Object.assign(new Error('Submission not confirmed'), {retryAllowed: outcome === 'rejected'});
      state.clear();
      submitted = true;
      form.hidden = true;
      form.style.display = 'none';
      success.style.display = 'block';
      success.setAttribute('role', 'status');
      success.setAttribute('tabindex', '-1');
      success.focus();
    } catch (error) {
      if (error.retryAllowed === true) state.clear();
      status.textContent = state.locked ? state.notice()
        : 'The submission service rejected this request. Your entries are preserved; review them and try again.';
    } finally {
      clearTimeout(timeout);
      pending = false;
      form.removeAttribute('aria-busy');
      button.disabled = submitted || !!guard()?.locked || !!terms && !terms.checked;
      button.textContent = label;
    }
  });
  // Changing consent must not unlock a request already being sent.
  terms?.addEventListener('change', () => { button.disabled = pending || submitted || !!guard()?.locked || !terms.checked; });
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initialise,{once:true});else initialise();
})();
