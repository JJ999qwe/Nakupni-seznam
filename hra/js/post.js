'use strict';
// Obraz: měkké stíny, opotřebení materiálů, výšková mlha, zastínění koutů (AO), záře a barevné ladění.

// ---- měkké stíny: okraj se rozostřuje se vzdáleností od toho, co stín vrhá ----
THREE.ShaderChunk.shadowmap_pars_fragment = THREE.ShaderChunk.shadowmap_pars_fragment.replace('#if defined( SHADOWMAP_TYPE_PCF )', `#if defined( SHADOWMAP_TYPE_PCF_SOFT )
  float ign = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) ) ) * 6.2831853;
  float bs = 0., bn = 0.;
  for ( int i = 0; i < 9; i ++ ) { float r = sqrt( ( float( i ) + .5 ) / 9. ) * .009, a = float( i ) * 2.39996 + ign; float d = unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + vec2( cos( a ), sin( a ) ) * r ) ); if ( d < shadowCoord.z - .0004 ) { bs += d; bn += 1.; } }
  if ( bn > 0. ) { float pen = clamp( ( shadowCoord.z - bs / bn ) * 69. * shadowRadius * .0022, .0007, .011 ); shadow = 0.;
    for ( int i = 0; i < 24; i ++ ) { float r = sqrt( ( float( i ) + .5 ) / 24. ) * pen, a = float( i ) * 2.39996 + ign; shadow += clamp( ( unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + vec2( cos( a ), sin( a ) ) * r ) ) - shadowCoord.z ) * 1400. + 1., 0., 1. ); } shadow /= 24.; }
#elif defined( SHADOWMAP_TYPE_PCF )`);

const NOISE = `
float h3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return n3(p)*.5+n3(p*2.03+5.)*.27+n3(p*4.1+9.)*.15+n3(p*8.3+3.)*.08;}
`;
const BUMP = `
vec3 bumpN(vec3 N,vec3 P,float h){vec3 sx=dFdx(P),sy=dFdy(P),r1=cross(sy,N),r2=cross(N,sx);float d=dot(sx,r1)*(gl_FrontFacing?1.:-1.);vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(abs(d)*N-g);}
`;

const uWet = { value: 0 }; // 0 sucho, 1 promoklé
// opotřebení: škrábance, rez, špína a bláto od země. o: {rust, mud (výška v m), dent, scale, grime, metal}
function worn(m, o = {}) {
  o = Object.assign({ rust: 0, mud: .5, dent: .0012, scale: 1, grime: .5, metal: m.metalness > .5 }, o); const f = x => Number(x).toFixed(5);
  m.onBeforeCompile = s => {
    s.uniforms.uWet = uWet; // dmg = poškození v souboji: x krev, y promáčknutí, z bláto (doplňuje knight.js)
    s.vertexShader = 'attribute vec3 dmg;varying vec3 vOP,vWP,vDm;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vDm=dmg;vOP=transformed*${f(o.scale)}+vec3(modelMatrix[0].x*0.,0.,0.);${o.metal ? 'transformed-=normal*dmg.y*.011;' : ''}vec4 wq=vec4(transformed,1.);
      #ifdef USE_INSTANCING
      wq=instanceMatrix*wq;vOP+=instanceMatrix[3].xyz*3.;
      #endif
      vWP=(modelMatrix*wq).xyz;`);
    s.fragmentShader = 'uniform float uWet;varying vec3 vOP,vWP,vDm;' + NOISE + BUMP + s.fragmentShader.replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
      float wa=fb(vOP*7.+2.),wb=fb(vOP*38.),wm=0.;
      ${o.metal ? `float ws=n3(vOP*vec3(260.,18.,260.))*n3(vOP*vec3(30.,240.,30.)+7.);
      roughnessFactor=clamp(roughnessFactor+(wa-.5)*.42+(ws-.25)*.3+(wb-.5)*.2,.14,1.);diffuseColor.rgb*=.62+.62*wa;
      float wr=smoothstep(${f(1 - o.rust)},${f(1.12 - o.rust * .7)},wa*.62+wb*.55);diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.05,.022,.012),vec3(.2,.085,.035),wb),wr);metalnessFactor*=1.-wr*.9;roughnessFactor=mix(roughnessFactor,.92,wr);`
      : `diffuseColor.rgb*=mix(1.,.42+wa*.95,${f(o.grime)});diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.62,.52,.4),smoothstep(.52,.75,wb)*${f(o.grime * .7)});`}
      ${o.mud ? `wm=smoothstep(-.12,.3,(${f(o.mud)}-vWP.y)/${f(o.mud)}*.75+(wa-.62)*1.5+(wb-.5)*.7);float wet=smoothstep(.42,.6,n3(vWP*5.));diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.105,.074,.047),vec3(.045,.03,.02),wet),wm);metalnessFactor*=1.-wm;roughnessFactor=mix(roughnessFactor,mix(.95,.42,wet),wm);` : ''}
      ${o.metal ? 'roughnessFactor*=1.-uWet*.25*wa;' : `diffuseColor.rgb*=1.-uWet*.38;roughnessFactor*=1.-uWet*(.25+.4*wa);`}
      if(vDm.x+vDm.y+vDm.z>.004){float dk=n3(vOP*vec3(95.,420.,95.));
      ${o.metal ? 'diffuseColor.rgb=mix(diffuseColor.rgb*(1.-vDm.y*.45),vec3(.62,.62,.6),smoothstep(.58,.8,dk)*smoothstep(.12,.7,vDm.y));roughnessFactor=mix(roughnessFactor,.34,smoothstep(.5,.8,dk)*vDm.y);' : 'diffuseColor.rgb=mix(diffuseColor.rgb*(1.-vDm.y*.55),vec3(.34,.26,.17),smoothstep(.62,.8,dk)*smoothstep(.2,.8,vDm.y));'}
      float dm=smoothstep(.3,.55,vDm.z*(.45+wa));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.053,.034)*(.7+wb*.6),dm);metalnessFactor*=1.-dm;roughnessFactor=mix(roughnessFactor,.7,dm);
      float bn=n3(vOP*vec3(74.,11.,74.)+3.)*.62+n3(vOP*vec3(31.,26.,31.)+8.)*.38,bl=smoothstep(.36,.47,vDm.x*(.1+1.3*bn));diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.115,.007,.005),vec3(.04,.004,.003),wb),bl*.95);metalnessFactor*=1.-bl*.9;roughnessFactor=mix(roughnessFactor,.46,bl);}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      normal=bumpN(normal,-vViewPosition,wa*${f(o.dent * 4)}+wb*${f(o.dent)}+wm*wb*.006-vDm.y*(.006+.008*wa));`);
  };
  m.customProgramCacheKey = () => 'worn' + JSON.stringify(o); return m;
}

