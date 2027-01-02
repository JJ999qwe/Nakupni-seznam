'use strict';
// Počasí a oheň: déšť kolem kamery, stříkance na zemi, blesky, koše s ohněm a jejich světla v noci.
const uGlow = { value: 0 }; // svítící okna a žhavé uhlí
const Weather = {
  init(W, low) {
    this.W = W; this.low = low; this.wet = 0; this.k = 0; this.fl = 0; this.next = 12; this.crowT = 9; const T = THREE;
    // déšť: každá kapka je tenký proužek, který se v krychli kolem kamery vrací dokola
    const n = low ? 700 : 2400, g = new T.InstancedBufferGeometry(), b = new Float32Array(n * 3); for (let i = 0; i < b.length; i++) b[i] = Math.random(); g.setAttribute('position', new T.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('b', new T.InstancedBufferAttribute(b, 3)); g.instanceCount = n;
    const u = this.u = { uT: uTime, k: { value: 0 }, c: { value: new T.Color('#c3d2de') } }, mat = (vs, fs) => new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, uniforms: u, vertexShader: vs, fragmentShader: fs + '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' });
    this.rain = new T.Mesh(g, mat(`attribute vec3 b;uniform float uT,k;varying float a;varying vec2 q;void main(){vec3 B=vec3(15.,9.,15.),v=vec3(1.1,-11.,.5)*(.85+.3*b.x);vec3 p=mod(b*B+v*uT-cameraPosition,B)-B*.5+cameraPosition;
      vec3 d=normalize(v),s=normalize(cross(d,p-cameraPosition));float L=length(p-cameraPosition);p+=d*position.y*.34+s*position.x*(.0011+L*.00042);q=position.xy;a=(p.y<.02?0.:1.)*smoothstep(.5,1.6,L)*(.1+.16*b.z)*k;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
      'uniform vec3 c;varying float a;varying vec2 q;void main(){gl_FragColor=vec4(c,a*(1.-abs(q.x))*smoothstep(0.,.3,q.y)*smoothstep(1.,.6,q.y));')); this.rain.frustumCulled = false; this.rain.visible = false; W.scene.add(this.rain);
    // stříkance
    const m = low ? 120 : 420, g2 = new T.InstancedBufferGeometry(), b2 = new Float32Array(m); for (let i = 0; i < m; i++) b2[i] = Math.random(); g2.setAttribute('position', new T.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g2.setIndex([0, 1, 2, 0, 2, 3]); g2.setAttribute('b', new T.InstancedBufferAttribute(b2, 1)); g2.instanceCount = m;
    this.spl = new T.Mesh(g2, mat(`attribute float b;uniform float uT,k;varying float a;varying vec2 q;float h(float x){return fract(sin(x*91.7)*43758.5);}void main(){float t=uT*(2.6+b)+b*31.,i=floor(t),f=fract(t);vec2 o=vec2(h(b+i*.37),h(b*3.1+i*.73))-.5;vec3 p=vec3(cameraPosition.x+o.x*13.,.005,cameraPosition.z+o.y*13.);
      vec4 e=viewMatrix*vec4(p,1.);float s=.012+f*.03;e.xy+=vec2(position.x*s,position.y*s*1.5*sin(f*3.1));q=position.xy;a=(1.-f)*.5*k;gl_Position=projectionMatrix*e;}`,
      'uniform vec3 c;varying float a;varying vec2 q;void main(){float r=abs(q.x);gl_FragColor=vec4(c,a*smoothstep(1.,.75,r)*(.3+.7*smoothstep(.35,.8,r))*(1.-q.y));')); this.spl.frustumCulled = false; this.spl.visible = false; W.scene.add(this.spl);
    // koše s ohněm na okraji kolbiště
    const F = this.fires = new T.Group(); W.scene.add(F); const iron = worn(std('#3a3634', 1, .7), { rust: .6, mud: .25, s: 'ocel', r: 3 }), coal = new T.MeshStandardMaterial({ color: '#1a1210', roughness: 1, emissive: '#ff5a14', emissiveIntensity: 2.2 }), P = this.fp = [];
    const bask = merge([...Array(9)].map((_, i) => { const a = i / 9 * 6.283; return new T.CylinderGeometry(.009, .009, .3, 5).toNonIndexed().rotateZ(-.32).translate(.17, .15, 0).rotateY(a); }).concat([[.13, 0], [.175, .15], [.22, .29]].map(([r, y]) => new T.TorusGeometry(r, .011, 5, 20).rotateX(1.5708).translate(0, y, 0).toNonIndexed()), [...Array(3)].map((_, i) => new T.CylinderGeometry(.014, .018, 1.12, 6).rotateZ(.2).translate(-.1, -.54, 0).rotateY(i * 2.094).toNonIndexed())));
    const I = W.inst(F), at = i => { const a = .785 + i * 1.5708; return [Math.sin(a) * 10.15, 1.08, Math.cos(a) * 10.15]; }; I(bask, iron, 4, (o, i) => { o.position.set(...at(i)); o.rotation.y = i; }); I(new T.DodecahedronGeometry(.07, 0), coal, 28, (o, i) => { const p = at(i % 4); o.position.set(p[0] + rand(-.1, .1), p[1] + rand(.05, .2), p[2] + rand(-.1, .1)); o.rotation.set(i, i * 2, 0); }, false);
    for (let i = 0; i < 4; i++) P.push([...at(i), 1]); this.flame(F, P);
    this.lights = P.slice(0, low ? 2 : 4).map((p, i) => { const l = new T.PointLight('#ffb478', 0, 30, 1.9); l.position.set(p[0] * .93, 2.05, p[2] * .93); if (low && i) l.position.set(P[2][0] * .93, 2.05, P[2][2] * .93); l.visible = false; W.scene.add(l); return l; });
  },
  flame(group, P) { // plameny: šum stoupající vzhůru na ploše otočené ke kameře; P = [x, y, z, velikost]
    const T = THREE, g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('p', new T.InstancedBufferAttribute(new Float32Array(P.flat()), 4)); g.instanceCount = P.length;
    const m = new T.Mesh(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { uT: uTime }, vertexShader: 'attribute vec4 p;varying vec2 q;varying float s;void main(){vec4 e=viewMatrix*modelMatrix*vec4(p.xyz,1.);e.xy+=vec2(position.x*.3,position.y*.95)*p.w;q=position.xy;s=p.x*3.+p.z;gl_Position=projectionMatrix*e;}',
      fragmentShader: `uniform float uT;varying vec2 q;varying float s;${NOISE}void main(){float t=uT*1.7+s;vec2 w=q;w.x+=(n3(vec3(q.x*2.,q.y*3.-t*2.4,t*.4+s))-.5)*1.1*q.y;float n=fb(vec3(w.x*2.2,q.y*2.3-t*2.2,t*.5+s));float sh=1.-abs(w.x)*(1.15+q.y*1.5);float f=smoothstep(.12,.62,sh*(1.12-q.y*.85)+(n-.52)*1.25)*smoothstep(1.,.65,q.y)*smoothstep(0.,.06,q.y);
        vec3 c=mix(vec3(1.5,.18,.015),vec3(5.,1.7,.2),f);c=mix(c,vec3(8.,5.,1.8),smoothstep(.75,1.,f)*(1.-q.y));gl_FragColor=vec4(c*f,f);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` })); m.frustumCulled = false; group.add(m); return m;
  },
  set(s, stone) {
    this.wet = s.wet || 0; this.s = s; uWet.value = this.wet; uGlow.value = s.glow || 0; const lit = s.fire || 0; this.lit = lit; this.fires.visible = stone || lit > 0; this.lights.forEach(l => { l.visible = lit > 0; }); this.fl = 0; this.next = rand(7, 14);
    this.u.k.value = this.wet; this.rain.visible = this.spl.visible = this.wet > 0; this.u.c.value.set(s.fog).lerp(new THREE.Color('#ffffff'), .35);
    Snd.place(stone); Snd.ambient({ crowd: this.wet ? .075 : .1, wind: s.star ? .035 : this.wet ? .07 : .05, rain: this.wet * .34, fire: lit ? .12 * lit + .03 : stone ? .04 : 0 });
  },
  update(dt) {
    const s = this.s, W = this.W; if (!s) return; const T0 = uTime.value;
    if (this.lit) this.lights.forEach((l, i) => { l.intensity = (this.low ? 85 : 52) * this.lit * (.86 + .09 * Math.sin(T0 * 11 + i * 2) + .07 * Math.sin(T0 * 23.7 + i * 5) + .05 * Math.sin(T0 * 5.1 + i)); });
    if (this.fires.visible && Math.random() < dt * 7) { const p = pick(this.fp); W.emit(new V3(p[0], p[1] + .3, p[2]), new V3(rand(-.2, .2), 1, rand(-.2, .2)), 1, 'ember'); }
    if (this.wet) { // blesk a po chvíli hrom
      if ((this.next -= dt) < 0) { this.next = rand(14, 32); this.fl = REDUCED ? 0 : 1; Snd.thunder(rand(.5, 2)); }
      if (this.fl > 0) { this.fl = Math.max(0, this.fl - dt * 2.6); const q = this.fl * this.fl * (this.fl > .55 && this.fl < .7 ? .4 : 1); W.hemi.intensity = (this.low ? s.amb + .5 : s.amb) + q * 2.2; if (!this.low) Post.u.ex.value = s.ex * (1 + q * .35); }
    } else if ((this.crowT -= dt) < 0) { this.crowT = rand(9, 26); if (!s.star) Snd.crow(); }
  }
};
