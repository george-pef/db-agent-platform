ObjC.import('Foundation');
function rd(p){return $.NSString.stringWithContentsOfFileEncodingError(p,$.NSUTF8StringEncoding,null).js;}
var DIR=ARGDIR;
function CL(el){this.el=el;}
CL.prototype.add=function(c){if((' '+this.el.className+' ').indexOf(' '+c+' ')<0)this.el.className=(this.el.className+' '+c).trim();};
CL.prototype.remove=function(c){this.el.className=(' '+this.el.className+' ').replace(' '+c+' ',' ').trim();};
CL.prototype.contains=function(c){return (' '+this.el.className+' ').indexOf(' '+c+' ')>=0;};
CL.prototype.toggle=function(c){if(this.contains(c))this.remove(c);else this.add(c);};
function El(){this.style={};this.children=[];this.innerHTML='';this.className='';this.attrs={};this.classList=new CL(this);}
Object.defineProperty(El.prototype,'textContent',{set:function(v){this.innerHTML=String(v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');},get:function(){return this.innerHTML;}});
El.prototype.appendChild=function(c){this.children.push(c);return c;};El.prototype.remove=function(){};
El.prototype.querySelector=function(){return new El();};El.prototype.querySelectorAll=function(){return [];};
El.prototype.addEventListener=function(){};El.prototype.getAttribute=function(k){return this.attrs[k];};El.prototype.setAttribute=function(k,v){this.attrs[k]=v;};
El.prototype.click=function(){};El.prototype.offsetTop=0;
var els={};
var document={fullscreenElement:null,getElementById:function(id){if(!els[id])els[id]=new El();return els[id];},createElement:function(){return new El();},
  querySelectorAll:function(){return [];},addEventListener:function(){}};
var window={addEventListener:function(){},print:function(){}};
var navigator={};var URL={createObjectURL:function(){return 'blob:';}};function Blob(){}
var localStorage={getItem:function(){return null;},setItem:function(){}};
var LAST=[];
var echarts={init:function(){return {setOption:function(o){LAST.push(o);},dispose:function(){},resize:function(){},getDataURL:function(){return 'data:';}};}};
var setTimeout=function(fn){fn();};var setInterval=function(){return 1;};var clearInterval=function(){};
var fetch=function(){};
eval(rd(DIR+'ui_check.js'));
var specs=JSON.parse(rd(DIR+'specs.json')),out=[];
Object.keys(specs).forEach(function(k){
  try{
    if(k==='kpi'){var c=buildKpiCard({title:'Negative share',spec:specs[k],insight:'x'});out.push(k+': OK '+c.innerHTML.match(/kpi-value">([^<]*)/)[1]);return;}
    if(k==='heatmap_dense'){var he=document.getElementById('c-'+k);he.className='chart fill';he.clientHeight=260;he.clientWidth=700;he.parentNode=new El();}
    LAST=[];renderSpec('c-'+k,specs[k]);
    if(k==='heatmap_dense'){var ho=LAST[0];out.push(k+': OK rows='+ho.yAxis.data.length+' interval0='+(ho.yAxis.axisLabel.interval===0)
      +' scroll='+(he.parentNode.style.overflowY==='auto')+' height='+he.style.height+' yFont='+ho.yAxis.axisLabel.fontSize);return;}
    var o=LAST[0];
    if(k==='scorecard'){var hh=els['c-'+k].innerHTML;out.push(k+': OK html='+(hh.indexOf('<table class="sc"')>=0)+' heat='+(hh.indexOf('class="heat')>=0)+' bar='+(hh.indexOf('class="bar"')>=0)+' top='+(hh.indexOf('rk top')>=0)+' hl='+(hh.indexOf('class="hl"')>=0));return;}
    if(k==='table'){out.push(k+': OK html='+(els['c-'+k].innerHTML.indexOf('<table')>=0));return;}
    var s=o.series;
    out.push(k+': OK type='+s.map(function(x){return x.type;}).join('+')+' series='+s.length+(s[0].stack?' stacked':'')+(o.visualMap?' visualMap['+o.visualMap.min+','+o.visualMap.max+']':''));
  }catch(e){out.push(k+': ERROR '+e);}
});
try{
  var resp=JSON.parse(rd(DIR+'resp.json'));
  els['msgs']=new El();LAST=[];buildResponse(resp);
  var turn=els['msgs'].children[0];
  var all=JSON.stringify(turn,function(k,v){return k==='el'?undefined:v;});
  out.push('buildResponse: OK echarts='+LAST.length+' na='+(all.indexOf('Replies')>=0)+' refused-note='+(all.indexOf('not answerable')>=0)
    +' summary='+(all.indexOf('Key findings')>=0)+' period='+(all.indexOf('2026-06')>=0)+' highlight='+(JSON.stringify(LAST).indexOf('#cbd5e1')>=0));
  var rid=Object.keys(DASHES)[0];var st=DASHES[rid];
  out.push('dashboard: tabs='+st.tabs.map(function(t){return t.name;}).join('|')+' rendered='+Object.keys(st.rendered).length+'/'+st.items.length
    +' height='+st.frame.style.height);
  activateTab(rid,1);
  out.push('after tab 2: rendered='+Object.keys(st.rendered).length+'/'+st.items.length);
  out.push('turnSummary: '+turnSummary(resp).substr(0,120));
  out.push('fmt: '+[fmtNum(76.129,'percent'),fmtNum(73307,'integer'),fmtNum(-0.318,'score'),fmtNum(4210736.16,'money',true)].join(' | '));
}catch(e){out.push('buildResponse ERROR '+e+' '+e.stack);}
try{
  var resp2=JSON.parse(rd(DIR+'resp2.json'));
  DASHES={};els['msgs']=new El();LAST=[];buildResponse(resp2);
  var rid2=Object.keys(DASHES)[0];var st2=DASHES[rid2];
  var p0=st2.panels[0];
  var cols=p0.children.map(function(ch){return ch.style.gridColumn+'/'+ch.style.gridRow+(ch.className.indexOf('compact')>=0?'/compact':'');});
  out.push('layout: tabs='+st2.tabs.map(function(t){return t.name;}).join('|')+' rows='+p0.style.gridTemplateRows
    +' cells='+cols.join(',')+' rendered='+Object.keys(st2.rendered).length+'/'+st2.items.length);
  activateTab(rid2,1);
  out.push('layout tab 2: rendered='+Object.keys(st2.rendered).length+'/'+st2.items.length+' grid='+(st2.panels[1].className.indexOf('grid-page')>=0));
}catch(e){out.push('layout ERROR '+e+' '+e.stack);}
out.join('\n');
