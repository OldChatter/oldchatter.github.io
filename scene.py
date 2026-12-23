# Artwork for the landing page. Usage: SCENE=desk MODE=night W=960 H=540 SPP=64 blender -b -P scene.py
import bpy, math, os, random
from mathutils import Vector
E=os.environ.get; SCENE=E('SCENE','desk'); NIGHT=E('MODE','night')=='night'; W=int(E('W','960')); H=int(E('H','540')); SPP=int(E('SPP','64'))
random.seed(11); R=random.uniform; pi=math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; col=S.collection

def mat(name,c,rough=.5,metal=0,coat=0,trans=0,ior=1.5,emit=0,sheen=0,bump=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; b=n['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*c,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.08
    I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior; I['Sheen Weight'].default_value=sheen
    if emit: I['Emission Color'].default_value=(*c,1); I['Emission Strength'].default_value=emit
    if bump:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=bump[0]; t.inputs['Detail'].default_value=6; o=n.new('ShaderNodeTexCoord'); k=n.new('ShaderNodeBump'); k.inputs['Strength'].default_value=bump[1]; k.inputs['Distance'].default_value=.001
        L=m.node_tree.links; L.new(o.outputs['Object'],t.inputs['Vector']); L.new(t.outputs['Fac'],k.inputs['Height']); L.new(k.outputs['Normal'],I['Normal'])
    return m
def wood(name,a,b,scale=1,rough=.38,axis=0):
    m=mat(name,a,rough,coat=.35); n=m.node_tree.nodes; L=m.node_tree.links; p=n['Principled BSDF']
    o=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); s=[16*scale]*3; s[axis]=1.1*scale; mp.inputs['Scale'].default_value=s
    t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=9; t.inputs['Distortion'].default_value=1.1
    f=n.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value=26; f.inputs['Detail'].default_value=4
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[0].color=(*a,1); r.color_ramp.elements[1].position=.72; r.color_ramp.elements[1].color=(*b,1)
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=.45
    k=n.new('ShaderNodeBump'); k.inputs['Strength'].default_value=.25; k.inputs['Distance'].default_value=.0008
    L.new(o.outputs['Object'],mp.inputs['Vector']); L.new(mp.outputs[0],t.inputs['Vector']); L.new(mp.outputs[0],f.inputs['Vector']); L.new(t.outputs['Fac'],r.inputs[0])
    L.new(r.outputs[0],x.inputs[6]); L.new(f.outputs['Fac'],x.inputs[7]); L.new(x.outputs[2],p.inputs['Base Color']); L.new(f.outputs['Fac'],k.inputs['Height']); L.new(k.outputs[0],p.inputs['Normal']); return m
def obj(name,v,f,m,parent=None,smooth=40,bev=0,mi=None):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update()
    for x in (m if isinstance(m,list) else [m]): me.materials.append(x)
    if mi: me.polygons.foreach_set('material_index',mi)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(smooth))
    o=bpy.data.objects.new(name,me); col.objects.link(o); o.parent=parent
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; b.limit_method='ANGLE'; b.harden_normals=True
    return o
def box(name,c,s,m,parent=None,bev=.002):
    x,y,z=[k/2 for k in s]; v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    o=obj(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,parent,30,bev); o.location=c; return o
def lathe(name,prof,m,parent=None,loc=(0,0,0),n=128,smooth=38):
    v=[];f=[]; k=len(prof)
    for i in range(n):
        a=2*pi*i/n; v+=[(r*math.cos(a),r*math.sin(a),z) for r,z in prof]
    for i in range(n):
        for j in range(k-1): a=i*k+j; b=((i+1)%n)*k+j; f.append((a,b,b+1,a+1))
    o=obj(name,v,f,m,parent,smooth); o.location=loc; return o
def rnd(pts,r=.002,n=5):   # round the corners of a profile
    out=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        a,b,c=map(Vector,(a,b,c)); u=(a-b);w=(c-b); q=min(r,u.length*.45,w.length*.45); p0=b+u.normalized()*q;p1=b+w.normalized()*q
        out+=[tuple((1-t)**2*p0+2*t*(1-t)*b+t*t*p1) for t in[i/n for i in range(n+1)]]
    return out+[pts[-1]]
