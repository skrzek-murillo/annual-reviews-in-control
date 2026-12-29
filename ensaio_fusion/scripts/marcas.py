"""Read the red collision marks on Fusion's simulation bar (proportional to travelled distance) from a screenshot."""
import sys,numpy as np
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)[794:803]
m=((a[...,0]-a[...,1]>60)&(a[...,0]-a[...,2]>50)).any(0); i=np.nonzero(m)[0]
print(i.tolist())
