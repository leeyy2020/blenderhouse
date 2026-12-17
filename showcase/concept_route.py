"""Anchor the movement diagram to the revised concept; leave the film and source route unchanged."""

def display_path(track):
    # Positions are illustrative floor-plan coordinates. Use the frame clock of the 36 s film.
    # Join the actual table-to-garden trajectory at second 18, beyond the revised rooms.
    keys=[
      (0,.14,-6.68,0), (1,.17,-6.24,0), (2,.12,-5.36,-4),
      (3,.02,-4.48,1), (4,.03,-3.51,8), (5,-.16,-2.66,-23),
      (6,-.77,-2.02,-87), (6.75,-1.22,-1.88,-123),
      (7.45,-1.43,-1.86,-110), (8.55,-1.50,-1.77,-5),
      (9.45,-1.22,-1.58,36), (10.6,-.28,-1.51,80),
      (11.8,.71,-1.29,104), (12.6,1.48,-1.11,126),
      (13.5,2.01,-1.34,142), (14.7,2.21,-1.70,165),
      (15.45,2.07,-1.57,193), (16.4,1.66,-1.19,239),
      (17.35,1.22,-.78,272),
      *[(s,*track[s*30][:2],track[s*30][3]) for s in (18,19)]
    ]
    def tangent(i,k):
        if i==0:return 0
        a,b,c=keys[i-1:i+2]
        left=(b[k]-a[k])/(b[0]-a[0])
        right=(c[k]-b[k])/(c[0]-b[0])
        return 0 if left*right<=0 else 2*left*right/(left+right)
    out=[];i=0
    for frame,point in enumerate(track):
        t=frame/30
        if t>=18:
            out.append(point)
            continue
        while keys[i+1][0]<t:i+=1
        a,b=keys[i],keys[i+1]
        dt=b[0]-a[0];u=(t-a[0])/dt
        def sample(k):
            return round(a[k]+(b[k]-a[k])*(3-2*u)*u*u+u*(1-u)*dt*((1-u)*tangent(i,k)-u*tangent(i+1,k)),6)
        out.append([sample(1),sample(2),point[2],sample(3),point[4]])
    return out