def tube(name,pts,r,m,parent=None,closed=False,flat=None):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; s=c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_smooth=True
    for p,q in zip(s.points,pts): p.co=(*q,1)
    s.use_cyclic_u=closed; c.bevel_depth=r; c.bevel_resolution=5; c.use_fill_caps=True; c.materials.append(m)
    o=bpy.data.objects.new(name,c); col.objects.link(o); o.parent=parent; return o
def empty(loc,rot=(0,0,0),s=1):
    e=bpy.data.objects.new('e',None); col.objects.link(e); e.location=loc; e.rotation_euler=[math.radians(a) for a in rot]; e.scale=(s,s,s); return e
def area(loc,to,size,power,c,sy=None):
    l=bpy.data.lights.new('a','AREA'); l.energy=power; l.color=c; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('a',l); col.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
def camera(loc,to,lens,focus,f):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='HORIZONTAL' ; c.dof.use_dof=True; c.dof.focus_distance=focus; c.dof.aperture_fstop=f; c.clip_end=2000; c.clip_start=.01
    o=bpy.data.objects.new('c',c); col.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.camera=o; return c
def world(c,s):
    w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*c,1); b.inputs[1].default_value=s; return w

chrome=mat('chrome',(.86,.86,.87),.11,1); satin=mat('satin',(.72,.72,.74),.27,1,bump=(900,.05)); black=mat('black',(.012,.012,.014),.42,coat=.2); dark=mat('foam',(.006,.006,.007),.95,bump=(700,.8))
leather=mat('leather',(.018,.016,.015),.5,bump=(420,.35)); brass=mat('brass',(.86,.6,.28),.2,1)

def mic(loc,rot,s=1):
    e=empty(loc,rot,s)
    lathe('base',rnd([(0,0),(.056,0),(.058,.004),(.054,.013),(.02,.02),(.011,.026),(.0085,.034),(.0085,.04),(0,.04)],.003),black,e)
    lathe('basering',rnd([(.0555,.0005),(.0592,.0005),(.0592,.005),(.0555,.0065)],.001),chrome,e)
    lathe('rod',[(0,.036),(.0062,.036),(.0062,.128),(0,.128)],chrome,e)
    lathe('nut',rnd([(.0062,.092),(.0105,.092),(.0105,.112),(.0062,.112)],.0015),satin,e,n=128)
    h=empty((0,0,.139),(-14,0,0)); h.parent=e
    lathe('neck',rnd([(0,-.018),(.0125,-.018),(.0135,-.006),(.017,.004),(.021,.012),(0,.014)],.002),chrome,h)
    A,B,C,P=.0335,.0275,.052,3.0; cz=.061; se=lambda a:(math.copysign(abs(math.cos(a))**(2/P),math.cos(a)),math.copysign(abs(math.sin(a))**(2/P),math.sin(a)))
    N=140
    # dark cloth inside the shell
    v=[];f=[];nu,nv=72,48
    for j in range(nv+1):
        t=-pi/2+pi*j/nv; cz1,sz1=se(t); 
        for i in range(nu): cx,cy=se(2*pi*i/nu); v.append((.92*A*cx*cz1,.92*B*cy*cz1,cz+.93*C*sz1))
    for j in range(nv):
        for i in range(nu): f.append((j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i))
    obj('cloth',v,f,dark,h)
    # upright ribs that run over the top, like a 1950s stage microphone
    for i in range(-5,6):
        x=i*.0058; s=(1-abs(x/A)**P)**(1/P) if abs(x)<A else 0
        if s<=0: continue
        w=.0017; v=[];f=[]
        for k in range(N):
            c1,s1=se(2*pi*k/N); q=Vector((c1/B,s1/C)).normalized()
            for dx,dr in((-w,-.004),(-w,.0006),(-w*.55,.0017),(w*.55,.0017),(w,.0006),(w,-.004)): v.append((x+dx,B*s*c1+q.x*dr,cz+C*s*s1+q.y*dr))
        for k in range(N):
            for j in range(6): a=k*6+j;b=k*6+(j+1)%6;c2=((k+1)%N)*6; f.append((a,b,c2+(j+1)%6,c2+j))
        obj('rib',v,f,chrome,h,smooth=50)
    def band(z,hh,out,m):
        s=(1-min(.999,abs((z-cz)/C))**P)**(1/P); v=[];f=[]
        pr=rnd([(-.005,-hh),(out,-hh),(out,hh),(-.005,hh)],.0012); K=len(pr)
        for k in range(N):
            c1,s1=se(2*pi*k/N); q=Vector((c1/A,s1/B)).normalized()
            v+=[(A*s*c1+q.x*d,B*s*s1+q.y*d,z+dz) for d,dz in pr]
        for k in range(N):
            for j in range(K-1): a=k*K+j;c2=((k+1)%N)*K+j; f.append((a,c2,c2+1,a+1))
        obj('band',v,f,m,h,smooth=50)
    band(cz-.004,.0062,.0034,chrome); band(cz-.004,.0026,.0042,mat('red',(.42,.012,.01),.25,coat=1)); band(cz-.036,.0045,.003,chrome); band(cz+.026,.0022,.0026,chrome)
    # the cable
    tube('cable',[(-.62*t**1.6-.02*math.sin(t*9)*t,.05+.09*math.sin(t*2.6)+.05*t,.003) for t in[i/90 for i in range(91)]],.0026,black,e)

