use image::RgbImage;
use std::io::Read;

fn locate(im: &RgbImage) -> Option<[i32; 5]> {
    if im.dimensions() != (498,1080) {return None}
    let pixel = |x: i32,y: i32| im.get_pixel(x as u32,y as u32).0.map(i32::from);
    let purple = |x,y| {
        let [r,g,b] = pixel(x,y);
        (37..100).contains(&r) && (30..90).contains(&g) && (60..142).contains(&b)
            && b-g>17 && b-r>10 && (r-g).abs()<22
    };
    // Require a connected-looking vertical profile spanning both head and base.
    let mut pieces = vec![];
    for y in (435..800).rev() {
        let xs: Vec<_> = (42..456).filter(|&x| purple(x,y)).collect();
        if xs.len()<14 || xs.last()? - xs[0]>44 {continue}
        let x = (xs[0]+xs.last()?)/2;
        if (0..90).filter(|&dy| (-9..=9).filter(|&dx| purple(x+dx,y-dy)).count()>8).count()>62
            && (0..10).filter(|&dy| purple(x,y+dy)).count()<6 {
            if pieces.iter().all(|&(u,v):&(i32,i32)| (u-x).abs()<14 && (v-y).abs()<18) {
                pieces.push((x,y));
            } else {return None}
        }
    }
    let &(px,base) = pieces.first()?;
    let py=base-6;
    for y in 305..py-36 {
        let mut xs=vec![];
        for row in y..y+4 {
            let bg=pixel(6,row);
            for x in 42..418 {
                if (x-px).abs()<32 {continue}
                let p=pixel(x,row);
                if (0..3).map(|k|(p[k]-bg[k]).abs()).sum::<i32>()>31 {xs.push(x)}
            }
        }
        if xs.len()<24 {continue}
        xs.sort_unstable();
        if xs.last()? - xs[0]>100 {return None}
        let tx=xs[xs.len()/2];
        let dx=(tx-px).abs();
        let estimate=py-(dx as f32*0.57735).round() as i32;
        if !(46..=340).contains(&dx) || !(4..=85).contains(&(estimate-y)) {return None}
        // Estimate the diamond centre from the top vertex and horizontal extent.
        let mut half=0;
        for row in y+3..=y+70 {
            let bg=pixel(6,row);
            let extent=|dir:i32| (0..=108).take_while(|d|{
                let u=tx+dir*d;
                if !(5..493).contains(&u) {return false}
                let p=pixel(u,row);
                (0..3).map(|k|(p[k]-bg[k]).abs()).sum::<i32>()>29
            }).count() as i32;
            let left=extent(-1);
            let right=extent(1);
            // Nearby platforms and their shadows merge below the top face.
            // Ignore strongly asymmetric rows on short jumps.
            if dx<90 && (left-right).abs()>12 {continue}
            half=half.max(left.min(right));
        }
        if half<14 {return None}
        let ty=y+2+(half as f32*0.57735).round() as i32;
        if (ty-estimate).abs()>39 {return None}
        let ms=((dx as f32).hypot((ty-py) as f32)*2.65+65.0).round() as i32;
        if !(220..=1150).contains(&ms) {return None}
        return Some([px,py,tx,ty,ms])
    }
    None
}
fn score(im:&RgbImage)->Option<i128>{
    let dark=|x:u32,y:u32| im.get_pixel(x,y).0.iter().map(|&c|c as i32).sum::<i32>()<375;
    let mut n=0;
    let mut x=48;
    let mut digits=0;
    while x<im.width() {
        let active=|u| (193..231).filter(|&y| dark(u,y)).count()>=4;
        if !active(x){x+=1;continue}
        let l=x;
        while x<im.width()&&active(x){x+=1}
        let w=x-l;
        if w<3{continue}
        if digits==0 && l>68{return None}
        let d=if w>=26&&dark(l+w/2,196)&&!dark(l+w-4,222)&&!dark(l+3,222)&&!dark(l+w-6,227){7}else if w>=26&&!dark(l+w/2,196)&&dark(l+w/2,219){4}else if (7..=19).contains(&w){1}else{
            if !(26..=34).contains(&w){return None}
            let mut mask=0;
            for (u,v) in [(w/2,196),(w-4,204),(w-4,220),(w/2,227),(3,220),(3,204),(w/2,212)]{
                mask=mask*2+dark(l+u,v) as i32;
            }
            [126,48,109,121,51,91,95,112,127,123].iter().position(|&k|k==mask)? as i32
        };
        n=n*10+i128::from(d);digits+=1;
    }
    (digits>0).then_some(n)
}
// Result card remains visible to the left of the recommendations drawer.
fn result_card(im:&RgbImage)->bool {
    if im.dimensions()!=(498,1080) {return false}
    let green=|x,y| {
        let [r,g,b]=im.get_pixel(x,y).0.map(i32::from);
        g>75 && g-r>39 && g-b>15
    };
    let count=|x0,x1,y0,y1| (y0..y1).map(|y|
        (x0..x1).filter(|&x|green(x,y)).count()).sum::<usize>();
    let rim=[(202,820),(210,802),(226,788),(246,781),(209,851),(235,871)];
    let hits=rim.iter().filter(|&&(x,y)| {
        let [r,g,b]=im.get_pixel(x,y).0.map(i32::from);
        r>95 && (r-g).abs()<22 && (r-b).abs()<22
    }).count();
    count(65,280,345,425)>900 && count(150,280,460,523)>120 && hits>=3
}

fn main() {
    let mut bytes=vec![];
    std::io::stdin().read_to_end(&mut bytes).unwrap();
    if std::env::args().len()>1 {
        let im=image::load_from_memory(&bytes).unwrap().into_rgb8();
        if std::env::args().nth(1).as_deref()==Some("game") && result_card(&im) {
            println!("\"finished\"");
        } else if let Some(p)=locate(&im){
            println!("[{:?},{}]",p,score(&im).unwrap_or(-1));
        } else {println!("null")}
        return
    }
    match image::load_from_memory(&bytes).ok().and_then(|im|locate(&im.into_rgb8())) {
        Some(p)=>println!("{p:?}"),
        None=>println!("null")
    }
}

#[test]
fn long_score() {
    let mut im=RgbImage::from_pixel(498,1080,image::Rgb([235;3]));
    for i in 0..6 {
        for x in 58+i*37..89+i*37 {
            for y in 193..231 {
                im.put_pixel(x,y,image::Rgb([60;3]));
            }
        }
    }
    assert_eq!(score(&im),Some(888888));
}

#[test]
fn nearby_platform_shadow_does_not_inflate_width() {
    let mut im=RgbImage::from_pixel(498,1080,image::Rgb([186,205,215]));
    for (x,y,p) in im.enumerate_pixels_mut() {
        let u=x as i32-224;
        let v=y as i32-531;
        if u*u*4+v*v*9<=3600 || (u.abs()<30 && (531..566).contains(&y)) {
            *p=image::Rgb([100,150,100]);
        }
        if y>=566 && (171..343).contains(&x) { *p=image::Rgb([95,95,95]); }
        if (263..290).contains(&x) && (475..570).contains(&y) {
            *p=image::Rgb([55,45,82]);
        }
    }
    let [_,_,x,y,ms]=locate(&im).unwrap();
    assert!((x-224).abs()<3 && (y-531).abs()<5 && (220..245).contains(&ms));
}
