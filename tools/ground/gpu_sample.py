"""Read-only sampling of Apple GPU pressure, falling back to 'unknown' if unsupported."""
import subprocess,time,re,sys,statistics
def sample():
    out=subprocess.check_output(['/usr/sbin/ioreg','-r','-c','AGXAccelerator','-l'],text=True,errors="ignore")
    p=re.search(r'"Device Utilization %"=(\d+)',out)
    return int(p[1]) if p else None
if __name__=='__main__':
    stats=[]
    for i in range(int(sys.argv[1]) if len(sys.argv)>1 else 6):
        val=sample()
        if val is not None: stats.append(val)
        if (i+1)%6==0 and stats:
            print(time.strftime('%H:%M:%S'),stats,'mean %.1f%%'%statistics.mean(stats),flush=True);stats=[]
        time.sleep(float(sys.argv[2]) if len(sys.argv)>2 else 1.)