def phones(loc,rot):
    e=empty(loc,rot); r=.078
    pts=[(r*1.02*math.cos(a),0,.028+r*1.12*math.sin(a)) for a in[pi*i/70 for i in range(71)]]
    for off,w,m in((0,.0052,leather),):
        for k in range(-4,5): tube('hb',[(x*(1-abs(k)*.002),k*.0036,z) for x,_,z in pts[8:-8]],w*(1-.35*(abs(k)/4)**3),m,e)
    for s in(-1,1):
        tube('arm',[(s*r*1.02*math.cos(a),0,.028+r*1.12*math.sin(a)) for a in[i/20*.75-.12 for i in range(21)]],.0026,chrome,e)
        c=empty((s*r*.98,0,.004),(0,s*90,0)); c.parent=e
        lathe('cup',rnd([(0,.021),(.024,.0205),(.033,.014),(.036,.004),(.036,-.004),(0,-.004)],.004),mat('cup',(.03,.032,.036),.3,coat=.6),c)
        lathe('ring',rnd([(.0215,.0212),(.0245,.0222),(.027,.0195),(.0235,.0185)],.0008),brass,c)
        t=[(.0255+.0105*math.cos(a),-.0095+.0095*math.sin(a)) for a in[2*pi*i/28 for i in range(29)]]; lathe('pad',t,leather,c,smooth=0 or 60)
        lathe('mesh',[(0,-.007),(.02,-.007)],dark,c)

def mug(loc,rot,c):
    e=empty(loc,rot); g=mat('glaze',c,.16,coat=1,bump=(60,.12))
    lathe('mug',rnd([(0,.003),(.026,.003),(.028,0),(.031,.001),(.038,.012),(.040,.05),(.0405,.092),(.0385,.0935),(.037,.091),(.0365,.05),(.034,.014),(0,.009)],.003),g,e)
    lathe('tea',[(0,.078),(.0369,.078)],mat('tea',(.16,.035,.006),.03,coat=1),e)
    o=tube('ear',[(.038+.027*math.sin(a)**.8 if math.sin(a)>0 else .038,0,.05+.028*math.cos(a)) for a in[pi*i/40 for i in range(41)]],.0055,g,e)

