"""Portable checks of the exported calculations (not Windows DLL loading)."""
import ctypes as c
from pathlib import Path
import math
import os
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
def run():
    with tempfile.TemporaryDirectory() as d:
        libs={}
        for name,folder in [('MathLib','task1_2_MathLib'),('ArrayLib','task3_ArrayLib'),('Geometry','task4_Geometry'),('Statistics','task5_Statistics')]:
            lib=Path(d)/('lib'+name+'.so')
            subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Wpedantic','-shared','-fPIC','-D__declspec(x)=',str(ROOT/folder/(name+'.cpp')),'-o',str(lib)],check=True)
            libs[name]=c.CDLL(str(lib))
        n=0
        def call(lib,fn,restype,argtypes,args,want):
            nonlocal n
            f=getattr(libs[lib],fn);f.restype=restype;f.argtypes=argtypes
            got=f(*args)
            assert math.isclose(got,want,rel_tol=1e-12) if isinstance(want,float) else got==want,(fn,got,want)
            n+=1;print("PASS",lib,fn,got)
        for f,w in [('add',12),('subtract',2),('multiply',35),('int_remainder',2)]:
            call('MathLib',f,c.c_int,[c.c_int,c.c_int],[7,5],w)
        call('MathLib','divide',c.c_double,[c.c_double,c.c_double],[7,2],3.5)
        call('MathLib','divide',c.c_double,[c.c_double,c.c_double],[7,0],0.0)
        call('MathLib','int_remainder',c.c_int,[c.c_int,c.c_int],[-2147483648,-1],0)
        a=(c.c_int*5)(4,-2,7,10,1)
        p=c.POINTER(c.c_int)
        for f,w in [('array_sum',20),('array_min',-2),('array_max',10)]:
            call('ArrayLib',f,c.c_int,[p,c.c_int],[a,5],w)
        call('ArrayLib','array_average',c.c_double,[p,c.c_int],[a,5],4.0)
        call('ArrayLib','count_greater',c.c_int,[p,c.c_int,c.c_int],[a,5,0],4)
        call('ArrayLib','array_sum',c.c_int,[p,c.c_int],[None,5],0)
        call('Geometry','rectangle_area',c.c_double,[c.c_double,c.c_double],[3,4],12.0)
        call('Geometry','circle_area',c.c_double,[c.c_double],[2],4*math.pi)
        a=(c.c_int*10)(12,-4,0,7,-9,15,3,-1,8,0)
        for f,w in [('stats_sum',31),('stats_count_positive',5),('stats_count_negative',3)]:
            call('Statistics',f,c.c_int,[p,c.c_int],[a,10],w)
        call('Statistics','stats_average',c.c_double,[p,c.c_int],[a,10],3.1)
        call('Statistics','stats_version',c.c_char_p,[],[],b'Statistics DLL version 1.0')
        print(f"{n}/{n} exported calculation checks PASS; Windows loading not tested")
if __name__=='__main__':run()