// ---- závěrečné zpracování obrazu ----
const Post = {
  init(r) {
    this.r = r; const T = THREE, half = { type: T.HalfFloatType, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false };
    this.cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.quad = new T.Mesh(new T.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.sc = new T.Scene(); this.sc.add(this.quad);
    this.rt = new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, samples: 4, depthTexture: new T.DepthTexture(4, 4, T.UnsignedIntType) }); this.ao = new T.WebGLRenderTarget(4, 4, { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false }); this.bl = [0, 1, 2, 3, 4].map(() => new T.WebGLRenderTarget(4, 4, half));
    const V = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}', mat = (u, f) => new T.ShaderMaterial({ uniforms: u, vertexShader: V, fragmentShader: 'varying vec2 v;' + f, depthTest: false, depthWrite: false, toneMapped: false });
    const D = 'uniform sampler2D dt;uniform mat4 ip;vec3 vp(vec2 u){vec4 p=ip*vec4(u*2.-1.,texture2D(dt,u).x*2.-1.,1.);return p.xyz/p.w;}'; const dt = { value: this.rt.depthTexture }, ip = { value: new T.Matrix4() };
    this.mAO = mat({ dt, ip, px: { value: new T.Vector2() }, pr: { value: 1 } }, D + `uniform vec2 px;uniform float pr;void main(){vec3 p=vp(v);if(p.z<-60.){gl_FragColor=vec4(1);return;}
      vec3 a=vp(v+vec2(px.x,0.))-p,b=p-vp(v-vec2(px.x,0.)),c=vp(v+vec2(0.,px.y))-p,d=p-vp(v-vec2(0.,px.y));vec3 N=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));
      float R=min(.42,-p.z*.22),s=0.,g=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))*6.2832;for(int i=0;i<14;i++){float r=(float(i)+.6)/14.,q=float(i)*2.39996+g;vec2 o=vec2(cos(q),sin(q))*r*R*pr/-p.z*.5;vec3 e=vp(v+o*vec2(px.x/px.y,1.))-p;float l=length(e);s+=max(0.,dot(N,e/max(l,1e-4))-.12)*smoothstep(R*1.6,R*.3,l);}
      gl_FragColor=vec4(pow(clamp(1.-s/14.*2.2,0.,1.),1.15));}`);
    this.mDn = mat({ t: { value: null }, px: { value: new T.Vector2() } }, 'uniform sampler2D t;uniform vec2 px;void main(){vec3 c=vec3(0);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)c+=min(texture2D(t,v+vec2(x,y)*px*1.5).rgb,vec3(14.))*(x==0?2.:1.)*(y==0?2.:1.);gl_FragColor=vec4(c/16.,1.);}');
    this.u = { t: { value: this.rt.texture }, ao: { value: this.ao.texture }, b0: { value: this.bl[0].texture }, b1: { value: this.bl[1].texture }, b2: { value: this.bl[2].texture }, b3: { value: this.bl[3].texture }, b4: { value: this.bl[4].texture }, dt, ip, cw: { value: new T.Matrix4() }, px: { value: new T.Vector2() }, sd: { value: new T.Vector3() }, fc: { value: new T.Color() }, sc: { value: new T.Color() }, fd: { value: .02 }, fh: { value: .3 }, T: uTime, ex: { value: 1 }, sat: { value: .8 }, tint: { value: new T.Color(1, 1, 1) }, dof: { value: .5 }, rnd: { value: 0 }, hurt: { value: 0 } };
    this.mOut = mat(this.u, D + NOISE + `uniform sampler2D t,ao,b0,b1,b2,b3,b4;uniform mat4 cw;uniform vec2 px;uniform vec3 sd,fc,sc,tint;uniform float fd,fh,T,ex,sat,dof,rnd,hurt;
      vec3 aces(vec3 c){c*=ex/.6;c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.432951)+.238081);return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c,0.,1.);}
      void main(){float z=texture2D(dt,v).x;vec3 P=vp(v);vec3 W=(cw*vec4(P,1.)).xyz,C=cw[3].xyz,D=W-C;float L=length(D);vec3 dir=D/L;bool sky=z>.99999;if(sky)L=420.;
      vec3 c=texture2D(t,v).rgb;float far=smoothstep(9.,34.,L)*dof;c=mix(c,texture2D(b0,v).rgb,far*.9);
      if(!sky){float a=0.,w=0.;for(int x=-1;x<=2;x++)for(int y=-1;y<=2;y++){vec2 q=v+(vec2(x,y)-.5)*px*2.;float dz=abs(vp(q).z-P.z),k=1./(.02+dz*8./max(1.,-P.z*.5));a+=texture2D(ao,q).x*k;w+=k;}a/=w;c*=mix(vec3(a),vec3(1.),a*.25)*mix(vec3(1.,.93,.86),vec3(1.),a);}
      float y0=C.y,y1=C.y+dir.y*L,dy=y1-y0,h=abs(dy)<.01?exp(-y0*fh):(exp(-max(y0,-2.)*fh)-exp(-max(y1,-2.)*fh))/(fh*dy);
      float wsp=.55+.9*fb(vec3(W.xz*.11+vec2(T*.12,T*.05),T*.04));float f=1.-exp(-fd*max(0.,L-1.5)*(h*wsp+.12));float sn=max(dot(dir,sd),0.);vec3 fog=fc+sc*(pow(sn,6.)*.32+pow(sn,40.)*.5);c=mix(c,fog,clamp(f,0.,sky?.42:.97));
      vec3 bl=texture2D(b1,v).rgb*.3+texture2D(b2,v).rgb*.3+texture2D(b3,v).rgb*.25+texture2D(b4,v).rgb*.15;c=mix(c,bl,.085);
      c=aces(c);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,sat*(1.-hurt*.7));c*=mix(vec3(.93,.98,1.06),tint,smoothstep(0.,.55,l));c=mix(c,c*c*(3.-2.*c),.2);
      vec2 q=v-.5;c*=1.-dot(q,q)*.24;c=mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));c+=(h3(vec3(gl_FragCoord.xy,rnd))-.5)*.035;gl_FragColor=vec4(c,1.);}`);
  },
  size(w, h, pr) { const W = Math.max(2, w * pr | 0), H = Math.max(2, h * pr | 0); this.rt.setSize(W, H); this.ao.setSize(W >> 1, H >> 1); this.bl.forEach((b, i) => b.setSize(Math.max(2, W >> i + 1), Math.max(2, H >> i + 1))); this.u.px.value.set(1 / W, 1 / H); this.mAO.uniforms.px.value.set(2 / W, 2 / H); },
  pass(m, t) { this.quad.material = m; this.r.setRenderTarget(t); this.r.render(this.sc, this.cam); },
  render(scene, cam) {
    const r = this.r, u = this.u; r.setRenderTarget(this.rt); r.render(scene, cam); u.ip.value.copy(cam.projectionMatrixInverse); u.cw.value.copy(cam.matrixWorld); u.rnd.value = Math.random() * 97; this.mAO.uniforms.pr.value = cam.projectionMatrix.elements[5];
    this.pass(this.mAO, this.ao); let t = this.rt; for (const b of this.bl) { this.mDn.uniforms.t.value = t.texture; this.mDn.uniforms.px.value.set(1 / t.width, 1 / t.height); this.pass(this.mDn, b); t = b; } this.pass(this.mOut, null);
  }
};
