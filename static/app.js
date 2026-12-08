const $=s=>document.querySelector(s);
const labels={temperature:['Température','°C','T'],humidity:['Humidité','%','H'],water_level:['Niveau d’eau','cm','W'],solar_energy:['Énergie solaire','Wh','S']};
let simulationActive=true;

async function getJSON(url,opts={}){
  const r=await fetch(url,{...opts,headers:{'Content-Type':'application/json',...(opts.headers||{})}});
  if(!r.ok)throw new Error('HTTP '+r.status);
  return r.json();
}

async function refresh(){
  try{
    const data=await getJSON('/api/readings/');
    $('#readings').innerHTML=Object.entries(labels).map(([k,v])=>{
      const r=data[k];
      return `<article class="sensor-card">
        <div class="sensor-card-head">
          <span class="sensor-name">${v[0]}</span>
          <span class="sensor-code">${v[2]}</span>
        </div>
        <div class="value">${r?r.value:'—'} <small>${v[1]}</small></div>
        <div class="sensor-meta">${r?'Dernière mesure reçue':'En attente MQTT'}</div>
      </article>`;
    }).join('');
    const d=await getJSON('/api/devices/');
    $('#device-list').innerHTML=d.devices.map(x=>`<div class="device"><div><b>${x.name}</b><div class="hint">Mode : ${x.mode} · État : <span class="state">${x.state}</span></div></div><select data-device="${x.name}"><option ${x.mode==='AUTO'?'selected':''}>AUTO</option><option ${x.mode==='ON'?'selected':''}>ON</option><option ${x.mode==='OFF'?'selected':''}>OFF</option>${x.name==='fan'?`<option ${x.mode==='HIGH'?'selected':''}>HIGH</option>`:''}</select></div>`).join('');
  }catch(e){$('#message').textContent='API indisponible : vérifiez le serveur Django.'}
}

document.addEventListener('change',async e=>{
  if(e.target.matches('[data-device]')){
    try{
      await getJSON(`/api/devices/${e.target.dataset.device}/command/`,{method:'POST',body:JSON.stringify({mode:e.target.value})});
      $('#message').textContent='Commande envoyée via MQTT.';
      refresh();
    }catch(err){$('#message').textContent='Impossible d’envoyer la commande.'}
  }
});

document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('[data-tab]').forEach(x=>x.classList.toggle('active',x===b));
  ['dashboard','devices'].forEach(id=>$('#'+id).hidden=id!==b.dataset.tab);
  $('#page-title').textContent=b.dataset.tab==='dashboard'?'Tableau de bord':'Contrôle des appareils';
});

$('#apply-measures').onclick=async()=>{
  try{
    await getJSON('/api/readings/set/',{method:'POST',body:JSON.stringify({
      temperature:Number($('#manual-temperature').value),
      humidity:Number($('#manual-humidity').value),
      water_level:Number($('#manual-water_level').value),
      solar_energy:Number($('#manual-solar_energy').value)
    })});
    $('#message').textContent='Mesures appliquées manuellement.';
    await refresh();
  }catch(err){$('#message').textContent='Valeur invalide ou API indisponible.'}
}

$('#simulation-toggle').onclick=async()=>{
  simulationActive=!simulationActive;
  try{
    await getJSON('/api/simulation/',{method:'POST',body:JSON.stringify({active:simulationActive})});
    $('#simulation-toggle').textContent=simulationActive?'Mettre la simulation en pause':'Reprendre la simulation';
    $('#simulation-toggle').classList.toggle('paused',!simulationActive);
    $('#message').textContent=simulationActive?'Simulation reprise.':'Simulation en pause : les valeurs sont maintenant modifiables.';
  }catch(err){$('#message').textContent='Impossible de modifier la simulation.'}
}

setInterval(async()=>{
  if(!simulationActive) return;
  const ranges={
    temperature:[-1.2,1.2,-50,100],
    humidity:[-3,3,0,100],
    water_level:[-1.5,1.5,0,200],
    solar_energy:[-8,8,0,1000]
  };
  try{
    for(const [sensor,range] of Object.entries(ranges)){
      const input=$('#manual-'+sensor);
      const next=Number(input.value)+range[0]+Math.random()*(range[1]-range[0]);
      input.value=Math.max(range[2],Math.min(range[3],next)).toFixed(1);
      await getJSON(`/api/readings/${sensor}/set/`,{method:'POST',body:JSON.stringify({value:Number(input.value)})});
    }
  }catch(err){}
},5000);

refresh();setInterval(refresh,3000);
