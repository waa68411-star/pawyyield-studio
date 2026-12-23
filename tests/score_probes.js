// Called in both Chrome and Node. Only aggregate deviations leave this function.
function verifyProbes(engine, release, probes) {
  const result={};
  for(const key of ['A','B']){
    const {rows,folds,full}=probes[key];
    const matrix=rows.map(row=>{
      if(key==='B')return engine.photoVector(release.B,row);
      const [Type,Age,Breed1,Breed2,Color1,Vaccinated,Fee,PhotoAmt,Health,length]=row;
      return engine.profile({Type,Age,Breed1,Breed2,Color1,Vaccinated,Fee,PhotoAmt,Health,
        Description:'x'.repeat(length)});
    });
    const error=(m,i,truth)=>Math.abs(engine.predict(m,matrix[i])-truth);
    const heldOut=folds.map(({model,indices,y})=>({
      count:indices.length,max:Math.max(...indices.map((i,j)=>error(model,i,y[j])))
    }));
    result[key]={heldOut,count:matrix.length,
      maxOOF:Math.max(...heldOut.map(f=>f.max)),
      maxRelease:Math.max(...full.map((y,i)=>error(release[key],i,y)))};
  }
  return result;
}