def city():
    gz=-28; fac=[mat('f%d'%i,c,.85) for i,c in enumerate([(.72,.36,.2),(.8,.62,.36),(.55,.15,.09),(.75,.72,.66),(.8,.48,.4),(.25,.42,.5)])]
    if NIGHT: win=[mat('w%d'%i,c,.5,emit=s) for i,(c,s) in enumerate([((1,.55,.2),7),((1,.68,.36),5),((1,.42,.12),10),((.75,.87,1),5),((.3,.75,.8),6),((1,.12,.08),9)])]
    else: win=[mat('w0',(.05,.08,.11),.08,coat=1)]
    for m in win: m.cycles.emission_sampling='NONE'
    for row,(y,top) in enumerate([(70,-5),(115,-1),(170,3),(240,9),(330,15)]):
        x=-y*.75
        while x<y*.75:
            w=R(11,24); h=top+R(-9,6)-gz; d=R(12,18); box('b',(x+w/2,y+d/2,gz+h/2),(w,d,h),random.choice(fac),bev=0)
            v=[];f=[];mi=[]; nx=int(w/2.7); nz=int(h/3.2)
            for i in range(nx):
                for k in range(nz):
                    if NIGHT and random.random()>.24: continue
                    a=x+(i+.5)*w/nx; b=gz+(k+.5)*h/nz; q=len(v); v+=[(a-.6,y-.05,b-.85),(a+.6,y-.05,b-.85),(a+.6,y-.05,b+.85),(a-.6,y-.05,b+.85)]; f.append((q,q+1,q+2,q+3)); mi.append(random.choices(range(6),[8,8,5,4,1,1])[0] if NIGHT else 0)
            if f: obj('w',v,f,win,smooth=0,mi=mi)
            x+=w+R(0,5)
    if NIGHT:
        lamp=mat('lamp',(1,.5,.17),.5,emit=60); lamp.cycles.emission_sampling='NONE'
        for i in range(46): box('l',(R(-34,34),R(48,68),R(-15,-9)),(.35,.1,.35),lamp,bev=0)
    box('g',(0,300,gz-.5),(1200,700,1),mat('ground',(.12,.13,.12),.6),bev=0)

def rain():
    g=mat('water',(1,1,1),0,trans=1,ior=1.33); me=None; prot=[]
    for k in range(5):
        v=[];f=[];nu,nv=20,8; a1,a2,a3=R(-.12,.12),R(-.12,.12),R(0,6)
        for j in range(nv+1):
            t=pi/2*j/nv
            for i in range(nu): u=2*pi*i/nu; s=1+a1*math.sin(2*u+a3)+a2*math.sin(3*u); v.append((math.cos(t)*math.cos(u)*s,-.55*math.sin(t),math.cos(t)*math.sin(u)*s*1.1))
        for j in range(nv):
            for i in range(nu): f.append((j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i))
        f.append(tuple(range(nu-1,-1,-1))); o=obj('d',v,f,g,smooth=80); prot.append(o.data); bpy.data.objects.remove(o)
    for i in range(1500):
        o=bpy.data.objects.new('d',random.choice(prot)); col.objects.link(o); r=.0011+.0052*random.random()**5; o.scale=(r,r,r*R(1,1.5)); o.location=(R(-1.1,1.1),.497,R(.05,1.05))

