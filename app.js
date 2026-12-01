const $=s=>document.querySelector(s), G="#1b7f4b", GL="#9fd3b5";
const api=async(u,m="GET",b)=>{const r=await fetch(u,{method:m,headers:{"Content-Type":"application/json"},body:b?JSON.stringify(b):undefined});return r.json()};
const inr=n=>"₹"+Number(n).toLocaleString("en-IN");
document.querySelectorAll(".tab").forEach(t=>t.onclick=()=>{document.querySelectorAll(".tab,.panel").forEach(e=>e.classList.remove("active"));
 t.classList.add("active");$("#"+t.dataset.tab).classList.add("active");({dash:loadDash,assets:loadAssets,runs:loadRuns,lineage:initLineage})[t.dataset.tab]()});

function bars(id,labels,series,title,xl,yl){ // simple labelled grouped bar chart (no external library)
 const c=$(id),x=c.getContext("2d"),W=c.width,H=c.height,L=70,B=60,T=34,R=16;x.clearRect(0,0,W,H);
 const max=Math.max(...series.flatMap(s=>s.v),1)*1.15;x.font="12px Segoe UI";x.fillStyle="#1f2d27";x.textAlign="center";x.fillText(title,W/2,16);
 x.strokeStyle="#dfeae3";x.fillStyle="#6b7c73";x.textAlign="right";
 for(let i=0;i<=4;i++){const y=H-B-(H-B-T)*i/4;x.beginPath();x.moveTo(L,y);x.lineTo(W-R,y);x.stroke();x.fillText(Math.round(max*i/4).toLocaleString("en-IN"),L-6,y+4)}
 const gw=(W-L-R)/labels.length,bw=gw*0.7/series.length;
 labels.forEach((lb,i)=>{series.forEach((s,j)=>{const h=(H-B-T)*s.v[i]/max,bx=L+i*gw+gw*0.15+j*bw;x.fillStyle=s.c;x.fillRect(bx,H-B-h,bw-2,h);
  x.fillStyle="#1f2d27";x.textAlign="center";x.font="10px Segoe UI";x.fillText(Math.round(s.v[i]).toLocaleString("en-IN"),bx+bw/2,H-B-h-4)});
  x.font="12px Segoe UI";x.fillText(lb,L+i*gw+gw/2,H-B+16)});
 x.fillStyle="#1f2d27";x.fillText(xl,(L+W)/2,H-8);x.save();x.translate(14,H/2);x.rotate(-Math.PI/2);x.fillText(yl,0,0);x.restore();
 series.forEach((s,j)=>{if(series.length>1){x.fillStyle=s.c;x.fillRect(W-170+j*85,24,10,10);x.fillStyle="#1f2d27";x.textAlign="left";x.fillText(s.n,W-156+j*85,33)}})}

async function loadDash(){const s=await api("/api/summary"),l=s.latest;if(!l)return;
 $("#cards").innerHTML=[["Total Runs",s.total_runs],["Validation Pass Rate",s.pass_rate+"%"],["Avg Rejected Rows",s.avg_reject_pct+"%"],
  ["Latest Revenue",inr(l.metrics.total_revenue)],["Latest Clean Orders",l.metrics.order_count]].map(k=>`<div class="kpi"><span>${k[0]}</span><b>${k[1]}</b></div>`).join("");
 const r=l.metrics.revenue_by_region;bars("#c1",Object.keys(r),[{n:"Revenue",v:Object.values(r),c:G}],"Revenue by region – "+l._id,"Region","Revenue (INR)");
 bars("#c2",s.history.map(h=>h.run),[{n:"Rows in",v:s.history.map(h=>h.rows_in),c:GL},{n:"Clean out",v:s.history.map(h=>h.rows_out),c:G}],"Input vs cleaned rows","Run","Rows")}
async function startRun(){$("#runMsg").textContent="Running…";const r=await api("/api/runs","POST",{notes:$("#runNote").value});
 $("#runMsg").textContent=r.error?r.error:`${r._id} finished: ${r.validation_status}, ${r.rows_out}/${r.rows_in} rows kept.`;loadDash()}

async function loadAssets(){const a=await api("/api/assets");
 $("#assetTbl").innerHTML="<tr><th>ID</th><th>Name</th><th>Type</th><th>Version</th><th>Location</th><th>Owner</th><th>Status</th><th>Updated</th><th></th></tr>"+
 a.map(x=>`<tr><td>${x._id}</td><td><b>${x.name}</b></td><td>${x.type}</td><td>${x.version}</td><td>${x.location}</td><td>${x.owner}</td><td>${x.status}</td><td>${x.updated}</td>
 <td><button class="btn sm o" onclick='assetDlg(${JSON.stringify(x)})'>Edit</button> <button class="btn sm d" onclick="delAsset('${x._id}')">Delete</button></td></tr>`).join("")}
