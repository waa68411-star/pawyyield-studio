// Self-contained, script-relative widget for a shelter's own static page.
(()=>{
  const script=document.currentScript, base=new URL('.',script.src);
  const id=/^[0-5]$/.test(script.dataset.pet)?+script.dataset.pet:2;
  const host=document.createElement('div');
  const target=document.getElementById(script.dataset.target||'');
  if(target)target.append(host);else script.after(host);
  const root=host.attachShadow({mode:'open'});
  const a=document.createElement('a');
  a.href=new URL('#rescue/'+id,base).href;a.target='_blank';a.rel='noopener noreferrer';
  a.style.cssText='display:flex;gap:18px;align-items:center;padding:20px;background:#e7f4e4;border-radius:18px;font:600 16px/1.55 system-ui;color:#115443;text-decoration:none';
  const img=document.createElement('img');
  img.src=new URL('assets/'+id+'.jpg',base).href;
  img.alt='';img.width=82;img.style.borderRadius='16px';
  const content=document.createElement('div');
  content.textContent='Sponsor '+['Milo','Mochi','Kopi','Oreo','Biscuit','Luna'][id]+'’s care →';
  const small=document.createElement('small');small.style.cssText='display:block;font-size:12px;font-weight:400';
  small.textContent='PawYield · Fictional sandbox profile';
  content.append(small);a.append(img,content);root.append(a);
})();
