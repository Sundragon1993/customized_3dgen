import bpy, sys, subprocess

your_module = 'OpenEXR Imath opencv-python'
dir_p = sys.executable

install = (f' -m pip install -U {your_module}')
command = (dir_p + install)

result = subprocess.run(command, shell=True, check=True, capture_output=True, encoding='utf-8')

print('FINISHED')