def desk():
    top=wood('walnut',(.035,.014,.006),(.17,.075,.032),1.5); box('top',(0,-.05,-.02),(3.4,1.28,.04),top,bev=.004)
    frame=mat('paint',(.62,.6,.55) if not NIGHT else (.3,.29,.27),.45,bump=(120,.15))
    box('fr',(0,.5,.02),(3.4,.09,.04),frame,bev=.005); [box('fv',(x,.5,.6),(.045,.06,1.3),frame,bev=.005) for x in(-1.0,.64)]
    city(); portrait=H>W; mx=-.069 if not portrait else -.02
    mic((mx,-.02,0),(0,0,24),1.75); phones((.27,-.02,.036) if not portrait else (.21,.12,.036),(-66,0,-24)); mug((-.36,.02,0) if not portrait else (-.19,.12,0),(0,0,-145),(.55,.5,.42) if not NIGHT else (.035,.10,.13))
    if NIGHT:
        world((.010,.022,.05),1.0); rain()
        area((-1.0,-.9,.95),(-.1,0,.05),.3,22,(1,.6,.28)); area((.9,.42,.8),(.1,-.1,.05),.6,5,(.35,.6,1),.8); area((-.55,.42,.75),(-.07,-.05,.25),.25,3.5,(.45,.7,1),.6)
        area((-.62,-1.15,.62),(-.05,0,.24),.34,7,(1,.72,.45),.8); area((.75,-.9,.5),(-.05,0,.24),.16,3.5,(.5,.72,1),.9)
        S.view_settings.exposure=.3
    else:
        w=world((1,1,1),.13); n=w.node_tree.nodes; s=n.new('ShaderNodeTexSky'); s.sky_type='NISHITA'; s.sun_elevation=math.radians(34); s.sun_rotation=math.radians(-62); s.sun_intensity=.55; s.sun_size=math.radians(1.6); s.altitude=60; s.dust_density=.5; s.ozone_density=2.2; S.view_settings.exposure=.45
        w.node_tree.links.new(s.outputs[0],n['Background'].inputs[0])
        area((.5,-1.6,1.3),(0,0,.1),1.4,9,(1,.93,.84))
    c=camera((0,-1.52,.31),(0,0,.232),50,1.49,1.5) if not portrait else camera((0,-1.52,.43),(0,0,.37),50,1.49,1.5)
    if portrait: c.sensor_fit='VERTICAL'; c.lens=34

def studio():
    world((.5,.55,.62),.35); area((-.7,.5,.9),(0,0,0),.6,14,(1,.86,.68)); area((.8,.2,.6),(0,0,0),.5,5,(.6,.78,1)); area((0,-.7,.9),(0,0,0),.8,4,(1,1,1))
    box('t',(0,0,-.03),(4,4,.04),wood('oak',(.05,.022,.01),(.22,.1,.045),1.4),bev=.003)
def die(loc,rot,n,s=.014):
    e=empty(loc,rot); box('die',(0,0,0),(s,s,s),mat('ivory',(.82,.78,.68),.2,coat=1),e,bev=s*.16); p=mat('pip',(.02,.02,.02),.3)
    F={1:[(0,0)],2:[(-1,-1),(1,1)],3:[(-1,-1),(0,0),(1,1)],4:[(-1,-1),(1,1),(-1,1),(1,-1)],5:[(-1,-1),(1,1),(-1,1),(1,-1),(0,0)],6:[(-1,-1),(1,1),(-1,1),(1,-1),(-1,0),(1,0)]}
    for k,rr in((n,(0,0,0)),(3 if n!=3 else 2,(90,0,0)),(5 if n!=5 else 1,(0,90,0)),(4 if n!=4 else 6,(0,-90,0))):
        q=empty((0,0,0),rr); q.parent=e
        for x,y in F[k]: lathe('pip',[(0,s*.505),(s*.085,s*.503),(s*.09,s*.49)],p,q,(x*s*.26,y*s*.26,0),n=24)
