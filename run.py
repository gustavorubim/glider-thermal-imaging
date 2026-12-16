"""Python 3.12. Default checks published results, --full rebuilds from scratch."""
from pathlib import Path
import os,sys,subprocess,shutil
root=Path(__file__).resolve().parent
os.chdir(root);os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
def py(name):subprocess.run([sys.executable,name+'.py'],check=True)
def blender(name,scene=False):
    subprocess.run([os.environ.get('BLENDER','blender'),'-b',*(['ThermalBench.blend'] if scene else []),'-t','5','--python-exit-code','1','-P',name+'.py'],check=True)
if '--full' in sys.argv:
    for d in ['data','cache','flow','scenes','results','rig']:Path(d).mkdir(exist_ok=True)
    py('terrain');shutil.copy('data/ground.npy','scenes/ground.npy')
    blender('scene');blender('render',True)
    for name in ['les','optics','evaluate','centered','controls','motion','thermal','thermal_eval','path_error','enclosure']:py(name)
    blender('preview');py('figures')
py('verify')
