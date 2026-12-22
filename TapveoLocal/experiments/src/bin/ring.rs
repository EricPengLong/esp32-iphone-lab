fn main(){
for f in std::env::args().skip(1){
let im=image::open(&f).unwrap().into_rgb8();
let mut n=0;let mut sx=0;let mut sy=0;
for (x,y,p) in im.enumerate_pixels(){
let [r,g,b]=p.0.map(i32::from);
if x>40&&r-g>35&&r-b>25{n+=1;sx+=x;sy+=y;}
}
if n>0{println!("{n} {f} {} {}",sx/n,sy/n)}
}}
