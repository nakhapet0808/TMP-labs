from pathlib import Path
import os,subprocess,io,zipfile,tempfile,sys
os.chdir(Path(__file__).parent)
exe=Path(sys.argv[1] if len(sys.argv)>1 else 'build/sigscan.exe').resolve()
archive=Path('samples_v01.zip')
sig=b'TMP{VIRUS}'
want={}
def positions(s,needle):
    i=s.find(needle)
    while i>=0:
        yield i
        i=s.find(needle,i+1)
def inspect_zip(data,prefix=''):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            content=z.read(name)
            if content.startswith(b'PK\x03\x04'): inspect_zip(content,prefix+name+'!')
            else:
                found=list(positions(content,sig))
                if found: want[prefix+name]=found
def parse(lines):
    pairs=[l.split(';') for l in lines if ';' in l]
    result={name.removeprefix(archive.name+'!'):list(map(int,nums.split())) for name,nums in pairs}
    assert len(result)==len(pairs)
    return result
def test(rc,*args):
    p=subprocess.run([exe,*args],capture_output=True,encoding='utf8',timeout=15)
    assert p.returncode==rc,(args,p.returncode,p.stdout,p.stderr)
    print('PASS',*args,'rc=',rc)
    return p.stdout.splitlines()
raw=archive.read_bytes()
print('Raw ZIP offsets (metadata included):',list(positions(raw,sig)))
inspect_zip(raw)
reference={a:list(map(int,c.split())) for a,b,c in (l.split('\t') for l in Path('_etalon/sig_table1.txt').read_text('utf-8-sig').splitlines() if l.strip())}
assert want==reference
print('Independent zipfile + bytes.find:',len(want),'files,',sum(map(len,want.values())),'matches')
lines=test(1,archive)
assert parse(lines)==want
print('\n'.join(lines))
assert parse(test(1,'unpacked'))==want
assert parse(test(1,archive,'--depth','1'))=={n:v for n,v in want.items() if '!' not in n}
assert not parse(test(0,'unpacked/empty/empty.dat'))
test(2,'nothing.zip')
assert 'Использование:' in test(2)
assert parse(test(1,'unpacked','--sig','TMP{V1RUS}'))=={'docs/report.txt':[2252]}
assert parse(test(1,archive,'--report','report_test.csv'))==want
assert parse(Path('report_test.csv').read_text('utf8').splitlines())==want
for target in [archive,'unpacked']:
    assert 'Files: 31, bytes: 3509713' in test(0,target,'--list')
test(2,archive,'--depth','-1')
test(2,archive,'--report','no_such_dir/result.csv')
with tempfile.TemporaryDirectory() as t:
    f=Path(t)/'данные.bin'
    f.write_bytes(b'x'*65534+b'aaaaa')
    assert list(parse(test(1,f,'--sig','aaa')).values())==[[65534,65535,65536]]
    test(2,f,'--report',f)
    assert f.stat().st_size==65539
    f.write_bytes(b'PK\x03\x04bad')
    test(2,f)
    with zipfile.ZipFile(f,'w') as z: z.writestr('abc.txt',sig)
    assert list(parse(test(1,f)).values())==[[0]]
print('T1-T8 and extra checks PASS')
