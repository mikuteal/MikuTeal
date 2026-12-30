/* A tiny 3D renderer for pixel art: chibi Miku and a leek.
   Build:  cc -O2 -o miku3d miku3d.c -lm
   Run:    ./miku3d dance|sing|leek > frames.rgba   (frames stacked top to bottom)
         ./miku3d stick SIZE LEVEL > frames.rgba   (SIZE 0 far, 1 near; LEVEL 0 quiet to 4 busy) */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } V;
static V v(float x, float y, float z) { return (V){x, y, z}; }
static V add(V a, V b) { return v(a.x+b.x, a.y+b.y, a.z+b.z); }
static V sub(V a, V b) { return v(a.x-b.x, a.y-b.y, a.z-b.z); }
static V mul(V a, float s) { return v(a.x*s, a.y*s, a.z*s); }
static float dot(V a, V b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
static float len(V a) { return sqrtf(dot(a, a)); }
static V norm(V a) { return mul(a, 1/len(a)); }
static float clampf(float x, float a, float b) { return x<a?a:x>b?b:x; }
static V ry(V p, float a) { float c=cosf(a), s=sinf(a); return v(c*p.x+s*p.z, p.y, -s*p.x+c*p.z); }
static V rx(V p, float a) { float c=cosf(a), s=sinf(a); return v(p.x, c*p.y-s*p.z, s*p.y+c*p.z); }
static V rz(V p, float a) { float c=cosf(a), s=sinf(a); return v(c*p.x-s*p.y, s*p.x+c*p.y, p.z); }
static float ellipsoid(V p, V r) {
  float k0=len(v(p.x/r.x,p.y/r.y,p.z/r.z)), k1=len(v(p.x/(r.x*r.x),p.y/(r.y*r.y),p.z/(r.z*r.z)));
  return k1<1e-5f ? -r.y : k0*(k0-1)/k1;
}
static float box(V p, V b, float r) {
  V q=v(fabsf(p.x)-b.x+r, fabsf(p.y)-b.y+r, fabsf(p.z)-b.z+r);
  V m=v(fmaxf(q.x,0),fmaxf(q.y,0),fmaxf(q.z,0));
  return len(m)+fminf(fmaxf(q.x,fmaxf(q.y,q.z)),0)-r;
}
/* capsule with two radii; *h is the position along it */
static float cone(V p, V a, V b, float ra, float rb, float *h) {
  V pa=sub(p,a), ba=sub(b,a); float t=clampf(dot(pa,ba)/dot(ba,ba),0,1);
  if (h) *h=t;
  return (len(sub(pa,mul(ba,t)))-(ra+(rb-ra)*t))*.85f;
}
static float smin(float a, float b, float k) { float h=clampf(.5f+.5f*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h); }

enum { NONE, SKIN, HAIR, BLACK, PINK, SHIRT, TEAL, BOOT, EYE, EYED, WHITE, MOUTH, BLUSH, METAL, COLLAR, EYEL, LEEKW, LEEKG, LEEKD, GLOW, CORE };
static const unsigned char PAL[][3][3] = { /* shadow, middle, light */
 [SKIN]={{232,166,152},{255,216,198},{255,234,222}}, [HAIR]={{22,133,146},{49,190,186},{104,226,214}},
 [BLACK]={{34,38,58},{50,57,82},{78,88,120}}, [PINK]={{178,38,112},{232,72,159},{255,128,190}},
 [SHIRT]={{132,146,166},{186,199,212},{226,234,240}}, [TEAL]={{22,133,146},{49,190,186},{104,226,214}},
 [BOOT]={{34,38,58},{50,57,82},{78,88,120}}, [EYE]={{24,120,136},{33,160,164},{33,160,164}},
[COLLAR]={{128,138,168},{164,174,202},{194,203,226}},
 [EYEL]={{112,232,220},{112,232,220},{112,232,220}},
 [EYED]={{18,42,72},{18,42,72},{18,42,72}}, [WHITE]={{255,255,255},{255,255,255},{255,255,255}},
 [MOUTH]={{176,38,84},{200,48,96},{200,48,96}}, [BLUSH]={{246,150,160},{255,168,176},{255,168,176}},
 [METAL]={{96,108,132},{150,163,184},{214,224,236}}, [LEEKW]={{176,212,184},{226,246,226},{255,255,255}},
 [LEEKG]={{24,122,88},{39,180,124},{110,220,150}}, [LEEKD]={{16,92,74},{28,142,100},{58,180,124}},
 [GLOW]={{49,214,206},{49,214,206},{49,214,206}}, [CORE]={{222,255,250},{222,255,250},{222,255,250}} };
static const unsigned char LINE[3]={16,44,64};

#define BODY .66f
#define LIFT -.02f   /* a tiny neck: the shoulders sit just under the chin */
#define FLOOR -2.44f
#define NECK -.8f
static int mode, size, level; /* mode: 0 dance, 1 sing, 2 leek, 3 light stick */
static float shift, squash=1, drag, cheeks; /* step to the side, squash and stretch, hair lagging behind a spin */
static float yaw, bob, tilt, hyaw, lift, swing, mouth, blink;
static float armA[2], armF[2], armB[2], legs[2];
static V tailP[2][5]; static V elbow[2], hand[2], shoulder[2];
static const float tailR[5]={.27f,.45f,.52f,.41f,.08f};

static float ramp(float t, float a, float b) { t=clampf((t-a)/(b-a),0,1); return t*t*(3-2*t); }
static void pose(float t) {
  const float P=6.2831853f; float beat=sinf(P*t*4);
  bob=.09f*fabsf(sinf(P*t*4)); blink=0; legs[0]=legs[1]=0; hyaw=0;
  shift=0; squash=1; drag=0; cheeks=0;
  if (mode==0) {
    /* groove (0-.5), wind up (.5-.57), jump and spin (.57-.8), land and pose (.8-1) */
    float groove=ramp(t,0,.06f)*(1-ramp(t,.44f,.52f)), wind=ramp(t,.48f,.57f)*(1-ramp(t,.57f,.63f));
    float air=clampf((t-.57f)/.23f,0,1), jump=4*air*(1-air), turn=ramp(t,.57f,.81f), speed=turn*(1-turn)*4;
    float land=ramp(t,.79f,.82f)*(1-ramp(t,.82f,.88f)), cheer=ramp(t,.8f,.86f)*(1-ramp(t,.94f,1)); cheeks=cheer;
    float beat2=sinf(P*t*6), sway=sinf(P*t*6-1.57f)*groove; if (t>.5f) sway=0;
    shift=.16f*sway; yaw=.32f*sway-.4f*ramp(t,.48f,.57f)+(P+.4f)*turn; hyaw=.12f*sway+.3f*speed;
    tilt=-.12f*sway+.1f*cheer; swing=-.16f*sway; lift=.12f+.85f*speed; drag=.55f*speed;
    bob=.1f*fabsf(beat2)*groove+.42f*jump+.05f*cheer*fabsf(sinf(P*t*8));
    squash=1-.1f*wind-.1f*land+.05f*jump-.03f*groove*(1-fabsf(beat2));
    for (int i=0;i<2;i++) { float s=i?1:-1, up=.5f+.5f*s*sway;   /* one hand up, one hand out */
      float g=.6f+1.1f*up, k=1.45f, c=2.25f;
      armA[i]=g*(1-ramp(t,.46f,.55f))+.7f*ramp(t,.46f,.55f)*(1-ramp(t,.57f,.64f))+k*ramp(t,.57f,.64f)*(1-ramp(t,.77f,.84f))+c*ramp(t,.77f,.84f)*(1-ramp(t,.94f,1))+1.15f*ramp(t,.94f,1);
      armB[i]=.35f*groove+.45f*cheer; armF[i]=.3f*groove+.35f*wind;
      legs[i]=.26f*fmaxf(0,-s*sway)+(i?.0f:.4f)*jump; }
    mouth=.35f+.35f*fabsf(beat2)*groove+.5f*cheer+.4f*jump; blink=cheer>.5f||(t>.22f&&t<.245f);
  } else {
    float w=sinf(P*t*2); yaw=.38f*sinf(P*t); tilt=.1f*w; lift=.08f; swing=.12f*w; hyaw=-.12f*sinf(P*t);
    for (int i=0;i<2;i++) armA[i]=armB[i]=armF[i]=0; /* both arms are placed below */
    legs[0]=fmaxf(0,w)*.15f; legs[1]=fmaxf(0,-w)*.15f; mouth=.55f+.45f*beat; if (t>.7f&&t<.76f) blink=1;
  }
  for (int i=0;i<2;i++) { float s=i?1:-1; shoulder[i]=v(s*.33f,-1.24f,0);
    V d=v(s*sinf(armA[i]),-cosf(armA[i]),armF[i]); elbow[i]=add(shoulder[i],mul(norm(d),.52f));
    float a=armA[i]+armB[i]; V e=v(s*sinf(a),-cosf(a),armF[i]+.25f); hand[i]=add(elbow[i],mul(norm(e),.68f));
    if (cheeks>0) { /* hands to the cheeks */ V e2=v(s*.8f,-1.62f,.45f), h2=v(s*1.25f,-1.08f,1.15f);
      elbow[i]=add(mul(elbow[i],1-cheeks),mul(e2,cheeks)); hand[i]=add(mul(hand[i],1-cheeks),mul(h2,cheeks)); }
    if (mode==1&&i==0) { /* waves beside her face, in front of the hair */
      float a=.55f+.4f*sinf(P*t*4); elbow[0]=v(-1.2f,-1.62f,.6f); hand[0]=add(elbow[0],v(-.72f*sinf(a),.72f*cosf(a),.35f)); }
    if (mode==1&&i==1) { elbow[1]=v(1.0f,-1.6f,.75f); hand[1]=v(.74f,-1.5f,1.55f); }
    float k=lift, q=swing;
    tailP[i][0]=v(s*1.12f,.52f,-.12f);
    tailP[i][1]=v(s*(1.66f+.2f*k)+q*.3f,.42f+.25f*k,-.2f);
    tailP[i][2]=v(s*(2.02f+.4f*k)+q*.8f,-.4f+.55f*k,-.25f);
    tailP[i][3]=v(s*(2.02f+.65f*k)+q*1.3f,-1.1f+.85f*k,-.3f);
    tailP[i][4]=v(s*(1.7f+1.05f*k)+q*1.8f,-1.95f+1.35f*k,-.3f); }
}
static float D; static int M; static V HP;
static void put(float d, int m) { if (d<D) { D=d; M=m; } }
static void leek(V p) {
  float h; float d=cone(p,v(0,-.72f,0),v(0,.42f,0),.5f,.42f,&h); int m=h>.8f?LEEKG:LEEKW;
  if (h>.6f&&m==LEEKW&&((int)floorf(atan2f(p.z,p.x)*3+20)&1)) m=LEEKG;
  float x=fabsf(p.x)-.2f, y=p.y+.32f;
  if (p.z>0) { if (blink>0?fabsf(x)<.09f&&fabsf(y)<.03f:x*x/.0064f+y*y/.0169f<1) m=EYED;
    if (fabsf(x-.12f)<.06f&&fabsf(y+.2f)<.04f) m=BLUSH; if (fabsf(p.x)<.06f&&fabsf(y+.16f)<.04f) m=MOUTH; }
  put(d,m);
  for (int i=0;i<4;i++) { V q=ry(p,i*1.5708f+.6f); float k=i&1?1.2f:1;
    float a=cone(q,v(.08f,.4f,0),v(.42f,.95f*k,0),.27f,.27f,0), b=cone(q,v(.42f,.95f*k,0),v(.88f,1.2f*k,0),.27f,.06f,0);
    put(smin(a,b,.12f), i&1?LEEKG:LEEKD); }
}
/* A light stick held up by someone in the dark: a stiff rod that swings around a point below it. */
static float wave;
static void stick(V p) {
  V d=v(sinf(wave),cosf(wave),0); float t, c=cone(p,mul(d,.6f),mul(d,1.5f+.3f*level),.24f,.24f,&t);
  put(c,fabsf(dot(p,v(d.y,-d.x,0)))<.1f?CORE:GLOW);
}
static float scene(V p) {
  D=1e9f; M=NONE;
  if (mode==3) { stick(p); return D; }
  if (mode==2) { p.y-=bob; leek(ry(rz(p,-tilt),-yaw)); return D; }
  p.y-=bob; p.x-=shift; p.y=(p.y-FLOOR)/squash+FLOOR; p=ry(p,-yaw);
  /* head: turns and tilts around the neck */
  V h=p; h.y+=1; h=ry(rz(h,-tilt),-hyaw); h.y-=1; HP=h;
  float face=ellipsoid(h,v(1.04f,.9f,.93f)); put(face,SKIN);
  float hair=ellipsoid(sub(h,v(0,.1f,-.06f)),v(1.17f,1.08f,1.12f));
  hair=fmaxf(hair,-.78f-h.y);                                 /* trimmed so the neck shows */
  float ax=fabsf(h.x), zig=fabsf(fmodf(h.x*2.1f+10.25f,1)-.5f)*.5f;
  float line=.1f+zig-ax*ax*.16f;                              /* fringe */
  float cut=fmaxf(fmaxf(h.y-line,ax-.86f),.12f-h.z);            /* opening for the face */
  put(fmaxf(hair,-cut)*.8f,HAIR);
  put(cone(v(ax,h.y,h.z),v(.93f,.1f,.42f),v(.9f,-1.05f,.42f),.17f,.05f,0),HAIR); /* side locks */
  float tw=1e9f; V th=ry(h,drag);
  for (int i=0;i<2;i++) { V q=v(h.x-(i?1:-1)*1.16f,h.y-.62f,h.z+.1f); q=rz(q,(i?1:-1)*.35f);
    put(box(q,v(.2f,.38f,.3f),.04f), fabsf(q.y)<.25f&&(fabsf(q.x)<.1f||fabsf(q.z)<.2f)?PINK:BLACK);
    put(ellipsoid(v(h.x-(i?1:-1)*1.12f,h.y+.12f,h.z-.05f),v(.13f,.26f,.24f)),BLACK);
    for (int k=0;k<4;k++) { float d=cone(k?th:h,k?tailP[i][k]:tailP[i][0],k?tailP[i][k+1]:ry(tailP[i][1],-drag),tailR[k],tailR[k+1],0); tw=k||i?smin(tw,d,.12f):d; } }
  put(tw,HAIR);
  /* body: modelled at normal size, then shrunk towards the neck to make her chibi */
  V w=p; float headD=D; int headM=M; D=1e9f; M=NONE; p=v(p.x/BODY,(p.y-LIFT-NECK)/BODY+NECK,p.z/BODY);
  float t;
  /* shirt: gently narrower at the waist, and its straight edge hangs over the skirt */
  int fr=p.z>.05f; float rr=len(v(p.x,0,p.z)), down=clampf((-1.2f-p.y)/.8f,0,1), waist=.3f-.36f*down+.46f*down*down;
  float b=fmaxf(fmaxf((rr-waist)*.8f,p.y+1.12f+rr*.35f),-1.98f-p.y);
  put(b, p.y<-1.9f?TEAL:fr&&fabsf(p.x)<.035f+.05f*down&&p.y>-1.8f?TEAL:SHIRT);
  /* short neck, then a polo collar: a band with two pointed flaps, and the tie knot between them */
  put(cone(p,v(0,-.8f,0),v(0,-1.15f,0),.15f,.15f,0),SKIN);
  float ax2=fabsf(p.x), along=clampf((-1.05f-p.y)/.4f,0,1);
  float tip=ax2<.25f?ax2/.25f:1-(ax2-.25f)/.2f, low=p.z>0?-1.14f-.34f*clampf(tip,0,1):-1.24f; /* lower edge of the flaps */
  float collar=fmaxf(fmaxf((rr-(.2f+.27f*along))*.6f,p.y+1.05f),(low-p.y)*.6f);
  put(collar,p.y<low+.085f?BLACK:COLLAR);                       /* gray like the shirt, with a dark line */
  put(ellipsoid(sub(p,v(0,-1.24f,.36f)),v(.09f,.09f,.1f)),TEAL);
  float r=sqrtf(p.x*p.x+p.z*p.z), a=atan2f(p.z,p.x), y=-p.y-1.86f; /* pleated skirt */
  float R=.25f+.62f*y+.03f*sinf(a*10)*clampf(y*3,0,1);
  float sk=fmaxf(fmaxf((r-R)*.75f,-y),y-.62f); put(sk, y>.53f?TEAL:BLACK);
  for (int i=0;i<2;i++) { float s=i?1:-1; float up=legs[i];
    V hip=v(s*.22f,-2.3f,0), knee=v(s*(.24f+up*.3f),-2.7f+up*.4f,up*1.1f), foot=v(s*(.25f+up*.5f),-3.02f+up,up*.3f);
    float d1=cone(p,hip,knee,.16f,.16f,&t); put(d1, t>.62f?TEAL:SKIN); if (t>.78f) put(d1-.004f,BOOT);
    put(cone(p,knee,foot,.19f,.2f,0),BOOT); put(ellipsoid(sub(p,add(foot,v(0,-.1f,.12f))),v(.24f,.17f,.34f)),BOOT);
    put(cone(p,shoulder[i],elbow[i],.1f,.1f,0),SKIN);
    float d=cone(p,elbow[i],hand[i],.14f,.26f,&t); put(d, t>.8f?TEAL:BLACK);
    V o=norm(sub(hand[i],elbow[i])); put(len(sub(p,add(hand[i],mul(o,mode==1&&!i?.4f:.3f))))-(mode==1&&!i?.24f:.15f),SKIN); }
  D*=BODY; if (headD<D) { D=headD; M=headM; }
  if (mode==1) { V m=v(.36f,-.98f,1.22f); put(cone(w,m,v(.5f,-1.2f,1.16f),.08f,.07f,0),BLACK); put(len(sub(w,m))-.17f,METAL); }
  D*=fminf(1,squash)*.95f; return D;
}
static int paint(int m, V p) { /* face details, drawn on the head */
  scene(p); V h=HP; if (m!=SKIN||h.z<.25f||h.y<-.95f||fabsf(h.x)>1.04f) return m;
  if (len(sub(h,v(0,h.y,h.z)))>.95f) return m;
  float x=fabsf(h.x)-.46f, y=h.y+.27f;            /* one eye, mirrored */
  if (blink>0) { if (fabsf(x)<.22f&&fabsf(y-.03f+x*x*4)<.04f) return EYED; }
  else {
    float hx=h.x-(h.x>0?.46f:-.46f), e=(x*x)/(.2f*.2f)+(y*y)/(.31f*.31f);
    if (e<1) {
      if (hx<-.01f&&hx>-.13f&&y>.05f&&y<.19f) return WHITE;
      if (hx>.03f&&hx<.1f&&y<-.1f&&y>-.17f) return WHITE;
      return y>.23f||(fabsf(x)<.1f&&fabsf(y-.02f)<.13f)?EYED:y<-.1f?EYEL:EYE; }
    if (y>.1f&&e<1.22f) return EYED; }                              /* lashes */
  if (fabsf(fabsf(h.x)-.72f)<.12f&&fabsf(h.y+.58f)<.055f) return BLUSH;
  float depth=.05f+.13f*mouth, my=-.52f-h.y, w=.12f*(1-.55f*clampf(my/depth,0,1)); /* open smile */
  if (my>0&&my<depth&&fabsf(h.x)<w) return MOUTH;
  return m;
}
int main(int c, char **argv) {
  mode = c>1&&!strcmp(argv[1],"sing") ? 1 : c>1&&!strcmp(argv[1],"leek") ? 2 : c>3&&!strcmp(argv[1],"stick") ? 3 : 0;
  if (mode==3) { size=atoi(argv[2]); level=atoi(argv[3]); }
  int W=mode==2?62:mode==1?114:140, H=mode==2?72:mode==1?90:108, N=mode==2?16:mode==1?24:72; float S=mode==2?20:mode==1?20:21, cx=W/2.f, cy=mode==2?45:mode==1?31:50;
  if (mode==3) { W=32; H=28; N=12; S=size?7:5; cx=16; cy=26; }
  static float dep[160*160]; static int mat[160*160], lev[160*160]; /* must fit W*H */ const float pitch=mode==2?.12f:.16f;
  V L=norm(v(-.45f,.75f,.7f));
  for (int f=0;f<N;f++) { float t=(float)f/N; if (mode==2) { float a=6.2831853f*t; yaw=.55f*sinf(a); tilt=.12f*sinf(a); bob=.16f*fabsf(sinf(a)); blink=f==4; }
    else if (mode==3) { float a=6.2831853f*t; wave=sinf(a)*(.12f+.1f*level); }
    else pose(t);
    for (int j=0;j<H;j++) for (int i=0;i<W;i++) { int k=j*W+i; mat[k]=NONE; dep[k]=1e9f;
      V o=rx(v((i+.5f-cx)/S,(cy-j-.5f)/S,8),pitch), d=rx(v(0,0,-1),pitch); float z=0;
      if (mode!=2) { o.y-=0; }
      for (int n=0;n<110&&z<16;n++) { V p=add(o,mul(d,z)); float s=scene(p); if (s<.004f) {
          int m=M; const float e=.01f; V g=norm(v(scene(add(p,v(e,0,0)))-scene(sub(p,v(e,0,0))),scene(add(p,v(0,e,0)))-scene(sub(p,v(0,e,0))),scene(add(p,v(0,0,e)))-scene(sub(p,v(0,0,e)))));
          m=mode>=2?m:paint(m,p); float q=dot(g,L); lev[k]=q<.12f?0:q<.78f?1:2; if (m==SKIN) lev[k]=q<-.1f?0:q<.55f?1:2;
          mat[k]=m; dep[k]=z; break; } z+=s*.8f; } }
    for (int j=0;j<H;j++) for (int i=0;i<W;i++) { int k=j*W+i; unsigned char o[4]={0,0,0,0}; int near=0, step=0, lit=0;
      for (int q=0;q<4;q++) { int a=i+(q==0)-(q==1), b=j+(q==2)-(q==3); if (a<0||b<0||a>=W||b>=H) continue; int n=b*W+a;
        if (mat[n]) { near=1; if (mat[n]==GLOW||mat[n]==CORE) lit=1; if (mat[k]&&dep[k]-dep[n]>.34f) step=1; } }
      if (mat[k]) { memcpy(o,step&&mat[k]!=GLOW&&mat[k]!=CORE?LINE:PAL[mat[k]][lev[k]],3); o[3]=255; } else if (lit) { memcpy(o,PAL[GLOW][0],3); o[3]=110; } else if (near) { memcpy(o,LINE,3); o[3]=255; }
      fwrite(o,1,4,stdout); } }
  fprintf(stderr,"%d %d %d\n",W,H,N); return 0;
}
