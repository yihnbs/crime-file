import sys; from PIL import Image
o,cols,*fs=sys.argv[1:]; cols=int(cols); W=1920//cols; H=W*9//16
im=Image.new('RGB',(W*cols,H*((len(fs)+cols-1)//cols)))
for i,f in enumerate(fs): im.paste(Image.open(f).convert('RGB').resize((W,H),1),((i%cols)*W,i//cols*H))
im.save(o)
