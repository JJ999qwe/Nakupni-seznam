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

// ---- proti blikání lesku: kde se sklon povrchu mění rychleji než jeden bod obrazu, tam se odlesk rozprostře; nejprudší jiskry se omezí ----
THREE.ShaderChunk.lights_physical_fragment += `
{vec3 du=dFdx(normal),dv=dFdy(normal);float al=material.roughness*material.roughness;material.roughness=sqrt(sqrt(min(1.,al*al+min(.2,.5*(dot(du,du)+dot(dv,dv))))));}`;
THREE.ShaderChunk.opaque_fragment = `outgoingLight*=min(1.,9./max(1e-4,max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b))));
` + THREE.ShaderChunk.opaque_fragment;

const NOISE = `
float h3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return n3(p)*.5+n3(p*2.03+5.)*.27+n3(p*4.1+9.)*.15+n3(p*8.3+3.)*.08;}
// n3d, fbd = totéž i se sklonem (xyz); w = velikost bodu obrazu, zrno jemnější než bod se vynechá, aby neblikalo
vec4 n3d(vec3 p){vec3 i=floor(p),f=fract(p),u=f*f*(3.-2.*f),d=6.*f*(1.-f);float a=h3(i),b=h3(i+vec3(1,0,0)),c=h3(i+vec3(0,1,0)),e=h3(i+vec3(1,1,0)),g=h3(i+vec3(0,0,1)),h=h3(i+vec3(1,0,1)),k=h3(i+vec3(0,1,1)),l=h3(i+vec3(1,1,1));
float k1=b-a,k2=c-a,k3=g-a,k4=a-b-c+e,k5=a-c-g+k,k6=a-b-g+h,k7=b+c+g+l-a-e-h-k;return vec4(d*vec3(k1+k4*u.y+k6*u.z+k7*u.y*u.z,k2+k5*u.z+k4*u.x+k7*u.z*u.x,k3+k6*u.x+k5*u.y+k7*u.x*u.y),a+k1*u.x+k2*u.y+k3*u.z+k4*u.x*u.y+k5*u.y*u.z+k6*u.z*u.x+k7*u.x*u.y*u.z);}
float bl(float w){return 1.-smoothstep(.35,1.,w);}
vec4 fbd(vec3 p,float w){vec4 s=vec4(0.,0.,0.,.5),a;float k=bl(w);if(k>0.){a=n3d(p);s+=vec4(a.xyz,a.w-.5)*(.5*k);}k=bl(w*2.03);if(k>0.){a=n3d(p*2.03+5.);s+=vec4(a.xyz*2.03,a.w-.5)*(.27*k);}k=bl(w*4.1);if(k>0.){a=n3d(p*4.1+9.);s+=vec4(a.xyz*4.1,a.w-.5)*(.15*k);}k=bl(w*8.3);if(k>0.){a=n3d(p*8.3+3.);s+=vec4(a.xyz*8.3,a.w-.5)*(.08*k);}return s;}
`;
const BUMP = `
vec3 bumpN(vec3 N,vec3 P,float h){vec3 sx=dFdx(P),sy=dFdy(P),r1=cross(sy,N),r2=cross(N,sx);float d=dot(sx,r1)*(gl_FrontFacing?1.:-1.);vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2),r=abs(d)*N-g;return dot(r,r)>1e-30?normalize(r):N;}
vec3 slope(vec3 N,vec3 g){return normalize(N-(g-N*dot(g,N)));}
`;

