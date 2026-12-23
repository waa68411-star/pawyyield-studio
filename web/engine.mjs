// The model artifact is the single source of learned parameters.
export const clamp=(v,lo=0,hi=1)=>Number.isFinite(+v)?Math.min(hi,Math.max(lo,+v)):lo;
export function predict(m,x) {
  const z=m.weights.reduce((s,w,i)=>s+w*(Number.isFinite(+x[i])?+x[i]:0),m.bias);
  return m.platt?1/(1+Math.exp(-(z*m.platt[0]+m.platt[1]))):clamp(z,0,100);
}
export function profile(p) {
  const age=clamp(p.Age,0,240), mixed=p.Breed1===307||p.Breed2===307;
  const length=Math.min(2000,[...String(p.Description??'').trim()].length);
  return [Math.log1p(age),+(p.Type===1),+mixed,+(p.Color1===1),+(p.Vaccinated===2),
    +(p.Vaccinated===3),Math.log1p(clamp(p.Fee,0,2000)), Math.log1p(length),+(length===0),
    Math.log1p(clamp(p.PhotoAmt,0,30)),+([2,3].includes(p.Health)),+(mixed&&age>=12)];
}
export function pixels(rgba,w,h) {
  const size=96, n=size*size, gray=new Float64Array(n);
  let mean=0, squares=0, color=0;
  for(let i=0;i<n;i++) {
    const r=rgba[i*4]||0,g=rgba[i*4+1]||0,b=rgba[i*4+2]||0;
    const v=gray[i]=.299*r+.587*g+.114*b;
    mean+=v/n; squares+=v*v/n;
    color+=(Math.max(r,g,b)-Math.min(r,g,b))/Math.max(1,r,g,b)/n;
  }
  let mass=1e-9, center=0, eyes=0, sum=0, ss=0;
  for(let y=1;y<95;y++) for(let x=1;x<95;x++) {
    const i=y*size+x,v=4*gray[i]-gray[i+1]-gray[i-1]-gray[i-size]-gray[i+size];
    mass+=Math.abs(v);sum+=v;ss+=v*v;
    if(x>=18&&x<78&&y>=18&&y<78)center+=Math.abs(v);
    if(x>=20&&x<76&&y>=20&&y<49)eyes+=Math.abs(v);
  }
  const contrast=Math.sqrt(Math.max(0,squares-mean*mean));
  const variance=Math.max(0,ss/8836-(sum/8836)**2);
  const q=[1-Math.abs(mean/255-.52)/.52,contrast/70,Math.log1p(variance)/10,
    1.6*center/mass,3*eyes/mass,Math.min(w,h)/Math.max(w,h),color/.65].map(v=>clamp(v));
  return {q,mean,contrast,variance,color,w,h,blank:contrast<1.5};
}
export function photoVector(m,flags={}) {
  const annotations=m.defaults.slice();
  for(const [i,v] of Object.entries(flags)) if(v!==''&&i>=0&&i<12) annotations[i]=+v;
  return annotations;
}
// Local checks only. The metadata model has no evidence about pixel-level changes.
export function coach(q) {
  const options=[
    ['sun','Check the light','Look for detail in both shadows and highlights.',q[0]],
    ['focus','Check the framing','Keep the whole face in view and leave space around the ears.',q[3]],
    ['sharp','Check the focus','Zoom in to check the eyes before sharing.',q[2]],
    ['color','Check the contrast','Try a background that sets off the coat.',q[1]],
    ['crop','Preview the crop','Check that the portrait fits a square card.',q[5]]
  ];
  return options.sort((a,b)=>a[3]-b[3]).slice(0,3).map(([icon,title,hint])=>({icon,title,hint}));
}

export function needsReview([entropy,rapid,scroll,canvas,duplicates]){
  return duplicates>=.5 || (entropy<.2 && rapid>.8) || Boolean(scroll && canvas);
}
export function telemetry(gaps,scrollJump,canvasConflict,hashes){
  const bins=Array(8).fill(0),n=gaps.length||1;
  for(const gap of gaps)bins[[55,110,220,440,880,1760,3520].filter(t=>gap>=t).length]++;
  const entropy=-bins.reduce((s,c)=>c?s+c/n*Math.log2(c/n):s,0)/3;
  return [entropy,gaps.filter(t=>t<120).length/n,+scrollJump,+canvasConflict,
    hashes.length?1-new Set(hashes).size/hashes.length:0];
}
export function economics(rate,tip,cpm,cost=0){
  const tips=10*rate*tip,board=10*rate*.5*45/4,match=Math.min(200,.4*cpm)/4;
  const fees=.03*(tips+board)+.3*15*rate;
  return {tips,board,match,gross:tips+board+match,fees,care:.9*(tips+board)+match,
    margin:.1*(tips+board)-fees-cost};
}
