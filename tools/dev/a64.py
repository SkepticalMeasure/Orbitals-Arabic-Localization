"""Tiny AArch64 printer for the few instructions needed here. a64.py start count"""
import sys
from nsoref import *
def sx(v,b):return v-(1<<b) if v>>(b-1)&1 else v
def dis(pc,w,R):
    rd,rn,rm=w&31,w>>5&31,w>>16&31
    if w&0x9f000000==0x90000000:
        a=(pc&~0xfff)+(sx((w>>5&0x7ffff)<<2|(w>>29&3),21)<<12);R[rd]=a;return f'adrp x{rd}, {a:#x}'
    if w&0x7f800000==0x11000000:
        i=(w>>10&0xfff)<<(12 if w>>22&1 else 0);t=R.get(rn);R.pop(rd,None)
        if t is not None:R[rd]=t+i
        return f'add x{rd}, x{rn}, {i:#x}'+(f'   ; {t+i:#x}{note(t+i)}' if t is not None else '')
    if w&0x7f800000 in(0x71000000,0x51000000):return f"{'cmp' if rd==31 else 'sub'} x{rd}, x{rn}, {w>>10&0xfff:#x}"
    if w&0x3b000000==0x39000000:
        sz=w>>30;i=(w>>10&0xfff)<<sz;op=w>>22&3;t=R.get(rn);s=f"{'str' if op==0 else 'ldr'}{8<<sz}{'v' if w>>26&1 else ''} r{rd}, [x{rn}+{i:#x}]"
        if op and not w>>26&1:R.pop(rd,None)
        return s+(f'   ; {t+i:#x}{note(t+i)}' if t is not None else '')
    if w&0x7c000000==0x14000000:return f"{'bl' if w>>31 else 'b'} {pc+sx(w&0x3ffffff,26)*4:#x}"
    if w&0xff000010==0x54000000:return f"b.{'eq ne cs cc mi pl vs vc hi ls ge lt gt le al nv'.split()[w&15]} {pc+sx(w>>5&0x7ffff,19)*4:#x}"
    if w&0x7e000000==0x34000000:return f"{'cbnz' if w>>24&1 else 'cbz'} r{rd}, {pc+sx(w>>5&0x7ffff,19)*4:#x}"
    if w&0x7e000000==0x36000000:return f"{'tbnz' if w>>24&1 else 'tbz'} r{rd}, #{(w>>31)<<5|w>>19&31}, {pc+sx(w>>5&0x3fff,14)*4:#x}"
    if w&0x7f800000==0x52800000:R.pop(rd,None);return f'mov r{rd}, {w>>5&0xffff:#x}'
    if w&0x7fe0ffe0==0x2a0003e0:
        R.pop(rd,None)
        if rm in R:R[rd]=R[rm]
        return f'mov r{rd}, r{rm}'
    if w==0xd65f03c0:return 'ret'
    if w&0xfffffc1f==0xd63f0000:return f'blr x{rn}'
    if w&0xfffffc1f==0xd61f0000:return f'br x{rn}'
    if w&0x7fe00c00 in(0x1a800000,0x1a800400):return f"csel{'/inc' if w>>10&1 else ''} r{rd}, r{rn}, r{rm}, {'eq ne cs cc mi pl vs vc hi ls ge lt gt le al nv'.split()[w>>12&15]}"
    if w&0x3a000000==0x28000000:return f"{'ldp' if w>>22&1 else 'stp'} r{rd}, r{w>>10&31}, [x{rn}+{sx(w>>15&0x7f,7)}]"
    return f'.{w:08x}'
def note(a):
    m,d=S[1]
    if m<=a<m+len(d):
        t=d[a-m:a-m+120]
        if t[1:2]==b'\0' and 32<=t[0]<127:return ' "'+t.decode('utf-16le','replace').split('\0')[0]+'"'
    return ''
def show(a,n,R=None):
    R={} if R is None else R
    for i in range(n):print(f'{a+4*i:#x}',dis(a+4*i,int(W[(a-T0)//4+i]),R))
if __name__=='__main__':show(int(sys.argv[1],16),int(sys.argv[2]))
