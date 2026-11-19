class BoardRenderer {
  constructor(canvas) { this.canvas=canvas; this.ctx=canvas.getContext('2d'); this.zoom=1; this.pan={x:0,y:0}; this.rotation=0; this.mirror=false; this.mask='#176b55'; this.data=null; this.selected=null; this.bind(); }
  scale() { const d=this.data.device; return Math.min((this.canvas.width-80)/d.board_width_mm,(this.canvas.height-80)/d.board_height_mm); }
  bind() {
    this.canvas.addEventListener('wheel',e=>{e.preventDefault();this.zoom=Math.max(.35,Math.min(5,this.zoom*(e.deltaY<0?1.1:.9)));this.draw();},{passive:false});
    let drag=null;
    this.canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,pan:{...this.pan}};this.canvas.setPointerCapture(e.pointerId);});
    this.canvas.addEventListener('pointermove',e=>{if(drag){this.pan={x:drag.pan.x+e.clientX-drag.x,y:drag.pan.y+e.clientY-drag.y};this.draw();}});
    this.canvas.addEventListener('pointerup',e=>{if(!drag)return;const moved=Math.abs(e.clientX-drag.x)+Math.abs(e.clientY-drag.y);if(moved<5)this.pick(e);drag=null;});
    this.canvas.addEventListener('dblclick',()=>{this.zoom=Math.min(5,this.zoom*1.3);this.draw();});
  }
  setData(data){this.data=data;this.draw();}
  draw(){
    if(!this.data)return; const c=this.ctx,w=this.canvas.width,h=this.canvas.height,d=this.data.device,sc=this.scale(); c.clearRect(0,0,w,h);
    c.save();c.translate(w/2+this.pan.x,h/2+this.pan.y);c.rotate(this.rotation*Math.PI/180);c.scale(this.zoom*(this.mirror?-1:1),this.zoom);c.scale(sc,sc);c.translate(-d.board_width_mm/2,-d.board_height_mm/2);
    c.fillStyle=this.mask;c.strokeStyle='#9eb8a8';c.lineWidth=.25;c.beginPath();c.roundRect(0,0,d.board_width_mm,d.board_height_mm,3);c.fill();c.stroke();
    const comps=new Map(this.data.components.map(x=>[x.id,x]));
    for(const wire of this.data.schematic_wires||[]){c.strokeStyle='#d9c45a';c.lineWidth=.18;c.beginPath();c.moveTo(wire.x1,wire.y1);c.lineTo(wire.x2,wire.y2);c.stroke();}
    const padPoints=[];
    for(const p of this.data.pads||[]){const comp=comps.get(p.component_id);if(!comp)continue;const x=comp.x_mm+p.rel_x_mm,y=comp.y_mm+p.rel_y_mm;padPoints.push({p,x,y});if(p.net_id){c.fillStyle=(this.data.nets.find(n=>n.id===p.net_id)||{}).category==='ground'?'#777':'#d7bf75';c.beginPath();c.arc(x,y,Math.max(.12,p.diameter_mm/2),0,Math.PI*2);c.fill();}}
    // Ratsnest links connect consecutive visible pads sharing a net.
    const groups=new Map();for(const q of padPoints){if(!q.p.net_id)continue;if(!groups.has(q.p.net_id))groups.set(q.p.net_id,[]);groups.get(q.p.net_id).push(q);}
    c.save();c.setLineDash([.5,.5]);c.strokeStyle='rgba(235,235,190,.55)';c.lineWidth=.12;for(const a of groups.values())for(let i=1;i<a.length;i++){c.beginPath();c.moveTo(a[i-1].x,a[i-1].y);c.lineTo(a[i].x,a[i].y);c.stroke();}c.restore();
    for(const comp of this.data.components){c.save();const x=comp.x_mm,y=comp.y_mm;c.translate(x,y);c.rotate((comp.rotation_deg||0)*Math.PI/180);c.fillStyle=comp.package_type==='BGA'?'#101419':comp.package_type==='FPC'?'#c9a94a':'#39424b';c.strokeStyle=this.selected===comp.ref_des?'#ffe66d':'#c6d1da';c.lineWidth=.15;c.fillRect(-comp.width_mm/2,-comp.height_mm/2,comp.width_mm,comp.height_mm);c.strokeRect(-comp.width_mm/2,-comp.height_mm/2,comp.width_mm,comp.height_mm);c.fillStyle='#fff';c.font='1.1px sans-serif';c.fillText(comp.ref_des,-comp.width_mm/2,-comp.height_mm/2-.5);c.restore();}
    c.restore();
  }
  pick(e){
    if(!this.data)return;const rect=this.canvas.getBoundingClientRect(),sx=this.canvas.width/rect.width,sy=this.canvas.height/rect.height;
    const px=(e.clientX-rect.left)*sx-(this.canvas.width/2+this.pan.x),py=(e.clientY-rect.top)*sy-(this.canvas.height/2+this.pan.y);
    const a=-this.rotation*Math.PI/180,rx=px*Math.cos(a)-py*Math.sin(a),ry=px*Math.sin(a)+py*Math.cos(a);
    const sc=this.zoom*this.scale(), mx=this.mirror?-1:1, d=this.data.device;
    // Invert T·R·S·Mirror·Scale·Translate(-boardCenter).
    const x=rx/(sc*mx)+d.board_width_mm/2,y=ry/sc+d.board_height_mm/2;
    let target=null;for(const p of this.data.pads||[]){const comp=this.data.components.find(c=>c.id===p.component_id);if(!comp)continue;const dx=x-(comp.x_mm+p.rel_x_mm),dy=y-(comp.y_mm+p.rel_y_mm);if(Math.hypot(dx,dy)<=Math.max(.25,(p.diameter_mm||.3)/2+.15)){target={...comp,pad:p};break;}}
    if(!target)target=this.data.components.find(c=>Math.abs(x-c.x_mm)<=c.width_mm/2&&Math.abs(y-c.y_mm)<=c.height_mm/2)||null;
    if(target){this.selected=target.ref_des;this.draw();document.dispatchEvent(new CustomEvent('cad-select',{detail:target}));}
  }
  fit(){this.pan={x:0,y:0};this.zoom=1;this.draw();}
}
window.BoardRenderer=BoardRenderer;
