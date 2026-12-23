import os
import re
os.chdir(os.getenv('MAKEFUN_INPUT_DIR','/input'))
n, = os.listdir()
open(os.getenv('MAKEFUN_OUTPUT_DIR','/output')+'/'+n[:-2]+'out','w').write(str(sum(map(int, re.findall(r'took=(\d{1,30})ms', open(n).read())))))