/* Local operational counters only: no messages, URLs, form values, storage,
 * network, advertising transport or third-party collection. */
(()=>{'use strict';
 if(window.MrTechnicalHealth)return;
 const counts={script_error:0,resource_load_error:0,promise_rejection:0};
 const record=code=>{counts[code]=Math.min(1000,counts[code]+1);};
 window.addEventListener('error',event=>record(event.target&&event.target!==window?'resource_load_error':'script_error'),true);
 window.addEventListener('unhandledrejection',()=>record('promise_rejection'));
 window.MrTechnicalHealth=Object.freeze({snapshot:()=>Object.freeze({...counts}),externalCollection:false});
})();
