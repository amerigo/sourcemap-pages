# Translucent hero maps for the solution pages, in the style of the home page header map.
import json, numpy as np, matplotlib, io
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from PIL import Image
NE='/mnt/user-data/uploads/Downloads/Sourcemap_Map-Data-Pull/'
OUT='/home/claude/sourcemap-pages/static/assets/images/solutions/'
import os; os.makedirs(OUT,exist_ok=True)
THEMES={
 'light':dict(land='#12213F',land_a=0.05,hl_a=0.11,coast='#12213F',coast_a=0.28,grat='#12213F',grat_a=0.07,raw='#4AACDB',proc='#0A5BCC',final='#12213F',route_a=0.55,ring='#0A5BCC'),
 'dark': dict(land='#FFFFFF',land_a=0.05,hl_a=0.11,coast='#B0C4D8',coast_a=0.33,grat='#FFFFFF',grat_a=0.07,raw='#4AACDB',proc='#8FD0F0',final='#FFFFFF',route_a=0.55,ring='#8FD0F0'),
}
cg=json.load(open(NE+'ne_10m_admin_0_countries_slim.geojson'))['features']
lg=json.load(open(NE+'ne_10m_land_slim.geojson'))['features']
def my(lat): lat=np.clip(np.asarray(lat,float),-85,85); return np.degrees(np.log(np.tan(np.pi/4+np.radians(lat)/2)))
def gc(lat1,lon1,lat2,lon2,n=160):
    p1,l1,p2,l2=map(np.radians,(lat1,lon1,lat2,lon2))
    a=np.array([np.cos(p1)*np.cos(l1),np.cos(p1)*np.sin(l1),np.sin(p1)]); b=np.array([np.cos(p2)*np.cos(l2),np.cos(p2)*np.sin(l2),np.sin(p2)])
    w=np.arccos(np.clip(a@b,-1,1))
    if w<1e-6: return np.array([lat1,lat2]),np.array([lon1,lon2])
    t=np.linspace(0,1,n); v=(np.sin((1-t)*w)[:,None]*a+np.sin(t*w)[:,None]*b)/np.sin(w)
    return np.degrees(np.arctan2(v[:,2],np.hypot(v[:,0],v[:,1]))),np.degrees(np.arctan2(v[:,1],v[:,0]))
def split_runs(x,y):
    br=np.where(np.abs(np.diff(x))>180)[0]+1
    return [(a,b) for a,b in zip(np.split(x,br),np.split(y,br)) if len(a)>1]