def ludo():
    studio(); u=.024; Cc=[(.62,.02,.018),(.02,.3,.06),(.85,.5,.01),(.015,.13,.55)]; C=[mat('c%d'%i,c,.28,coat=.8) for i,c in enumerate(Cc)]; white=mat('white',(.8,.77,.7),.35,coat=.5); line=mat('line',(.1,.055,.03),.5)
    box('case',(0,0,0),(15*u+.03,15*u+.03,.02),wood('case',(.03,.012,.006),(.12,.05,.02),3),bev=.004); box('bed',(0,0,.0105),(15*u+.002,15*u+.002,.001),line,bev=0)
    P=lambda x,y:((x-7)*u,(7-y)*u); z=.0122
    def cell(x,y,m,n=1): px,py=P(x+(n-1)/2,y+(n-1)/2); box('q',(px,py,z),(n*u-.0011,n*u-.0011,.0024),m,bev=.0006)
    lane={}
    for a in range(1,6): lane[(a,7)]=0;lane[(7,a)]=1;lane[(14-a,7)]=2;lane[(7,14-a)]=3
    lane.update({(1,6):0,(8,1):1,(13,8):2,(6,13):3})
    for x in range(15):
        for y in range(15):
            if (6<=x<9)!=(6<=y<9): cell(x,y,C[lane[(x,y)]] if (x,y) in lane else white)
    cx=[(-1.5,1.5),(1.5,1.5),(1.5,-1.5),(-1.5,-1.5)]
    for i,(a,b) in enumerate([(3,0),(0,1),(1,2),(2,3)]): obj('tri',[(cx[a][0]*u,cx[a][1]*u,z+.0012),(cx[b][0]*u,cx[b][1]*u,z+.0012),(0,0,z+.0012)],[(0,2,1)],C[i],smooth=0)
    pawn=rnd([(0,0),(.0088,0),(.0092,.002),(.0085,.0045),(.0048,.0075),(.0036,.015),(.0056,.0172),(.0036,.0185)],.0008)+[(.0062*math.sin(a),.0238-.0062*math.cos(a)) for a in[.65+(pi-.65)*i/18 for i in range(19)]]
    def put(x,y,i): px,py=P(x,y); lathe('pawn',pawn,C[i],None,(px,py,z+.0012),n=64)
    for i,(bx,by) in enumerate([(0,0),(9,0),(9,9),(0,9)]):
        cell(bx,by,C[i],6); px,py=P(bx+2.5,by+2.5); box('yard',(px,py,z+.0012),(4*u,4*u,.0024),white,bev=.004)
        for k,(ox,oy) in enumerate([(1.5,1.5),(3.5,1.5),(1.5,3.5),(3.5,3.5)]):
            qx,qy=P(bx+ox,by+oy); lathe('spot',[(0,.0002),(.0125,.0002),(.0125,0)],C[i],None,(qx,qy,z+.0026))
            if k!=i: put(bx+ox,by+oy,i)
    [put(*t) for t in((4,6,0),(8,3,1),(11,8,2),(6,10,3))]
    die((.012,-.030,.0215),(0,0,28),6,.016); camera((.10,-.52,.36),(0,-.012,0),50,.60,5)
def bg():
    studio(); wd=wood('mahog',(.055,.016,.007),(.2,.07,.028),3); felt=mat('felt',(.012,.085,.05),.95,sheen=.6,bump=(1500,.6)); A=mat('ta',(.5,.13,.05),.8,sheen=.3,bump=(1500,.4)); B=mat('tb',(.72,.6,.4),.8,sheen=.3,bump=(1500,.4))
    pw=.034; hw=6*pw; bar=.03; Hh=.36; X=lambda k:-(hw+bar/2)+pw*(k+.5)+(bar if k>5 else 0); TW=2*hw+bar
    box('floor',(0,0,0),(TW+.04,Hh+.04,.012),wd); box('felt',(0,0,.0062),(TW,Hh,.001),felt,bev=0)
    for s in(-1,1): box('rl',(0,s*(Hh/2+.011),.012),(TW+.044,.022,.036),wd,bev=.004); box('rs',(s*(TW/2+.011),0,.012),(.022,Hh+.02,.036),wd,bev=.004)
    box('bar',(0,0,.012),(bar,Hh,.032),wd,bev=.004); [lathe('hinge',rnd([(0,0),(.007,0),(.007,.0015),(0,.0015)],.0005),brass,None,(0,y,.028)) for y in(-.1,.1)]
    for a in range(12):
        x=X(a)
        for s in(-1,1): obj('pt',[(x-pw*.47,s*Hh/2,.0069),(x+pw*.47,s*Hh/2,.0069),(x,s*Hh*.09,.0069)],[(0,1,2) if s<0 else (0,2,1)],A if (a%2)==(s>0) else B,smooth=0)
    r=.0158; pr=rnd([(0,0),(r,0),(r,.0075),(r*.8,.0075),(r*.74,.0062),(r*.5,.0062),(r*.44,.0072),(0,.0072)],.0012); iv=mat('iv',(.78,.71,.56),.22,coat=1,bump=(90,.05)); eb=mat('eb',(.02,.012,.01),.22,coat=1)
    for a,n,lt,s in((0,5,1,1),(4,3,0,1),(6,5,0,1),(11,2,1,1),(0,5,0,-1),(4,3,1,-1),(6,5,1,-1),(11,2,0,-1)):
        for k in range(n): o=lathe('ch',pr,iv if lt else eb,None,(X(a)+R(-.0008,.0008),s*(Hh/2-r-.001-k*r*2.03),.0072),n=80); o.rotation_euler[2]=R(0,6)
    die((.085,.012,.0148),(0,0,24),6); die((.118,-.012,.0148),(0,0,-38),5); camera((-.13,-.66,.44),(.012,-.012,0),49,.74,5)
