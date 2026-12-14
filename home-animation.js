/* Homepage-only ambient animation. No libraries, network calls, or assessment data. */
(() => {
  'use strict';
  const layer = document.getElementById('bio-background');
  const scene = document.getElementById('bio-scene');
  const canvas = document.getElementById('bio-particles');
  const button = document.getElementById('bio-motion-toggle');
  const ctx = canvas.getContext('2d');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const SPEED = 0.25;
  let home = true, paused = reduced.matches, raf = 0, last = 0, t = 0, lastScene = -1;
  let w = 1, h = 1, dpr = 1, particles = [], gl = null, program = null, uniforms = null, textureReady = false;
  const rand = (a,b) => a + Math.random()*(b-a);
  const particle = () => ({x:rand(0,w),y:rand(0,h),depth:rand(.25,1),phase:rand(0,Math.PI*2),turn:rand(.6,1.4),warm:Math.random()<.29,trail:[],age:rand(0,20)});
  function resize(){
    const r = layer.getBoundingClientRect();
    const oldW=w, oldH=h;
    w=Math.max(1,r.width);h=Math.max(1,r.height);dpr=Math.min(devicePixelRatio||1,w<680?1.5:2);
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
    if(ctx)ctx.setTransform(dpr,0,0,dpr,0,0);
    if(gl){scene.width=Math.round(w*dpr);scene.height=Math.round(h*dpr);gl.viewport(0,0,scene.width,scene.height);}
    const count=w<680?46:88;
    particles.forEach(p=>{p.x*=w/oldW;p.y*=h/oldH;p.trail=[];});
    while(particles.length<count)particles.push(particle());particles.length=count;
    drawParticles(0);drawScene();
  }
  function shader(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
  function initScene(){
    try{
      gl=scene.getContext('webgl',{alpha:false,antialias:false,preserveDrawingBuffer:false,powerPreference:'low-power'});
      if(!gl)return;
      const vs=shader(gl.VERTEX_SHADER,`attribute vec2 a;varying vec2 v;void main(){v=a*.5+.5;gl_Position=vec4(a,0.,1.);}`);
      const fs=shader(gl.FRAGMENT_SHADER,`precision mediump float;varying vec2 v;uniform sampler2D img;uniform vec2 fit;uniform float time;
      float area(vec2 p,vec2 c,vec2 r){vec2 d=(p-c)/r;return exp(-dot(d,d)*2.6);}
      void main(){vec2 p=(vec2(v.x,1.-v.y)-.5)*fit+.5;vec2 q=p;
      float a=area(p,vec2(.844,.325),vec2(.15,.24));
      vec2 d=p-vec2(.844,.325);float angle=.022*sin(time*.37);q+=a*(vec2(-d.y,d.x)*angle+vec2(.005*sin(time*.52),.006*sin(time*.43)));
      float c=area(p,vec2(.145,.87),vec2(.24,.26));q+=(p-vec2(.145,.87))*c*(.022*sin(time*.61));
      float ab=area(p,vec2(.408,.82),vec2(.065,.09));q+=ab*vec2(.007*sin(time*.47),.005*cos(time*.59));
      float ab2=area(p,vec2(.92,.67),vec2(.06,.09));q+=ab2*vec2(.005*cos(time*.49),.004*sin(time*.57));
      gl_FragColor=texture2D(img,clamp(q,0.,1.));}`);
      program=gl.createProgram();gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
      const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);const a=gl.getAttribLocation(program,'a');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
      uniforms={fit:gl.getUniformLocation(program,'fit'),time:gl.getUniformLocation(program,'time')};
      const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
      const image=new Image();image.onload=()=>{if(!gl)return;gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);textureReady=true;scene.dataset.ratio=image.width/image.height;drawScene();scene.classList.add('ready');};image.src='biomedical-bg.webp';
      scene.addEventListener('webglcontextlost',e=>{e.preventDefault();scene.classList.remove('ready');gl=null;textureReady=false;});
    }catch(e){gl=null;textureReady=false;scene.classList.remove('ready');}
  }
  function drawScene(){if(!gl||!textureReady)return;const ratio=w/h, imageRatio=Number(scene.dataset.ratio)||16/9;gl.uniform2f(uniforms.fit,Math.min(1,ratio/imageRatio),Math.min(1,imageRatio/ratio));gl.uniform1f(uniforms.time,t*SPEED);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);}
  function drawParticles(dt){
    if(!ctx)return;ctx.clearRect(0,0,w,h);
    for(const p of particles){
      if(dt){const tt=t*SPEED;const x=p.x/w,y=p.y/h;
        // Smooth time-varying velocity field; no frame-by-frame random jumps.
        const angle=p.phase+.85*Math.sin(y*5.3+tt*.17*p.turn)+.52*Math.cos(x*4.2-tt*.13);
        const speed=(4+12*p.depth)*SPEED;
        p.x+=Math.cos(angle)*speed*dt;p.y+=Math.sin(angle)*speed*dt*.8;p.age+=dt;
        if(!p.trail.length||Math.hypot(p.x-p.trail.at(-1).x,p.y-p.trail.at(-1).y)>1.3){p.trail.push({x:p.x,y:p.y});if(p.trail.length>12)p.trail.shift();}
        if(p.x< -26||p.x>w+26||p.y< -26||p.y>h+26){if(p.x< -26)p.x=w+25;else if(p.x>w+26)p.x=-25;if(p.y< -26)p.y=h+25;else if(p.y>h+26)p.y=-25;p.trail=[];}
      }
      const fade=Math.min(1,Math.max(0,Math.min(p.x+20,w+20-p.x,p.y+20,h+20-p.y)/36));
      const alpha=(.18+.40*p.depth)*fade*(.87+.13*Math.sin(p.phase+t*SPEED*.9));
      const rgb=p.warm?'255,168,105':'119,181,255';
      for(let i=1;i<p.trail.length;i++){ctx.strokeStyle=`rgba(${rgb},${alpha*.19*i/p.trail.length})`;ctx.lineWidth=.65+p.depth*.5;ctx.beginPath();ctx.moveTo(p.trail[i-1].x,p.trail[i-1].y);ctx.lineTo(p.trail[i].x,p.trail[i].y);ctx.stroke();}
      const radius=.55+p.depth*1.4;
      ctx.fillStyle=`rgba(${rgb},${alpha})`;ctx.shadowColor=`rgba(${rgb},.75)`;ctx.shadowBlur=4+p.depth*6;ctx.beginPath();ctx.arc(p.x,p.y,radius,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
    }
  }
  function tick(now){raf=0;if(!home||paused||document.hidden)return;const dt=last?Math.min(.05,(now-last)/1000):0;last=now;t+=dt;drawParticles(dt);if(now-lastScene>33){drawScene();lastScene=now;}raf=requestAnimationFrame(tick);}
  function sync(){if(raf)cancelAnimationFrame(raf);raf=0;last=0;layer.classList.toggle('inactive',!home);button.setAttribute('aria-pressed',String(paused));button.textContent=paused?'播放背景动画':'暂停背景动画';if(home&&!paused&&!document.hidden)raf=requestAnimationFrame(tick);else if(home){drawScene();drawParticles(0);}}
  button.addEventListener('click',()=>{paused=!paused;sync();});
  document.addEventListener('visibilitychange',sync);
  reduced.addEventListener('change',e=>{paused=e.matches;sync();});
  window.addEventListener('resize',resize,{passive:true});
  window.VaccineHomeMotion={setHome(value){home=Boolean(value);document.body.classList.toggle('home-active',home);sync();},speed:SPEED};
  initScene();resize();sync();
})();
