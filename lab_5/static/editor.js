const byId = id => document.getElementById(id);
const canvas = byId("plot");
const ctx = canvas.getContext("2d");
const labels = {midpoint:"Метод средней точки", cohen:"Сазерленд–Коэн", liang:"Лианг–Барски",
    weiler:"Уайлер–Атертон", sutherland:"Сазерленд–Ходжман"};
const names = ["X min","Y min","X max","Y max"];
let examples, scene, result, drag;
let center = [0,0], scale = 30, revision = 0, pending = false;
for (const name of names) {
    const label = document.createElement("label");
    label.textContent = name;
    const input = document.createElement("input");
    input.type = "number";
    input.step = "any";
    label.append(input);
    byId("bounds").append(label);
}
const fields = [...byId("bounds").querySelectorAll("input")];
const groups = () => scene.rings || scene.segments;
const screen = ([x,y]) => [(x-center[0])*scale+canvas.clientWidth/2, (center[1]-y)*scale+canvas.clientHeight/2];
const world = ([x,y]) => [(x-canvas.clientWidth/2)/scale+center[0], center[1]-(y-canvas.clientHeight/2)/scale];
function corners() {
    const [l,b,r,t] = scene.window;
    return [[l,b],[r,b],[r,t],[l,t]];
}
function path(points, close=false) {
    points.forEach((point,i) => {
        const [x,y] = screen(point);
        if (i === 0) ctx.moveTo(x,y);
        else ctx.lineTo(x,y);
    });
    if (close) ctx.closePath();
}
function line(points,color,width,close=false) {
    ctx.beginPath();
    path(points,close);
    ctx.strokeStyle=color;
    ctx.lineWidth=width;
    ctx.stroke();
}
function dot(point,color,radius) {
    ctx.beginPath();
    ctx.arc(...screen(point),radius,0,Math.PI*2);
    ctx.fillStyle=color;
    ctx.fill();
}
function grid() {
    const w=canvas.clientWidth, h=canvas.clientHeight;
    const [left,top]=world([0,0]), [right,bottom]=world([w,h]);
    const raw=65/scale, base=10**Math.floor(Math.log10(raw));
    const step=[1,2,5,10].find(n => n*base >= raw)*base;
    ctx.font="11px sans-serif";
    ctx.fillStyle="#60766b";
    const [ox,oy]=screen([0,0]);
    for (let i=Math.ceil(left/step);i<=Math.floor(right/step);i++) {
        const x=i*step;
        line([[x,bottom],[x,top]],i===0?"#9aaea4":"#e2eae4",1);
        ctx.fillText(Number(x.toPrecision(6)),screen([x,0])[0]+3,Math.max(14,Math.min(h-6,oy+14)));
    }
    for (let i=Math.ceil(bottom/step);i<=Math.floor(top/step);i++) {
        const y=i*step;
        line([[left,y],[right,y]],i===0?"#9aaea4":"#e2eae4",1);
        if(i) ctx.fillText(Number(y.toPrecision(6)),Math.max(4,Math.min(w-50,ox+3)),screen([0,y])[1]-3);
    }
    ctx.fillText("X",w-12,Math.max(12,Math.min(h-16,oy-5)));
    ctx.fillText("Y",Math.max(5,Math.min(w-12,ox-12)),13);
}
function draw() {
    if (!scene) return;
    const ratio=window.devicePixelRatio || 1;
    canvas.width=Math.round(canvas.clientWidth*ratio);
    canvas.height=Math.round(canvas.clientHeight*ratio);
    ctx.setTransform(ratio,0,0,ratio,0,0);
    grid();
    for(const g of groups()) line(g,"#687e9a",2,Boolean(scene.rings));
    if(result?.rings) {
        ctx.beginPath();
        result.rings.forEach(g => path(g,true));
        ctx.fillStyle="rgba(0,133,104,.19)";
        ctx.fill("evenodd");
        ctx.strokeStyle="#008568";
        ctx.lineWidth=4;
        ctx.stroke();
    }
    for(const g of result?.segments || []) {
        line(g,"#008568",4);
        dot(g[0],"#008568",2.5);
    }
    ctx.setLineDash([6,5]);
    line(corners(),"#be7728",2,true);
    ctx.setLineDash([]);
    for(const g of groups()) for(const p of g) dot(p,"#536e90",2.6);
}
function fit() {
    const points=corners().concat(groups().flat());
    const xs=points.map(p=>p[0]), ys=points.map(p=>p[1]);
    const l=Math.min(...xs), r=Math.max(...xs), b=Math.min(...ys), t=Math.max(...ys);
    center=[(l+r)/2,(b+t)/2];
    scale=.82*Math.min(canvas.clientWidth/Math.max(r-l,1e-7),canvas.clientHeight/Math.max(t-b,1e-7));
    draw();
}
async function post(url,data) {
    const res=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
    const value=await res.json();
    if(!res.ok) throw Error(value.error || "Ошибка расчёта");
    return value;
}
async function calculate() {
    revision++;
    result=null;
    draw();
    byId("summary").textContent="Вычисление…";
    if(pending) return;
    pending=true;
    let sent;
    do {
        sent=revision;
        try {
            const next=await post("clip",scene);
            if(sent!==revision) continue;
            result=next;
            byId("error").textContent="";
            byId("summary").textContent=scene.rings
                ? "Частей: "+next.parts+" · Отверстий: "+next.holes
                : "Видимых: "+next.segments.length+" из "+scene.segments.length+" · Отброшено AABB: "+next.rejected+
                  " · Умножений: "+next.products+" · Делений: "+next.divisions;
            draw();
        } catch(error) {
            if(sent===revision) {
                byId("error").textContent=error.message;
                byId("summary").textContent="";
            }
        }
    } while(sent!==revision);
    pending=false;
}
function openScene(data) {
    scene=JSON.parse(JSON.stringify(data));
    scene.window ??= [-4,-3,4,3];
    const methods=scene.rings ? ["weiler","sutherland"] : ["midpoint","cohen","liang"];
    scene.method=methods[0];
    byId("method").replaceChildren(...methods.map(k=>new Option(labels[k],k)));
    fields.forEach((f,i)=>f.value=scene.window[i]);
    result=null;
    fit();
    calculate();
}
byId("apply").onclick=()=>{
    const bounds=fields.map(f=>f.valueAsNumber);
    if(!bounds.every(v=>Number.isFinite(v)&&Math.abs(v)<=1e7) || bounds[2]-bounds[0]<=1e-7 || bounds[3]-bounds[1]<=1e-7) {
        byId("error").textContent="Проверьте границы окна: минимум должен быть меньше максимума.";
        return;
    }
    scene.window=bounds;
    calculate();
};
byId("example").onchange=e=>openScene(examples[e.target.value]);
byId("method").onchange=e=>{scene.method=e.target.value;calculate();};
byId("fit").onclick=fit;
byId("file").onchange=async e=>{
    const file=e.target.files[0];
    if(!file) return;
    try {
        if(file.size>2e6) throw Error("Файл слишком большой.");
        const rows=(await file.text()).trim().split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
        const count=Number(rows.shift());
        if(!Number.isInteger(count)||count<0||count>5000||rows.length!==count+1) throw Error("Проверьте число отрезков и строк файла.");
        const coords=rows.map(s=>s.split(/\s+/).map(Number));
        if(coords.some(r=>r.length!==4 || !r.every(v=>Number.isFinite(v)&&Math.abs(v)<=1e7))) throw Error("Нужны четыре координаты в каждой строке.");
        const bounds=coords.pop();
        if(bounds[2]-bounds[0]<=1e-7||bounds[3]-bounds[1]<=1e-7) throw Error("Проверьте координаты окна.");
        examples["Из файла"]={segments:coords.map(r=>[r.slice(0,2),r.slice(2)]),window:bounds};
        const menu=byId("example");
        if(![...menu.options].some(o=>o.value==="Из файла")) menu.add(new Option("Из файла"));
        menu.value="Из файла";
        openScene(examples["Из файла"]);
    } catch(error) {byId("error").textContent=error.message;}
    e.target.value="";
};
const position=e=>[e.clientX-canvas.getBoundingClientRect().left,e.clientY-canvas.getBoundingClientRect().top];
function nearEdge(p,a,b) {
    const dx=b[0]-a[0], dy=b[1]-a[1];
    const t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy || 1)));
    return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)*scale<7;
}
canvas.onpointerdown=e=>{
    if(!scene) return;
    const p=world(position(e));
    drag={kind:"pan",last:position(e)};
    const corner=corners().findIndex(q=>Math.hypot(q[0]-p[0],q[1]-p[1])*scale<7);
    if(corner>=0 && e.shiftKey) {
        drag.kind="corner";
        drag.corner=corner;
        canvas.setPointerCapture(e.pointerId);
        return;
    }
    outer: for(const group of groups()) for(const point of group) {
        if(Math.hypot(point[0]-p[0],point[1]-p[1])*scale<7) {
            drag.kind="points";drag.points=[point];break outer;
        }
    }
    if(drag.kind==="pan") {
        const box=corners();
        if(box.some((a,i)=>nearEdge(p,a,box[(i+1)%4]))) drag.kind="window";
        else for(const group of groups()) {
            if(group.some((a,i)=>(scene.rings || i+1<group.length) && nearEdge(p,a,group[(i+1)%group.length]))) {
                drag.kind="points";drag.points=group;break;
            }
        }
    }
    canvas.setPointerCapture(e.pointerId);
};
canvas.onpointermove=e=>{
    if(!drag) return;
    const pos=position(e), dx=(pos[0]-drag.last[0])/scale, dy=(drag.last[1]-pos[1])/scale;
    drag.last=pos;
    if(drag.kind==="pan") {
        center=[center[0]-dx,center[1]-dy];draw();return;
    }
    if(drag.kind==="corner") {
        const [l,b,r,t]=scene.window;
        const left=drag.corner===0 || drag.corner===3;
        const bottom=drag.corner<2;
        const [x,y]=world(pos);
        const size=Math.max(2e-7,4/scale);
        scene.window=[left ? Math.min(x,r-size) : l, bottom ? Math.min(y,t-size) : b,
                      left ? r : Math.max(x,l+size), bottom ? t : Math.max(y,b+size)];
        fields.forEach((f,i)=>f.value=Number(scene.window[i].toPrecision(12)));
    } else if(drag.kind==="window") {
        scene.window=scene.window.map((v,i)=>v+(i%2 ? dy : dx));
        fields.forEach((f,i)=>f.value=Number(scene.window[i].toPrecision(12)));
    } else for(const p of drag.points) {p[0]+=dx;p[1]+=dy;}
    calculate();
};
canvas.onpointerup=canvas.onpointercancel=()=>{drag=null;};
canvas.onwheel=e=>{
    if(!scene) return;
    e.preventDefault();
    const pos=position(e), before=world(pos);
    scale=Math.max(.000001,Math.min(1e9,scale*(e.deltaY<0?1.2:1/1.2)));
    const after=world(pos);
    center=[center[0]+before[0]-after[0],center[1]+before[1]-after[1]];
    draw();
};
byId("run").onclick=async()=>{
    const button=byId("run"), report=byId("report");
    button.disabled=true;
    report.textContent="Идёт сравнение…";
    try {
        const rows=await post("benchmark",{seed:15});
        const table=document.createElement("table");
        const headings=["Метод","Видимых","AABB отбросил","Умножений","Делений","Время, с"];
        const header=table.createTHead().insertRow();
        for(const name of headings) {const th=document.createElement("th");th.textContent=name;header.append(th);}
        for(const [method,r] of Object.entries(rows)) {
            const row=table.insertRow();
            for(const v of [labels[method],r.visible,r.rejected,r.products,r.divisions,r.seconds.toFixed(3)]) row.insertCell().textContent=v;
        }
        report.replaceChildren(table);
    } catch(error) {report.textContent=error.message;} finally {button.disabled=false;}
};
new ResizeObserver(draw).observe(canvas);
async function start() {
    examples=await (await fetch("examples")).json();
    Object.keys(examples).forEach(k=>byId("example").add(new Option(k,k)));
    openScene(Object.values(examples)[0]);
}
start().catch(e=>byId("error").textContent=e.message);
