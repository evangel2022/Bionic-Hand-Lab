from PIL import Image
files=[f'reports/p3_animation/probe3_t{t}.png' for t in ['12_9','14_2','15_6','16_4']]
ims=[Image.open(f).convert('RGB').resize((960,600)) for f in files]
out=Image.new('RGB',(1920,1200),(0,0,0))
for i,im in enumerate(ims): out.paste(im,((i%2)*960,(i//2)*600))
out.save('reports/p3_animation/probe3_contact.png'); print('ok')