def draw(name, C0, latc, xhalf, nodes, links, hl=(), rings=(), aspect=2.4):
    fx=lambda lon:(np.asarray(lon,float)-C0+180)%360-180
    yc=my(latc); yh=xhalf/aspect
    land=[];hlr=[];coast=[]
    for f in cg:
        g=f['geometry']
        if not g: continue
        parts=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        for part in parts:
            r=np.array(part[0])
            if len(r)<4: continue
            x=fx(r[:,0]); y=my(r[:,1])
            rs=[np.c_[np.where(x<0,x+360,x),y],np.c_[np.where(x<0,x+360,x)-360,y]] if np.ptp(x)>180 else [np.c_[x,y]]
            (hlr if f['properties']['adm0_a3'] in hl else land).extend(rs)
    for f in lg:
        g=f['geometry']; parts=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        for part in parts:
            for ring in part:
                r=np.array(ring)
                for xs,ys in split_runs(fx(r[:,0]),my(r[:,1])): coast.append(np.c_[xs,ys])
    for theme,T in THEMES.items():
        fig=plt.figure(figsize=(24,24/aspect),dpi=100); fig.patch.set_alpha(0)
        ax=fig.add_axes([0,0,1,1]); ax.set_facecolor((0,0,0,0)); ax.axis('off')
        ax.set_xlim(-xhalf,xhalf); ax.set_ylim(yc-yh,yc+yh)
        for lon in range(-180,180,10): ax.axvline(fx(lon),color=T['grat'],alpha=T['grat_a']*(1.8 if lon%30==0 else 1),lw=1)
        for lat in range(-80,85,10): ax.axhline(my(lat),color=T['grat'],alpha=T['grat_a']*(1.8 if lat%30==0 else 1),lw=1)
        ax.add_collection(PolyCollection(land,facecolors=matplotlib.colors.to_rgba(T['land'],T['land_a']),edgecolors='none'))
        if hlr: ax.add_collection(PolyCollection(hlr,facecolors=matplotlib.colors.to_rgba(T['land'],T['hl_a']),edgecolors='none'))
        ax.add_collection(LineCollection(coast,colors=[matplotlib.colors.to_rgba(T['coast'],T['coast_a'])],linewidths=0.9))
        deg=[0]*len(nodes)
        for link in links:
            path=[nodes[i] for i in link]
            for i in link: deg[i]+=1
            col=T[path[0][2]]
            la_all=[];lo_all=[]
            for a,b in zip(path,path[1:]):
                la,lo=gc(a[0],a[1],b[0],b[1]); la_all.append(la); lo_all.append(lo)
            la=np.concatenate(la_all); lo=np.concatenate(lo_all)
            for xs,ys in split_runs(fx(lo),my(la)): ax.plot(xs,ys,color=col,alpha=T['route_a'],lw=1.7,solid_capstyle='round')
        for (lat,lon,k),d in zip(nodes,deg):
            if k=='way': continue
            r=4+1.4*np.sqrt(max(d,1)); s=(r*2)**2 if k!='final' else (r*2.7)**2
            ax.scatter([fx(lon)],[my(lat)],s=s,color=T[k],alpha=0.85,edgecolor='none',zorder=5)
        for lat,lon in rings:
            for rr,a in ((26,0.9),(44,0.45)):
                ax.scatter([fx(lon)],[my(lat)],s=rr**2,facecolor='none',edgecolor=T['ring'],linewidth=1.6,alpha=a,zorder=6)
        buf=io.BytesIO(); fig.savefig(buf,transparent=True,dpi=100,format='png'); plt.close(fig)
        im=Image.open(buf); im=im.resize((2000,round(2000/aspect)),Image.LANCZOS)
        im.save(f'{OUT}{name}-{theme}.webp','WEBP',quality=72,method=6)
    print(name, os.path.getsize(f'{OUT}{name}-light.webp')//1024,'KB')

R,P,F,W='raw','proc','final','way'
EU=['FRA','DEU','ITA','ESP','NLD','BEL','POL','PRT','AUT','SWE','FIN','DNK','IRL','CZE','SVK','HUN','ROU','BGR','GRC','HRV','SVN','LTU','LVA','EST','LUX','CYP','MLT']
S={}
# EUDR: plots in producing regions to EU ports
n=[(6.8,-5.3,R),(7.9,-1.0,R),(5.6,-2.8,R),(-12.6,-55.7,R),(-10.0,-48.0,R),(-22.5,-56.5,R),(4.6,-75.6,R),(7.6,38.5,R),(12.7,108.1,R),(0.5,101.5,R),(3.5,113.0,R),(-1.6,103.6,R),(5.3,-55.2,R),
   (5.3,-4.0,P),(-23.9,-46.3,P),(1.3,103.8,P),(51.9,4.5,F),(53.5,10.0,F),(44.4,8.9,F)]
S['eudr']=dict(C0=10,latc=18,xhalf=135,hl=EU+['CIV','GHA','BRA','IDN','MYS','COL','ETH','VNM','PRY'],nodes=n,
  links=[(0,13,16),(1,13,17),(2,13,18),(3,14,16),(4,14,17),(5,14,16),(6,16),(7,18),(8,15,17),(9,15,16),(10,15,16),(11,15,18),(12,16)])
# Forced labor: raw materials through processing to importers in the US and EU
n=[(41.3,64.6,R),(38.0,58.4,R),(21.0,76.0,R),(30.4,72.0,R),(-20.0,-45.0,R),(-25.0,134.0,R),(-12.0,27.5,R),
   (23.7,90.4,P),(10.8,106.6,P),(11.5,104.9,P),(-6.2,106.8,P),(22.3,114.2,P),(13.7,100.5,P),
   (33.7,-118.2,F),(40.7,-74.0,F),(51.9,4.5,F)]
S['forced-labor']=dict(C0=40,latc=20,xhalf=160,hl=['USA']+EU,nodes=n,
  links=[(0,7,13),(1,8,14),(2,7,15),(3,9,13),(4,11,13),(5,12,14),(6,10,15),(2,9,15),(0,8,15)])
# CTPAT: North American supply chain with land border crossings and ports
n=[(25.7,-100.3,P),(31.7,-106.4,P),(32.5,-117.0,P),(20.7,-103.3,P),(43.7,-79.4,P),(49.3,-123.1,P),(35.0,136.0,R),(22.6,120.3,R),(10.8,106.6,R),
   (27.5,-99.5,F),(41.9,-87.6,F),(33.7,-118.2,F),(40.7,-74.0,F),(29.8,-95.4,F),(47.6,-122.3,F)]
S['ctpat']=dict(C0=-100,latc=33,xhalf=75,hl=['USA','MEX','CAN'],nodes=n,
  links=[(0,9,10),(1,13),(2,11),(3,0),(4,12),(5,14),(6,11),(7,11),(8,14),(3,9)],rings=[(27.5,-99.5),(31.8,-106.5)])
# Mock detention: shipments arriving at US ports of entry
n=[(22.6,120.3,R),(10.8,106.6,R),(23.7,90.4,R),(19.1,72.9,R),(35.1,129.0,R),(-23.9,-46.3,R),(4.6,-74.1,R),(51.9,4.5,R),(30.0,31.2,R),(6.5,3.4,R),
   (33.7,-118.2,F),(47.6,-122.3,F),(32.1,-81.1,F),(40.7,-74.0,F),(29.8,-95.4,F),(27.5,-99.5,F)]
S['mock-detention']=dict(C0=-60,latc=20,xhalf=150,hl=['USA'],nodes=n,
  links=[(0,10),(1,11),(2,13),(3,12),(4,10),(5,14),(6,15),(7,13),(8,12),(9,13)],rings=[(33.7,-118.2),(40.7,-74.0),(32.1,-81.1),(29.8,-95.4)])
# CSDDD: tiers of suppliers feeding companies in the EU
n=[(-23.6,-46.6,R),(-33.4,-70.6,R),(-26.2,28.0,R),(-6.8,39.3,R),(13.7,100.5,R),(-31.9,115.9,R),(22.3,114.2,R),
   (41.0,29.0,P),(19.4,-99.1,P),(28.6,77.2,P),(1.3,103.8,P),(36.8,10.2,P),
   (48.9,2.4,F),(52.5,13.4,F),(45.5,9.2,F),(52.4,4.9,F)]
S['csddd']=dict(C0=20,latc=18,xhalf=150,hl=EU,nodes=n,
  links=[(0,8,12),(1,8,13),(2,11,14),(3,9,15),(4,10,13),(5,10,12),(6,7,14),(9,7,12),(11,15)])
# Supplier due diligence: a global network screened at every tier
n=[(-33.9,151.2,R),(-1.3,36.8,R),(-15.8,-47.9,R),(55.8,37.6,R),(24.7,46.7,R),(14.6,121.0,R),(37.6,127.0,R),
   (31.2,121.5,P),(19.1,72.9,P),(50.1,8.7,P),(25.8,-80.2,P),(-34.6,-58.4,P),
   (40.7,-74.0,F),(51.5,-0.1,F)]
S['due-diligence']=dict(C0=40,latc=18,xhalf=165,nodes=n,
  links=[(0,7,12),(1,8,13),(2,11,10,12),(3,9,13),(4,8,9,13),(5,7,12),(6,7,13),(11,10,12)])
# N-tier: one company, its direct suppliers, and the tiers behind them
n=[(-12.0,27.5,R),(-23.6,-70.4,R),(-3.0,104.0,R),(26.0,92.0,R),(-20.0,-44.0,R),(45.0,90.0,R),(9.0,7.5,R),(-25.0,121.0,R),
   (13.1,80.3,P),(35.7,139.7,P),(48.1,11.6,P),(25.3,51.5,P),(-26.2,28.0,P),
   (24.8,121.0,P),(14.6,121.0,P),(45.5,-73.6,P),
   (42.4,-71.1,F)]
S['n-tier-risk-mapping']=dict(C0=20,latc=18,xhalf=170,nodes=n,
  links=[(0,12,10,16),(1,15,16),(2,8,13,16),(3,8,14,16),(4,15,16),(5,9,13,16),(6,11,10,16),(7,9,14,16)])
# Resilience: sea lanes through the chokepoints
n=[(31.2,121.5,R),(1.3,103.8,P),(2.5,101.0,W),(6.0,80.0,W),(12.6,43.3,W),(30.6,32.3,W),(36.0,-5.6,W),(51.9,4.5,F),
   (26.6,56.3,W),(25.3,55.3,R),(9.1,-79.7,W),(33.7,-118.2,F),(40.7,-74.0,F),(-34.0,18.5,W),(-23.9,-46.3,R),(22.3,114.2,R),(19.1,72.9,R)]
S['resilience']=dict(C0=40,latc=18,xhalf=165,nodes=n,
  links=[(0,1,2,3,4,5,6,7),(9,8,3,13,6,7),(15,11),(14,10,11),(14,12),(16,4,5,6,12),(0,10,12)],
  rings=[(2.5,101.0),(12.6,43.3),(30.6,32.3),(26.6,56.3),(9.1,-79.7)])
# Responsible sourcing: origin programs to brands
n=[(6.8,-5.3,R),(7.9,-1.0,R),(23.6,85.3,R),(7.6,38.5,R),(4.6,-75.6,R),(0.5,101.5,R),(-1.6,103.6,R),(14.1,-87.2,R),(-12.0,-77.0,R),
   (5.3,-4.0,P),(1.3,103.8,P),(19.1,72.9,P),
   (51.9,4.5,F),(46.5,6.6,F),(40.7,-74.0,F)]
S['responsible-sourcing']=dict(C0=10,latc=18,xhalf=150,hl=['CIV','GHA','IND','ETH','COL','IDN','HND','PER'],nodes=n,
  links=[(0,9,12),(1,9,13),(2,11,12),(3,13),(4,14),(5,10,12),(6,10,14),(7,14),(8,14)])
# Upstream quality: components traced to their makers
n=[(35.7,139.7,R),(37.6,127.0,R),(24.8,121.0,R),(5.4,100.3,R),(48.1,11.6,R),(45.1,7.7,R),(25.7,-100.3,R),(22.3,114.2,R),
   (1.3,103.8,P),(31.2,121.5,P),(19.4,-99.1,P),(52.4,4.9,P),
   (44.9,-93.3,F)]
S['upstream-quality']=dict(C0=175,latc=28,xhalf=125,nodes=n,
  links=[(0,9,12),(1,9,12),(2,8,12),(3,8,12),(4,11,12),(5,11,12),(6,10,12),(7,9,12)])
import sys
for k,v in S.items():
    if len(sys.argv)>1 and k not in sys.argv[1:]: continue
    draw(k,**v)
