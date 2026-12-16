from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import os
import sys
os.chdir(Path(__file__).resolve().parent)
exe = Path(sys.argv[1] if len(sys.argv)>1 else ('program.exe' if os.name=='nt' else 'program')).resolve()
def test(args,rc):
    t=run([str(exe),*args],capture_output=True,encoding='utf8',timeout=10)
    assert t.returncode==rc,(args,t.stderr)
    return t.stdout+t.stderr
with TemporaryDirectory() as temp:
    src,out=Path(temp)/'in',Path(temp)/'out'
    assert 'right_sum=37' in test([],0)
    print('PASS default input.bin -> result.txt')
    good=['','5','5|3|7','5|5|5','0|-2|+3|-2|0','1|2|3|4|5','5|4|3|2|1','8|3|10|1|6|14|4|7|13','8|3|10|1|6|14|4|7|13|8','0|-2147483648|2147483647','1|2147483647|2147483647']
    good += [f.read_text() for f in Path("tests").glob("*.txt") if not f.name.startswith("err")]
    for data in dict.fromkeys(good):
        src.write_bytes(data.encode())
        nums=list(map(int,data.split('|'))) if data else []
        l=sum(n for n in nums[1:] if n<nums[0])
        r=sum(n for n in nums[1:] if n>=nums[0])
        want=f'left_sum={l}\nright_sum={r}'
        text=test([src,out],0)
        assert out.read_text().strip()==want and want in text
        if not data: assert 'отсутствует' in text
        print('PASS',repr(data),l,r)
    for data,pos in [('|1',1),('1|',2),('1||2',2),('1|+|2',2),('1|2a|3',2),('1| 2|3',2),('1|2.5|3',2),('1|2\n',2),('2147483648',1),('-2147483649',1),('2|3|-',3)]:
        src.write_bytes(data.encode())
        text=test([src,out],1)
        assert f'№{pos}:' in text and out.read_text().strip()==want
        print('PASS',repr(data),text.strip())
    print('PASS',test([src.with_name('none'),out],1).strip())
    src.write_bytes(b'1')
    print('PASS',test([src,out/'none'],1).strip())
    src.write_bytes('|'.join(map(str,range(12000))).encode())
    assert 'right_sum=71994000' in test([src,out],0)
    print('PASS 12000 sorted nodes, right_sum=71994000')
