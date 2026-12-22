import Foundation
import CoreGraphics
import ImageIO
func loadImage(_ url:URL)->CGImage?{
 guard let s=CGImageSourceCreateWithURL(url as CFURL,nil) else{return nil}
 return CGImageSourceCreateImageAtIndex(s,0,nil)
}
func rgb(_ img:CGImage)->[UInt8] {
 let w=img.width,h=img.height
 var bytes=[UInt8](repeating:0,count:4*w*h)
 bytes.withUnsafeMutableBytes { ptr in
  let ctx=CGContext(data:ptr.baseAddress,width:w,height:h,bitsPerComponent:8,bytesPerRow:4*w,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue)!
  ctx.draw(img,in:CGRect(x:0,y:0,width:w,height:h))
 }
 return bytes
}
let folder=URL(fileURLWithPath:CommandLine.arguments[0]).deletingLastPathComponent()
func match(_ img:CGImage,_ name:String,_ rect:CGRect)->Double {
 guard let ref=loadImage(folder.appendingPathComponent(name+".png")),let tile=img.cropping(to:rect),tile.width==ref.width,tile.height==ref.height else{return 999}
 let a=rgb(ref),b=rgb(tile)
 var sum=0
 for i in a.indices where i%4 != 3 {sum += abs(Int(a[i])-Int(b[i]))}
 return Double(sum)/Double(ref.width*ref.height*3)
}
func badgeScore(_ img:CGImage)->Double {match(img,"badge",CGRect(x:449,y:82,width:34,height:38))}
