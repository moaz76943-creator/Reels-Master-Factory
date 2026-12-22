import math
import unittest
from scene import CX,CY,R,point,position,RATIO,orbit,race,PI
import numpy as np

class StudioTests(unittest.TestCase):
    def test_diameters(self):
        for i in range(8):
            for j in range(150):
                x,y=point(i,j/30)
                a=i*PI/8
                self.assertLess(abs((x-CX)*math.sin(a)-(y-CY)*math.cos(a)),.8)

    def test_moving_circle(self):
        for j in range(150):
            t=j/30
            theta=2*PI*t/5+.7
            for i in range(8):
                x,y=point(i,t)
                self.assertAlmostEqual(math.hypot(x-CX-R/2*math.cos(theta),y-CY-R/2*math.sin(theta)),R/2,delta=.8)

    def test_drop_and_arrival(self):
        self.assertGreater(RATIO,1)
        self.assertEqual(position(1,1)[1]-position(0,1)[1],position(1,0)[1]-position(0,0)[1])
        self.assertLess(position(1/RATIO,0)[0],position(1,1)[0])
        self.assertAlmostEqual(math.hypot(750,1500/PI)*2/RATIO,1500)

    def test_visual_seam(self):
        for render in (orbit,race):
            first,last=[np.asarray(render(t),dtype=float) for t in (0,30)]
            self.assertLess(np.abs(first-last).mean(),.1)

    def test_motion(self):
        for render in (orbit,race):
            for t in (0,4,10,15,21,25,28):
                a,b=[np.asarray(render(s))[400:1310] for s in (t,t+.4)]
                self.assertGreater(np.count_nonzero(a!=b),5000)

    def test_early_track(self):
        # Gold diameter visible before the three-second reveal.
        frame = np.asarray(orbit(2.6))
        strip = frame[CY-1:CY+2, CX-330:CX+330]
        self.assertGreater(np.count_nonzero(strip[:,:,0] > 140), 1200)

    def test_replay_motion(self):
        for render, times in ((orbit, [4.2,6,8.33,9.23]), (race, [25])):
            for start in times:
                a,b = [np.asarray(render(t))[400:1310].astype(float) for t in (start,start+.5)]
                self.assertGreater(np.abs(a-b).mean(), .25)