const uWet = { value: 0 }; // 0 sucho, 1 promoklé
// opotřebení: škrábance, rez, špína a bláto od země. o: {rust, mud (výška v m), dent, scale, grime, metal, s (povrch ze skenu), r (opakování na metr), k (hloubka reliéfu)}
const METALS = new Set(); // kovy dostanou odraz skutečné arény, viz World.setSky
function worn(m, o = {}) {
  o = Object.assign({ rust: 0, mud: .5, dent: .0012, scale: 1, grime: .5, metal: m.metalness > .5, s: '', r: 0, k: 1 }, o); const f = x => Number(x).toFixed(5); if (o.metal) METALS.add(m);
  const S0 = { ocel: 5, latka: 4.2, kuze: 5.5, nasada: 3.2, drevo: .8, omitka: .45, skala: .9, hlina: 1, krouzky: 0 }, rep = o.r || S0[o.s] || 1;
  m.onBeforeCompile = s => {
    const sc = Scan.on && o.s, bk = sc && o.bk, mail = o.s === 'krouzky', uv = mail || o.uv, st = sc && o.metal, so = sc && !o.metal; // st = plech a kroužky, so = látka, kůže, dřevo
    s.uniforms.uWet = uWet; if (bk) s.uniforms.t_rytir = { value: Scan.t['rytir' + m.userData.rt + '_n'] }; // dmg = poškození v souboji: x krev, y promáčknutí, z bláto (doplňuje knight.js); bh = výška na stojícím těle, aby ležící nebyl celý od bláta
    s.vertexShader = 'attribute vec3 dmg;attribute float bh;varying float vBH;varying vec3 vOP,vWP,vDm,vON,vAX,vAY;' + (bk ? 'varying vec2 vRU;' : '') + '\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vDm=dmg;vON=objectNormal;vOP=transformed*${f(o.scale)};${o.metal ? 'transformed-=normal*dmg.y*.011;' : ''}vec4 wq=vec4(transformed,1.);mat3 ax=mat3(modelViewMatrix);float bH=bh;${bk ? 'vRU=uv;' : ''}
      #ifdef USE_SKINNING
      vON=normal;bH=10.+position.y;wq=skinMatrix*wq;ax=ax*mat3(skinMatrix);
      #endif
      #ifdef USE_INSTANCING
      wq=instanceMatrix*wq;vOP=vOP*length(instanceMatrix[1].xyz)+instanceMatrix[3].xyz*3.;ax=ax*mat3(instanceMatrix);
      #endif
      vAX=normalize(ax[0]);vAY=normalize(ax[1]);vWP=(modelMatrix*wq).xyz;vBH=bH>5.?bH-10.:vWP.y;`);
    s.fragmentShader = 'uniform float uWet;varying float vBH;varying vec3 vOP,vWP,vDm,vON,vAX,vAY;' + (bk ? 'varying vec2 vRU;uniform sampler2D t_rytir;' : '') + NOISE + BUMP + (sc ? Scan.bind(s, st ? ['ocel_n', ...(mail ? ['krouzky_n'] : [])] : [o.s + '_n']) + TRI : '') + s.fragmentShader.replace('#include <map_fragment>', sc && mail ? '' : sc && uv && o.pl ? `vec2 wu=vMapUv,wx=dFdx(wu),wy=dFdy(wu);float pk=wu.x*${f(o.pl)},pi=floor(pk),pe=min(fract(pk),1.-fract(pk)),ps=smoothstep(0.,.045,pe);
      wu+=vec2(h3(vec3(pi,3.,1.))*3.,h3(vec3(pi,8.,2.))*5.);diffuseColor.rgb*=textureGrad(map,wu,wx,wy).rgb*(.68+.64*h3(vec3(pi,1.,5.)))*(.22+.78*ps);` : '#include <map_fragment>').replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
      float fw=max(length(dFdx(vOP)),length(dFdy(vOP)));vec4 ga=fbd(vOP*7.+2.,fw*7.),gb=fbd(vOP*38.,fw*38.);float wa=ga.w,wb=gb.w,wm=0.;${bk ? 'vec3 bk=texture2D(t_rytir,vRU).rgb;float kt=smoothstep(.95,.35,bk.b);' : ''}
      ${sc ? `vec3 tw=triW(vON),gg=vec3(0.);` : ''}
      ${st ? `vec3 q1=${o.pol ? `triC(t_ocel_n,vOP.yxz*vec3(${f(rep * .5)},${f(rep * 1.6)},${f(rep * 1.6)}),tw.yxz)` : `triC(t_ocel_n,vOP*${f(rep)},tw)`},q2=triC(t_ocel_n,vOP.zxy*${f(rep * 2.3)}+.37,tw.zxy);
      vec3 nx=dFdx(vON),ny=dFdy(vON),px=dFdx(vOP),py=dFdy(vOP);float cv=clamp((dot(nx,px)+dot(ny,py))/max(dot(px,px)+dot(py,py),1e-9)*.006*(1.-smoothstep(.004,.014,fw)),-1.,1.);${bk ? 'cv=clamp(cv-kt*.26,-1.,1.);' : ''}
      float brs=q1.r*.55+q2.r*.45,blo=q2.g*.5+q1.g*.5;
      roughnessFactor=clamp(roughnessFactor-(brs-.5)*${o.pol ? '.34' : '.42'}-(blo-.5)*${o.pol ? '.16' : '.36'}+(wa-.5)*.3,.13,1.);
      diffuseColor.rgb*=${o.pol ? '(.88+.2*wa)*(.94+.12*blo)*(.88+.24*brs)' : '(.72+.48*wa)*(.84+.32*blo)*(.92+.16*brs)'};diffuseColor.rgb*=mix(vec3(1.),vec3(.94,.97,1.03),smoothstep(.45,.62,wa));
      float wr=smoothstep(${f(1.05 - o.rust * 1.05)},${f(1.3 - o.rust * 1.05)},wa*.72+(1.-q1.b)*.34+wb*.3-max(cv,0.)*.5+max(-cv,0.)*.45);
      diffuseColor.rgb=mix(diffuseColor.rgb*(1.-.6*max(-cv,0.)),diffuseColor.rgb*1.2+.05,smoothstep(.15,.9,cv)*.7);roughnessFactor=mix(roughnessFactor,roughnessFactor*.72,smoothstep(.15,.9,cv));
      diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.045,.022,.013),vec3(.21,.095,.042),q2.b*.7+wb*.5-.1),wr*.92);metalnessFactor*=1.-wr*.88;roughnessFactor=mix(roughnessFactor,.9,wr);
      ${mail ? `vec2 mx=dFdx(vMapUv),my=dFdy(vMapUv);vec3 mp=dFdx(vViewPosition),mq=dFdy(vViewPosition);vec2 nat=vec2(length(mp*my.y-mq*mx.y)/max(1e-9,length(px*my.y-py*mx.y)),length(mq*mx.x-mp*my.x)/max(1e-9,length(py*mx.x-px*my.x)));float nk=smoothstep(1.25,1.7,max(nat.x,nat.y));
      vec3 km=texture2D(t_krouzky_n,vMapUv).rgb;if(nk>0.){vec2 nz=1.+step(1.32,nat);km=mix(km,textureGrad(t_krouzky_n,vMapUv*nz,mx*nz,my*nz).rgb,nk);} /* natažené pletivo (podpaží) dostane víc kroužků, ne delší kroužky */
      diffuseColor.rgb*=km.b*km.b*1.25;roughnessFactor=mix(1.,roughnessFactor,smoothstep(.02,.3,km.b));metalnessFactor*=smoothstep(.02,.22,km.b);` : ''}`
      : o.metal ? `float ws=mix(.25,n3(vOP*vec3(260.,18.,260.))*n3(vOP*vec3(30.,240.,30.)+7.),bl(fw*200.));
      roughnessFactor=clamp(roughnessFactor+(wa-.5)*.42+(ws-.25)*.3+(wb-.5)*.2,.14,1.);diffuseColor.rgb*=.62+.62*wa;
      float wr=smoothstep(${f(1 - o.rust)},${f(1.12 - o.rust * .7)},wa*.62+wb*.55);diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.05,.022,.012),vec3(.2,.085,.035),wb),wr);metalnessFactor*=1.-wr*.9;roughnessFactor=mix(roughnessFactor,.92,wr);`
      : `${so ? `${uv ? `vec3 km=${o.pl ? `textureGrad(t_${o.s}_n,wu,wx,wy)` : `texture2D(t_${o.s}_n,vMapUv)`}.rgb;gL=km.b;` : `tri(t_${o.s}_n,vOP*${f(rep)},tw);gg=gN;`}diffuseColor.rgb*=mix(1.,gL*2.,${{ latka: '.62', kuze: '.8', nasada: '.85', drevo: '.7', omitka: '.7', skala: '.75', hlina: '.7' }[o.s] || '.6'});${o.s === 'kuze' ? 'roughnessFactor=clamp(roughnessFactor-(gL-.45)*.9,.3,1.);' : o.s === 'nasada' ? 'roughnessFactor=clamp(roughnessFactor-(gL-.5)*.3-.12,.3,1.);' : ''}` : ''}
      diffuseColor.rgb*=mix(1.,.42+wa*.95,${f(o.grime)});diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.62,.52,.4),smoothstep(.52,.75,wb)*${f(o.grime * .7)});`}
      ${bk ? 'diffuseColor.rgb*=1.-.36*kt;' : ''}
      ${o.mud ? `wm=smoothstep(-.12,.3,(${f(o.mud)}-vBH)/${f(o.mud)}*.75+(wa-.62)*1.5+(wb-.5)*.7);float wet=smoothstep(.42,.6,n3(vOP*5.));diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.105,.074,.047),vec3(.045,.03,.02),wet),wm);metalnessFactor*=1.-wm;roughnessFactor=mix(roughnessFactor,mix(.95,.46,wet),wm);` : ''}
      ${o.metal ? 'roughnessFactor*=1.-uWet*.25*wa;' : `diffuseColor.rgb*=1.-uWet*.38;roughnessFactor*=1.-uWet*(.25+.4*wa);`}
      if(vDm.x+vDm.y+vDm.z>.004){float dk=mix(.5,n3(vOP*vec3(80.,300.,80.)),bl(fw*170.));
      ${o.metal ? 'diffuseColor.rgb=mix(diffuseColor.rgb*(1.-vDm.y*.45),vec3(.62,.62,.6),smoothstep(.58,.8,dk)*smoothstep(.12,.7,vDm.y));roughnessFactor=mix(roughnessFactor,.34,smoothstep(.5,.8,dk)*vDm.y);' : 'diffuseColor.rgb=mix(diffuseColor.rgb*(1.-vDm.y*.55),vec3(.34,.26,.17),smoothstep(.62,.8,dk)*smoothstep(.2,.8,vDm.y));'}
      float dm=smoothstep(.3,.55,vDm.z*(.45+wa));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.053,.034)*(.7+wb*.6),dm);metalnessFactor*=1.-dm;roughnessFactor=mix(roughnessFactor,.7,dm);
      float bn=mix(.5,n3(vOP*vec3(74.,11.,74.)+3.),bl(fw*60.))*.62+n3(vOP*vec3(31.,26.,31.)+8.)*.38,bl=smoothstep(.36,.47,vDm.x*(.1+1.3*bn));diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.115,.007,.005),vec3(.04,.004,.003),wb),bl*.95);metalnessFactor*=1.-bl*.9;roughnessFactor=mix(roughnessFactor,.46,bl);}`)
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight );directLight.color*=smoothstep(-.04,.16,dot(nonPerturbedNormal,directLight.direction));')) // strana odvrácená od slunce nesmí na hranách reliéfu jiskřit
      .replace('#include <aomap_fragment>', bk ? 'reflectedLight.indirectDiffuse*=mix(.25,1.,bk.b);reflectedLight.indirectSpecular*=mix(.3,1.,bk.b);reflectedLight.directSpecular*=mix(1.,smoothstep(0.,.6,bk.b),.7);' : '#include <aomap_fragment>')
      .replace('#include <normal_fragment_maps>', `${sc && m.bumpMap ? '' : '#include <normal_fragment_maps>'}
      ${so || st ? `vec3 vAZ=cross(vAX,vAY);${so && !uv ? `normal=tilt(normal,vAX*gg.x+vAY*gg.y+vAZ*gg.z,${f(o.k)}*(1.-wm*.7));` : ''}` : ''}
      ${sc && uv ? `{vec3 dx=dFdx(-vViewPosition),dy=dFdy(-vViewPosition);vec2 ux=dFdx(vMapUv),uy=dFdy(vMapUv);vec3 T=normalize(dx*uy.y-dy*ux.y),B=normalize(dy*ux.x-dx*uy.x);float sg=sign(ux.x*uy.y-uy.x*ux.y);vec2 kn=(km.xy*2.-1.)*(1.-wm*.6)*${f(o.k)};if(abs(ux.x*uy.y-uy.x*ux.y)>1e-14)normal=normalize(normal*sqrt(max(.08,1.-dot(kn,kn)))+(T*kn.x+B*kn.y)*sg);}` : ''}
      ${bk ? `{vec3 dx=dFdx(-vViewPosition),dy=dFdy(-vViewPosition);vec2 ux=dFdx(vRU),uy=dFdy(vRU);float dt=ux.x*uy.y-uy.x*ux.y;vec2 kn=(bk.xy*2.-1.)*(1.-wm*.4);if(abs(dt)>1e-16){vec3 T=normalize(dx*uy.y-dy*ux.y),B=normalize(dy*ux.x-dx*uy.x);normal=normalize(normal*sqrt(max(.05,1.-dot(kn,kn)))+(T*kn.x+B*kn.y)*sign(dt));}}` : ''}
      {vec3 gh=(ga.xyz*7.*(${f(o.dent * 4)}-vDm.y*.008)+gb.xyz*38.*(${f(o.dent)}+wm*.005))*${f(o.scale)};normal=slope(normal,vAX*gh.x+vAY*gh.y+cross(vAX,vAY)*gh.z);}
      ${st && !mail ? `normal=bumpN(normal,-vViewPosition,((q1.b-.5)*${o.pol ? '.00004' : '.00016'}-wr*(1.-q2.b)*.0012)*(1.-smoothstep(.003,.012,fw))-vDm.y*.01);` : `if(vDm.y>.004)normal=bumpN(normal,-vViewPosition,-vDm.y*.01);`}`);
  };
  m.customProgramCacheKey = () => 'worn' + Scan.on + JSON.stringify(o); return m;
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
    this.mDn = mat({ t: { value: null }, px: { value: new T.Vector2() } }, 'uniform sampler2D t;uniform vec2 px;void main(){vec3 c=vec3(0);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){vec3 q=texture2D(t,v+vec2(x,y)*px*1.5).rgb;c+=(q.r+q.g+q.b>=0.?min(q,vec3(14.)):vec3(0.))*(x==0?2.:1.)*(y==0?2.:1.);}gl_FragColor=vec4(c/16.,1.);}');
    this.u = { t: { value: this.rt.texture }, ao: { value: this.ao.texture }, b0: { value: this.bl[0].texture }, b1: { value: this.bl[1].texture }, b2: { value: this.bl[2].texture }, b3: { value: this.bl[3].texture }, b4: { value: this.bl[4].texture }, dt, ip, cw: { value: new T.Matrix4() }, px: { value: new T.Vector2() }, sd: { value: new T.Vector3() }, fc: { value: new T.Color() }, sc: { value: new T.Color() }, fd: { value: .02 }, fh: { value: .3 }, T: uTime, ex: { value: 1 }, sat: { value: .8 }, tint: { value: new T.Color(1, 1, 1) }, dof: { value: .3 }, foc: { value: new T.Vector2(9, 34) }, rnd: { value: 0 }, hurt: { value: 0 } };
    this.mOut = mat(this.u, D + NOISE + `uniform sampler2D t,ao,b0,b1,b2,b3,b4;uniform mat4 cw;uniform vec2 px;uniform vec3 sd,fc,sc,tint;uniform vec2 foc;uniform float fd,fh,T,ex,sat,dof,rnd,hurt;
      vec3 aces(vec3 c){c*=ex/.6;c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.432951)+.238081);return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c,0.,1.);}
      float fg(vec2 p,out vec3 dir){bool sky=texture2D(dt,p).x>.99999;vec3 C=cw[3].xyz,W=(cw*vec4(vp(p),1.)).xyz,D=W-C;float L=length(D);dir=D/L;if(sky)L=420.;
        float y0=C.y,y1=C.y+dir.y*L,dy=y1-y0,h=abs(dy)<.01?exp(-y0*fh):(exp(-max(y0,-2.)*fh)-exp(-max(y1,-2.)*fh))/(fh*dy);
        float wsp=.55+.9*fb(vec3(W.xz*.11+vec2(T*.12,T*.05),T*.04));if(!sky&&L>30.)L=30.+(L-30.)*.27; /* opar v dálce řidší, ať je vidět les a hrad */ return clamp(1.-exp(-fd*max(0.,L-1.5)*(h*wsp+.12)),0.,sky?.42:.97);}
      void main(){float z=texture2D(dt,v).x;vec3 P=vp(v);vec3 W=(cw*vec4(P,1.)).xyz,C=cw[3].xyz,D=W-C;float L=length(D);vec3 dir=D/L;bool sky=z>.99999;if(sky)L=420.;
      vec3 c=texture2D(t,v).rgb;if(!(c.r+c.g+c.b>=0.))c=vec3(.02);float far=smoothstep(foc.x,foc.y,L);c=mix(c,texture2D(b0,v).rgb,far*min(dof,1.)*.9);c=mix(c,texture2D(b1,v).rgb,far*max(dof-1.,0.));
      if(!sky){float a=0.,w=0.;for(int x=-1;x<=2;x++)for(int y=-1;y<=2;y++){vec2 q=v+(vec2(x,y)-.5)*px*2.;float dz=abs(vp(q).z-P.z),k=1./(.02+dz*8./max(1.,-P.z*.5));a+=texture2D(ao,q).x*k;w+=k;}a/=w;c*=mix(vec3(a),vec3(1.),a*.25)*mix(vec3(1.,.93,.86),vec3(1.),a);}
      vec3 d1;float f=fg(v,d1);if(dof>1.&&far>.05){float an=h3(vec3(gl_FragCoord.xy,3.))*6.283;for(int i=0;i<6;i++){float q=an+float(i)*2.4;f+=fg(v+vec2(cos(q),sin(q))*px*far*sqrt(float(i)+.6)*2.6,d1);}f/=7.;}float sn=max(dot(dir,sd),0.);vec3 fog=fc+sc*(pow(sn,6.)*.32+pow(sn,40.)*.5);c=mix(c,fog,f);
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
