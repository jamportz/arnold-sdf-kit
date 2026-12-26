"""Where things are. HERE is the white-table folder; every example's own folder can be imported from."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in sorted(glob.glob(HERE + '/*/')):
    if folder.rstrip('/') not in sys.path:
        sys.path.append(folder.rstrip('/'))
