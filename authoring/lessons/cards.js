const el=id=>document.getElementById(id);
const links=[...el("syllabus").querySelectorAll("a")];
const label=text=>text.replaceAll("_"," ");
let lesson, position=0, timer=null;

function drawNodes(){
  const {kind, inputs}=lesson;
  const tree=kind==="tree";
  const height=tree&&inputs.length>3?196:152;
  const points=inputs.map((_,i)=>{
    if(tree){
      const level=Math.floor(Math.log2(i+1)),count=2**level;
      return [360*(i+1.5-count)/count,24+level*(height-48)/Math.floor(Math.log2(inputs.length))];
    }
    const angle=2*Math.PI*i/inputs.length;
    return [180-135*Math.cos(angle),height/2-52*Math.sin(angle)];
  });
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 360 "+height);
  svg.setAttribute("role","img");
  function add(tag,attrs,text){
    const item=document.createElementNS(svg.namespaceURI,tag);
    for(const [key,value] of Object.entries(attrs))item.setAttribute(key,value);
    if(text!==undefined)item.textContent=text;
    svg.append(item);
    return item;
  }
  const edges=tree?inputs.flatMap((value,i)=>i&&value!=="·"?[[Math.floor((i-1)/2),i]]:[]):lesson.edges;
  const descriptions=[];
  for(const [a,b,directed,weight] of edges){
    const [x,y]=points[a],[u,v]=points[b];
    const distance=Math.hypot(u-x,v-y),dx=(u-x)/distance,dy=(v-y)/distance;
    const endX=u-21*dx,endY=v-21*dy;
    add("line",{x1:x,y1:y,x2:endX,y2:endY,class:"edge"});
    if(directed){
      const arrow=add("path",{d:"M-7 -4 L0 0 L-7 4",class:"edge"});
      arrow.setAttribute("transform","translate("+endX+" "+endY+") rotate("+Math.atan2(dy,dx)*180/Math.PI+")");
    }
    if(weight)add("text",{x:(x+u)/2,y:(y+v)/2,class:"weight"},weight);
    descriptions.push(inputs[a]+(directed?" to ":" and ")+inputs[b]+(weight?", weight "+weight:""));
  }
  svg.setAttribute("aria-label",descriptions.join(". "));
  inputs.forEach((value,i)=>{
    if(value==="·")return;
    const [x,y]=points[i];
    add("circle",{cx:x,cy:y,r:19,class:"node","data-node":i});
    add("text",{x,y},label(value));
  });
  el("sourceRow").replaceChildren(svg);
}

function drawCells(row,values,previous=[]){
  const grid=["grid","queens"].includes(lesson.kind)&&values.length===lesson.inputs.length;
  row.classList.toggle("matrix",grid);
  if(grid)row.style.setProperty("--columns",values.length===4?2:3);
  row.replaceChildren(...values.map((value,i)=>{
    const cell=document.createElement("span");
    cell.className="token";
    cell.textContent=label(value);
    if(value==="·")cell.classList.add("empty");
    else if(row.id==="stateRow"&&previous[i]!==value)cell.classList.add("changed");
    if(row.id==="sourceRow"){
      cell.dataset.node=i;
      if(lesson.kind==="bars"){
        cell.style.setProperty("--height",value);
        if(value==="0")cell.classList.add("zero");
      }
    }
    return cell;
  }));
}

function stop(){
  clearInterval(timer);
  timer=null;
  el("play").textContent="Play";
}
function showFrame(index){
  position=index;
  const frame=lesson.frames[index],last=lesson.frames.length-1;
  for(const cell of el("sourceRow").querySelectorAll("[data-node]")){
    const active=frame.active.includes(Number(cell.dataset.node));
    cell.classList.toggle("on",active);
    if(lesson.kind==="queens")cell.textContent=active?"♛":"·";
  }
  drawCells(el("stateRow"),frame.cells,lesson.frames[index-1]?.cells);
  el("caption").textContent=frame.caption;
  el("stepCount").textContent="Step "+(index+1)+" of "+(last+1);
  el("scrub").value=index;
  el("back").disabled=index===0;
  el("step").disabled=index===last;
  if(index===last)stop();
}
el("play").onclick=()=>{
  if(timer){stop();return}
  if(position===lesson.frames.length-1)showFrame(0);
  el("play").textContent="Pause";
  timer=setInterval(()=>showFrame(position+1),2600);
};
el("back").onclick=()=>{stop();showFrame(position-1)};
el("step").onclick=()=>{stop();showFrame(position+1)};
el("reset").onclick=()=>{stop();showFrame(0)};
el("scrub").oninput=event=>{stop();showFrame(Number(event.target.value))};
window.addEventListener("pagehide",stop);

