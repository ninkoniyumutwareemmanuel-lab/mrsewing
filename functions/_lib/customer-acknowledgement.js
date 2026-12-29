/* Private V1.04 text-only contract. Pure renderer;NOT wired to a provider or route.
 * Existing intake owns validation/rate limits/idempotency/provider acceptance.
 * Sender/domain/secrets/real inbox and durable delivery require separate approval.
 */
export const responseTarget='Our team aims to respond within 24 business hours. For urgent enquiries, contact us on WhatsApp or call us directly.';
const oneLine=(v,max)=>typeof v==='string'&&v.trim().length>0&&v.length<=max&&!/[\u0000-\u001f\u007f]/.test(v);
const escaped=v=>v.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
export function previewAcknowledgement({name,email,reference}={}) {
 if(!oneLine(name,160)||!oneLine(email,254)||!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)||!/^MSQ-\d{8}-[A-F0-9-]{6,40}$/.test(reference||''))throw Error('Use validated enquiry contact and reference fields.');
 return {preview:true,providerEnabled:false,actualEmailSent:false,to:email,subject:'Your Mr Sewing enquiry '+reference,text:'Hello '+escaped(name.trim())+',\n\nYour enquiry reference is '+reference+'. This is an enquiry for human review,not an accepted order or confirmed appointment.\n\n'+responseTarget};
}
