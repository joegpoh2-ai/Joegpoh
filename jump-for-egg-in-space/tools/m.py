import numpy as np,glob
from PIL import Image
from collections import Counter
R=sorted(glob.glob('/root/.claude/uploads/98c88e8f-5202-5d5c-8b57-b7b5b2a8936d/*-image.png'))
S='/tmp/claude-0/s/693399703448/scratchpad/shots/'
def lab(a):
    a=a/255.; l=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    M=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]);x=l@M.T/np.array([.9505,1,1.089])
    f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116);return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def st(im,name):
    im=im.convert('RGB');im.thumbnail((960,960));a=np.asarray(im,float)
    L=lab(a);C=np.hypot(L[...,1],L[...,2]);l=L[...,0]
    hsv=np.asarray(im.convert('HSV'),float);h=hsv[...,0]*360/255;s=hsv[...,1]/255;v=hsv[...,2]/255
    ch=C>18
    bands={'red':((h<15)|(h>=345)),'org/brn':(h>=15)&(h<45),'yel':(h>=45)&(h<70),'grn':(h>=70)&(h<165),'cyan':(h>=165)&(h<195),'blue':(h>=195)&(h<255),'purp':(h>=255)&(h<290),'pink':(h>=290)&(h<345)}
    p=np.percentile(l,[5,25,50,75,95]).round().astype(int)
    lo=np.abs(np.diff(l,axis=1))
    print(f"{name:16s} L*5/25/50/75/95={p} C med={np.median(C):.0f} C>80:{(C>80).mean():.0%} blk(L<15):{(l<15).mean():.1%} neutral:{(~ch).mean():.0%} "+' '.join(f"{k}:{(b&ch).mean():.0%}" for k,b in bands.items())+f" edge:{(lo>12).mean():.1%}")
# crop world-only region (avoid UI)
for i in (0,1,2,4,10):
    im=Image.open(R[i]);W,H=im.size
    st(im.crop((int(.1*W),int(.0*H),int(.9*W),int(.76*H))),f'ref r{i+1} world')
im=Image.open(R[3]);W,H=im.size;st(im.crop((0,int(.12*H),W,int(.88*H))),'ref r4 cine')
im=Image.open(R[5]);st(im,'ref r6 flight')
for f in 'j-start j-pen j-weights k-lift-up k-throw-aim k-throw-crash'.split():
    im=Image.open(S+f+'.png');W,H=im.size;st(im.crop((int(.1*W),0,int(.9*W),int(.76*H))),'our '+f)
for f in 'k-throw-up1 k-throw-up3 m-s3 m-s5 m-p1'.split(): st(Image.open(S+f+'.png'),'our '+f)