function readProgress(){
  try{return JSON.parse(localStorage.getItem("dpDone"))||{}}catch{return {}}
}
function updateProgress(){
  const done=readProgress();
  for(const item of document.querySelectorAll("input[data-id]")){
    item.checked=!!done[item.dataset.id];
    item.closest("tr").classList.toggle("done",item.checked);
  }
}
el("exercises").onchange=event=>{
  const {checked,dataset}=event.target,done=readProgress();
  if(checked)done[dataset.id]=1;
  else delete done[dataset.id];
  practiceProgress.check(dataset.id,checked);
  event.target.closest("tr").classList.toggle("done",checked);
};
window.addEventListener("storage",updateProgress);
window.addEventListener("pageshow",updateProgress);
function practice(key){
  el("allProblems").href=practicePage+"#c-"+key;
  const rows=el("exercises");
  rows.replaceChildren();
  for(const [id,title,difficulty] of lesson.practice){
    const row=rows.insertRow();
    const cell=(style,text="")=>{
      const td=row.insertCell();
      td.className=style;
      td.textContent=text;
      return td;
    };
    const check=document.createElement("input");
    check.type="checkbox";
    check.dataset.id=id;
    check.setAttribute("aria-label","Mark "+title+" done");
    cell("ck").append(check);
    cell("num id",id);
    const link=document.createElement("a");
    link.href=practicePage+"#p-"+id;
    link.textContent=title;
    cell("t").append(link);
    const level=document.createElement("span");
    level.className="lv "+difficulty;
    level.textContent={E:"Easy",M:"Medium",H:"Hard"}[difficulty];
    cell("").append(level);
    const solve=link.cloneNode();
    solve.className="solve";
    solve.textContent="Solve";
    cell("go").append(solve);
  }
  updateProgress();
}

function neighbor(id,link,forward){
  const anchor=el(id);
  anchor.hidden=!link;
  if(!link)return;
  anchor.href=link.hash;
  anchor.textContent=forward?link.textContent+" →":"← "+link.textContent;
}
function chooseLesson(){
  stop();
  const current=links.find(link=>link.hash===location.hash)||links[0];
  for(const link of links)link.removeAttribute("aria-current");
  current.setAttribute("aria-current","page");
  el("browse").setAttribute("aria-expanded","false");
  const key=current.hash.slice("#lesson-".length);
  lesson=lessons[key];
  if(el("basics"))el("basics").hidden=!!lesson;
  el("lesson").hidden=!lesson;
  if(!el("browse").offsetWidth)current.scrollIntoView({block:"nearest"});
  if(!lesson){
    updateProgress();
    const section=el(location.hash.slice(1));
    if(section&&el("basics").contains(section))section.scrollIntoView();
    else window.scrollTo(0,0);
    return;
  }
  el("stage").textContent=lesson.stage;
  el("topic").textContent=lesson.title;
  el("idea").textContent=lesson.idea;
  el("question").textContent=lesson.question;
  el("reason").textContent=lesson.why;
  el("rule").textContent=lesson.rule;
  el("mistake").textContent=lesson.pitfall;
  el("example").hidden=!lesson.example;
  el("example").open=false;
  el("snippet").textContent=lesson.example||"";
  el("sourceLabel").textContent=label(lesson.source);
  el("stateLabel").textContent=label(lesson.state);
  el("sourceRow").className=lesson.kind==="strip"?"":lesson.kind;
  el("stateRow").className=lesson.kind==="stack"||lesson.state==="Stack"?"stack":"";
  if(["tree","graph"].includes(lesson.kind))drawNodes();
  else drawCells(el("sourceRow"),lesson.inputs);
  el("scrub").max=lesson.frames.length-1;
  showFrame(0);
  const depends=el("depends");
  depends.textContent=lesson.deps.length?"Builds on ":"";
  lesson.deps.forEach((dep,i)=>{
    const link=document.createElement("a");
    link.href="#lesson-"+dep;
    link.textContent=lessons[dep].title;
    if(i)depends.append(" · ");
    depends.append(link);
  });
  practice(key);
  const i=links.indexOf(current);
  neighbor("previous",links[i-1],false);
  neighbor("nextLesson",links[i+1],true);
  window.scrollTo(0,0);
}
el("browse").onclick=event=>{
  const button=event.currentTarget;
  button.setAttribute("aria-expanded",String(button.getAttribute("aria-expanded")!=="true"));
};
el("syllabus").onclick=event=>{
  if(event.target.closest("a"))el("browse").setAttribute("aria-expanded","false");
};
window.addEventListener("hashchange",()=>{
  chooseLesson();
  if(lesson)el("topic").focus({preventScroll:true});
});
chooseLesson();