def webcam():
    world((.02,.035,.06),1); area((-.35,-.3,.35),(0,0,.03),.25,2.2,(1,.75,.5)); area((.4,-.05,.25),(0,0,.03),.2,1.6,(.45,.7,1),.4); area((0,.25,.3),(0,0,.03),.3,1.2,(1,.9,.8)); area((-.05,-.6,.12),(0,0,.03),.12,.5,(1,1,1),.25)
    body=mat('sh',(.75,.74,.71),.3,coat=.7); box('bezel',(0,.012,-.052),(1.2,.022,.1),mat('mon',(.02,.021,.023),.35),bev=.004)
    lathe('foot',rnd([(0,0),(.017,0),(.019,.003),(.01,.009),(.0075,.014),(0,.014)],.002),body,None,(0,.005,-.002)); e=empty((0,.002,.037),(82,0,9)); r=.0265
    lathe('ball',[(r*math.sin(a),r*math.cos(a)) for a in[.72+(pi-.72)*i/60 for i in range(61)]]+[(0,-r)],body,e,smooth=60)
    q=r*math.sin(.72); z0=r*math.cos(.72); lathe('rim',rnd([(q+.0003,z0-.002),(q+.0012,z0+.0015),(q-.0015,z0+.0032),(q-.003,z0+.0005)],.0008),chrome,e)
    lathe('cone',rnd([(q-.002,z0+.001),(.0105,z0-.002),(.0100,z0+.0005),(.0078,z0+.0005),(.0072,z0-.006),(0,z0-.0065)],.0005),black,e)
    lathe('glass',[(.0074*math.sin(a)/math.sin(.7),z0-.0035+(math.cos(a)-math.cos(.7))*.0112) for a in[.7*(1-i/24) for i in range(25)]],mat('lens',(.012,.02,.05),.01,coat=1),e)
    lathe('led',[(0,.0006),(.0009,.0004),(.0011,0)],mat('led',(.1,1,.25),.4,emit=14),e,(0,.0137,z0-.0008),n=32)
    for i in range(46): 
        a=mat('bk',random.choice([(1,.5,.18),(1,.66,.34),(.45,.7,1)]),.5,emit=R(3,9)); a.cycles.emission_sampling='NONE'; lathe('b',[(0,0),(.02,0)],a,None,(R(-1.5,1.5),2.6,R(-.45,.8)),n=24).rotation_euler[0]=pi/2
    camera((.035,-.27,.062),(0,0,.022),60,.255,3.2)

{'desk':desk,'ludo':ludo,'bg':bg,'webcam':webcam}[SCENE]()
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.012; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=10; c.transmission_bounces=8; c.sample_clamp_indirect=6; c.caustics_reflective=False; c.blur_glossy=.5
S.render.resolution_x=W; S.render.resolution_y=H; S.render.resolution_percentage=100; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
S.render.image_settings.file_format='PNG'; S.render.filepath=os.path.abspath(f"out/{E('NAME',SCENE)}.png"); bpy.ops.render.render(write_still=True)
assert os.path.getsize(S.render.filepath)>1000
