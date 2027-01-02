/* KIRSANOV.GYM MOTION — optional Telegram Stars checkout integration.
 * Disabled by default. Include only after backend and fulfillment pass E2E tests.
 * No token, prices, user IDs, or product links are trusted from the browser.
 */
(()=>{
  "use strict";
  const config=window.KIRSANOV_MOTION_CHECKOUT;
  if(!config?.enabled || typeof config.endpoint!=="string") return;
  const btn=document.getElementById("motion-stars-buy");
  const terms=document.getElementById("motion-terms-agree");
  const status=document.getElementById("motion-checkout-status");
  const tg=window.Telegram?.WebApp;
  if(!btn||!terms||!status||!tg?.initData||typeof tg.openInvoice!=="function") return;
  const endpoint=new URL(config.endpoint,location.href);
  if(endpoint.protocol!=="https:" || !config.allowedOrigin || endpoint.origin!==config.allowedOrigin) return;
  btn.disabled=false;
  btn.addEventListener("click", async ()=>{
    if(!terms.checked){status.textContent="Прими условия покупки перед оплатой.";return}
    btn.disabled=true;
    status.textContent="Создаём счёт Telegram Stars…";
    try{
      const response=await fetch(endpoint.href,{method:"POST",mode:"cors",cache:"no-store",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({init_data:tg.initData,accepted_terms:true})});
      if(!response.ok) throw new Error("Счёт пока недоступен. Попробуй позже.");
      const result=await response.json();
      if(typeof result.invoice_link!=="string"||!result.invoice_link.startsWith("https://t.me/"))
        throw new Error("Некорректная ссылка Telegram");
      tg.openInvoice(result.invoice_link,(eventStatus)=>{
        status.textContent=eventStatus==="paid"?
          "Платёж отправлен. Подтверждение и GIF придут сообщением от бота.":
          eventStatus==="cancelled"?"Покупка отменена.":
          "Проверь статус оплаты в Telegram. Для помощи: /paysupport";
      });
    }catch(error){status.textContent=error.message||"Не удалось выставить счёт";}
    finally{btn.disabled=false}
  });
})();