function assetDlg(a={}){const o=(l,v)=>l.map(i=>`<option ${i==v?"selected":""}>${i}</option>`).join("");
 $("#frm").innerHTML=`<h3>${a._id?"Edit":"Add"} Asset</h3><label>Name</label><input id="f_n" value="${a.name||""}"><label>Type</label><select id="f_t">${o(["source","transformation","table","quality check","report"],a.type)}</select>
 <label>Version</label><input id="f_v" value="${a.version||"v1.0"}"><label>Location</label><input id="f_l" value="${a.location||""}"><label>Owner</label><input id="f_o" value="${a.owner||""}">
 <label>Status</label><select id="f_s">${o(["active","inactive"],a.status)}</select><p class="row"><button type="button" class="btn" onclick="saveAsset('${a._id||""}')">Save</button><button class="btn o" value="cancel">Cancel</button></p>`;$("#dlg").showModal()}
async function saveAsset(id){const b={name:$("#f_n").value,type:$("#f_t").value,version:$("#f_v").value,location:$("#f_l").value,owner:$("#f_o").value,status:$("#f_s").value};
 if(!b.name)return alert("Name is required");await api(id?"/api/assets/"+id:"/api/assets",id?"PUT":"POST",b);$("#dlg").close();loadAssets()}
async function delAsset(id){if(confirm("Delete this asset?")){await api("/api/assets/"+id,"DELETE");loadAssets()}}

async function loadRuns(){const r=await api(`/api/runs?q=${encodeURIComponent($("#q").value)}&status=${$("#st").value}`);
 $("#runTbl").innerHTML="<tr><th>Run</th><th>Time</th><th>Inputs (version)</th><th>Transform</th><th>In / Out</th><th>Issues</th><th>Status</th><th>Output</th><th>Note</th><th></th></tr>"+
 r.map(x=>`<tr><td><b>${x._id}</b></td><td>${x.run_time}</td><td>${x.inputs.map(i=>i.name+" "+i.version).join("<br>")}</td><td>${x.transform_version}</td>
 <td>${x.rows_in} → ${x.rows_out}</td><td>M:${x.missing} I:${x.invalid} D:${x.duplicates}</td><td><span class="badge ${x.validation_status}">${x.validation_status}</span></td>
 <td><a href="/files/${x.output_location}">cleaned</a> · <a href="/files/${x.rejected_location}">rejected</a>${x.chart_location?` · <a href="/files/${x.chart_location}" target="_blank">chart</a>`:""}</td>
 <td>${x.notes||""}</td><td><button class="btn sm o" onclick="editRun('${x._id}','${(x.notes||"").replace(/'/g,"")}')">Note</button> <button class="btn sm d" onclick="delRun('${x._id}')">Delete</button></td></tr>`).join("")}
async function editRun(id,n){const v=prompt("Update note for "+id,n);if(v!==null){await api("/api/runs/"+id,"PUT",{notes:v});loadRuns()}}
async function delRun(id){if(confirm("Delete run "+id+"?")){await api("/api/runs/"+id,"DELETE");loadRuns()}}

async function initLineage(){const m={total_revenue:"Total Revenue",order_count:"Order Count",avg_order_value:"Average Order Value",revenue_by_region:"Revenue by Region"};
 const runs=await api("/api/runs");$("#lm").innerHTML=Object.entries(m).map(([k,v])=>`<option value="${k}">${v}</option>`).join("");
 $("#lr").innerHTML=runs.map(r=>`<option>${r._id}</option>`).join("");loadLineage()}
async function loadLineage(){const d=await api(`/api/lineage?metric=${$("#lm").value}&run_id=${$("#lr").value}`);if(d.error){$("#lin").innerHTML=`<div class="card">${d.error}</div>`;return}
 const r=d.run,val=typeof d.value==="object"?Object.entries(d.value).map(([k,v])=>`${k}: ${inr(v)}`).join(" · "):(d.metric==="order_count"?d.value:inr(d.value));
 $("#lin").innerHTML=`<div class="card"><span class="muted">${d.label} from ${r._id} (${r.run_time})</span><div class="big">${val}</div></div>
 <div class="card"><h3>Lineage chain (top = published, bottom = origin)</h3><div class="chain">${d.chain.map((c,i)=>`${i?'<div class="arrow">▲</div>':""}<div class="step"><b>${c.stage}</b><br>${c.detail}</div>`).join("")}</div></div>
 <div class="card"><h3>Source inputs for this metric</h3><table><tr><th>File</th><th>Version</th><th>Checksum</th><th>Location</th><th>Rows</th></tr>
 ${r.inputs.map(i=>`<tr><td>${i.name}</td><td>${i.version}</td><td><code>${i.checksum}</code></td><td>${i.location}</td><td>${i.rows}</td></tr>`).join("")}</table>
 <p class="muted">Reproduce: run <code>pipeline.py ${r.transform_version}</code> on these exact file checksums → ${r.rows_out} rows, output <a href="/files/${r.output_location}">${r.output_location}</a></p></div>`}
loadDash();
