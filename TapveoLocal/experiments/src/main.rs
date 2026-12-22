use image::{RgbImage,Rgb};
use iphone_mcp_link::Client;
use std::{io::{BufReader,Read},net::TcpStream,time::{Duration,Instant},thread,env};
type E=Box<dyn std::error::Error>;
#[derive(Clone,Copy,Debug,Default)]
struct Dot{x:f32,y:f32,vx:f32,vy:f32,k:u8}
fn dist(a:Dot,b:Dot)->f32{(a.x-b.x).hypot(a.y-b.y)}
fn detect(im:&RgbImage)->Vec<Dot>{
let (w,h)=im.dimensions();
let mut mask=vec![0u8;(w*h) as usize];
for (x,y,p) in im.enumerate_pixels(){
let yy=y*215/h;
if !(36..198).contains(&yy)||x==0||x+1>=w{continue}
let [r,g,b]=p.0.map(i32::from);
mask[(y*w+x)as usize]=if yy>110&&r>92&&r>g+25&&r>b+25&&g<b+40{1}
else if g>125&&g>r+55&&g>b+35{2}
else if r>165&&g>85&&b+55<g&&r>g+18{3}
else if yy<66&&b>95&&b>r+20{4}else{0};
}
let mut out=vec![];
let stride=w as usize;
let scale=w as f32/108.;
for i in 0..mask.len(){
let k=mask[i];if k==0{continue}
let mut stack=vec![i];mask[i]=0;
let(mut sx,mut sy,mut n)=(0.,0.,0.);
while let Some(j)=stack.pop(){
sx+=(j%stride)as f32;sy+=(j/stride)as f32;n+=1.;
for p in [j-1,j+1,j-stride,j+stride,j-stride-1,j-stride+1,j+stride-1,j+stride+1]{
if mask[p]==k{mask[p]=0;stack.push(p)}
}}
let area=n/(scale*scale);
let min=[0.,1.,3.,1.,15.][k as usize];
if area>=min&&area<=if k==4{1200.}else{100.}{
out.push(Dot{x:sx/n/scale,y:sy/n*215./h as f32,k,..Default::default()});
}
}
// Fragments of the red AssistiveTouch outline surround the same sprite.
let mut merged:Vec<Dot>=vec![];
for a in out {
 if a.k==1 {
 let mut cyan=0;
 for y in ((a.y-8.)*h as f32/215.) as u32..(((a.y+9.)*h as f32/215.) as u32).min(h){
 for x in ((a.x-8.)*scale) as u32..(((a.x+9.)*scale) as u32).min(w){
 let [r,g,b]=im.get_pixel(x,y).0.map(i32::from);
 if g>115&&b>130&&b>r+30 {cyan+=1}
 }}
 if (cyan as f32)<6.*scale*scale{merged.push(Dot{k:3,..a});continue}

 if let Some(b)=merged.iter_mut().find(|b|b.k==1&&dist(**b,a)<11.){
 b.x=(b.x+a.x)/2.;b.y=(b.y+a.y)/2.;continue;
 }
 }
 merged.push(a)
}
merged
}
fn plan(now:&mut [Dot],last:&[Dot],dt:f32)->Option<i32>{
if !(0.004..=0.25).contains(&dt)||now.len()>150{return None}
let mut used=vec![false;last.len()];
let mut player=None;let mut hazards=vec![];
for a in now{
let near=last.iter().enumerate().filter(|(i,b)|!used[*i]&&a.k==b.k)
.min_by(|(_,b),(_,c)|dist(*a,**b).total_cmp(&dist(*a,**c)));
if let Some((i,b))=near{
if dist(*a,*b)>2.+dt*150.{continue}
used[i]=true;
a.vx=0.7*(a.x-b.x)/dt+0.3*b.vx;
a.vy=0.7*(a.y-b.y)/dt+0.3*b.vy;
match a.k{1=>{if player.is_some(){return None}player=Some(*a)},2|3=>hazards.push(*a),_=>()}
}}
let p=player?;
if hazards.is_empty(){return Some(0)}
let cost=|dx:i32|{
let x=p.x+dx as f32;
if !(7.0..101.).contains(&x){return 1e6}
let mut score=dx.abs() as f32*0.15;
for b in &hazards{
for j in 1..=12{
let t=j as f32*0.025;
let gap=(p.x+dx as f32*t/0.3-b.x-b.vx*t).hypot(p.y-b.y-b.vy*t);
score+=(10.-gap).max(0.).powi(2);
}}
score};
let d=(-18..=18).min_by(|a,b|cost(*a).total_cmp(&cost(*b)))?;
Some(d.clamp(-2,2))
}
fn draw(bullet:u32)->RgbImage{
let mut im=RgbImage::new(498,1080);
for (x,y,p) in im.enumerate_pixels_mut(){
for (cx,cy,col) in [(249,800,[0,180,230]),(249,780,[255,15,20]),(249,bullet as i32,[0,240,25]),(130,250,[0,170,255])]{
if (x as i32-cx).pow(2)+(y as i32-cy).pow(2)<144{*p=Rgb(col)}
}}
im}
fn hid()->Result<Client,E>{
let key=std::fs::read_to_string(format!("{}/.config/iphone-mcp/token",env::var("HOME")?))?;
let mut c=Client::tcp_with_token("iphone-mcp.local:7777",Some(key.trim().into()));
if c.status()?.route()!="usb"{return Err("USB route required".into())}Ok(c)}
fn pace(t:Instant,i:u32){
thread::sleep(Duration::from_secs_f64(i as f64/71.).saturating_sub(t.elapsed()))}
fn main()->Result<(),E>{
let mode=env::args().nth(1).unwrap_or("test".into());
if mode=="probe"||mode=="mock"{
let mut c=if mode=="mock"{Client::new(||Ok(Box::new(iphone_mcp_link::mock::MockTransport::new(|line|{
assert!(matches!(line,"move 1 0"|"move -1 0"));vec!["ok".into()]}))))}else{hid()?};let t=Instant::now();
for i in 0..142{pace(t,i);c.command(if i%2==0{"move 1 0"}else{"move -1 0"})?;}
println!("{mode} 142 move ACKs, {:.2} Hz",141./t.elapsed().as_secs_f64());return Ok(())}
let live=matches!(mode.as_str(),"watch"|"steer");
let mut stream=if live{let s=TcpStream::connect("127.0.0.1:7123")?;s.set_read_timeout(Some(Duration::from_millis(400)))?;Some(BufReader::new(s).bytes())}else{None};
let mut link=if mode=="steer"{Some(hid()?)}else{None};
let mut last=vec![];let mut prev=Instant::now();let start=prev;let mut sent=0;let mut valid=0;let mut moves=0;let mut targets=0;let mut ms=vec![];
let count=if mode=="demo"{84}else{180};
let sample=draw(600);
for i in 0..count{
let mut data=vec![];
if let Some(s)=stream.as_mut(){
let begin=Instant::now();
loop{
let b=s.next().ok_or("EOF")??;data.push(b);
if data.len()>4000000||begin.elapsed().as_millis()>500{return Err("frame timeout".into())}
if data.ends_with(&[255,217]){break}
}
}
let t=Instant::now();
let im=if live{image::load_from_memory(&data)?.into_rgb8()}else if mode=="demo"{image::open(format!("frames/raiden{i}.png"))?.crop_imm(4,96,108,215).into_rgb8()}else if mode=="test"{sample.clone()}else{return Err("test/demo/watch/probe/steer".into())};
if live&&im.dimensions()!=(498,1080){return Err("unexpected mirror size".into())}
let mut now=detect(&im);
let dt=if live{(t-prev).as_secs_f32()}else if mode=="demo"{1./12.}else{1./60.};prev=t;
let action=plan(&mut now,&last,dt);
if mode=="demo"&&action.is_none(){println!("{} {:?}",i,now.iter().filter(|a|a.k==1).map(|a|(a.x as i32,a.y as i32)).collect::<Vec<_>>());}
targets+=now.iter().filter(|a|matches!(a.k,2|3)).count();
ms.push(t.elapsed().as_secs_f64()*1000.);
if let Some(dx)=action{valid+=1;if dx!=0{moves+=1;
if let Some(c)=link.as_mut(){
if dt>0.08||dt<0.012||t.elapsed().as_millis()>25||sent>=100{return Err("timing or movement limit".into())}
c.command(&format!("move {dx} 0"))?;sent+=1;
}}}else if sent>0{return Err("target lost".into())}
last=now;
}
ms.sort_by(f64::total_cmp);
println!("{mode} frames={count} tracked={valid} hazard_detections={targets} evasions={moves} sent={sent} p95_ms={:.3} fps={:.1}",ms[count*95/100],count as f64/start.elapsed().as_secs_f64());
Ok(())}
#[test]fn motion(){
let a=detect(&draw(680));let mut b=detect(&draw(700));
assert_ne!(plan(&mut b,&a,0.05).unwrap(),0);
assert!(b.iter().any(|d|d.k==2&&d.vy>50.));
assert!(plan(&mut b,&a,0.4).is_none());
assert!(plan(&mut [],&a,0.02).is_none());
}
