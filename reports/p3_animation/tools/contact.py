from PIL import Image
import glob
files=[f'reports/p3_animation/probe_t{t:02d}.png' for t in [10,15,25,31,38,45,52,60,70]]
ims=[Image.open(f).convert('RGB').resize((720,450)) for f in files]
W,H=720*3,450*3; out=Image.new('RGB',(W,H),(0,0,0))
for i,im in enumerate(ims): out.paste(im,((i%3)*720,(i//3)*450))
out.save('reports/p3_animation/probe_contact.png'); print('contact sheet saved')
