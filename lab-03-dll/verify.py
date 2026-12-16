from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import shutil, os
os.chdir(Path(__file__).parent)
def test(n, data='', rc=0, items=(),missing=False):
    exe=next(Path('.').glob('task'+str(n)+'*/*.exe')).resolve()
    with TemporaryDirectory() as temp:
        if missing: exe=Path(shutil.copy(exe,temp))
        p=run([exe],cwd=exe.parent,input=data,capture_output=True,encoding='utf8',timeout=8)
        out=p.stdout+p.stderr
        assert p.returncode==rc and all(v in out for v in items),out
        print('PASS',exe.name,'input=',repr(data),'code=',rc)
        print(out.strip())
test(1,'1 7 5 2 7 5 3 7 5 4 7 2 5 7 5 4 7 0 5 7 0 0',0,['Результат: '+v+'\n' for v in ('12','2','35','3.5')]+['деление на ноль'])
test(1,'1 x',1,['Ошибка ввода'])
test(1,'5 -2147483648 -1 0',0,['Результат: 0'])
test(3,items=['{4,-2,7,10,1}\t20\t-2\t10\t4\t4','{5}\t5\t5\t5\t5\t1','{-4,-8,-1}\t-13\t-8\t-1\t-4.33333\t0','{0,0,0}\t0\t0\t0\t0\t0','nullptr: sum=0','size=0: sum=0'])
test(4,'1 3 4 2 2 1 -1 2 2 -1 0',0,['прямоугольника: 12','круга: 12.5664','размеры','радиус должен'])
test(4,'2 x',1,['не числа'])
test(5,items=['Сумма: 31','Среднее: 3.1','положительных: 5','отрицательных: 3','Statistics DLL version 1.0'])
for i in [4,5]: test(i,rc=1,items=['не удалось загрузить'],missing=True)
print('9/9 PASS')
