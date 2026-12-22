import Foundation
import CoreGraphics
import ImageIO
func pixels(_ path:String)->[UInt8] {
 let url=URL(fileURLWithPath:path)
 guard let src=CGImageSourceCreateWithURL(url as CFURL,nil),let img=CGImageSourceCreateImageAtIndex(src,0,nil),img.width==498,img.height==1080 else {exit(2)}
 var v=[UInt8](repeating:0,count:120*260)
 v.withUnsafeMutableBytes{buf in
 let ctx=CGContext(data:buf.baseAddress,width:120,height:260,bitsPerComponent:8,bytesPerRow:120,space:CGColorSpaceCreateDeviceGray(),bitmapInfo:0)!
 ctx.interpolationQuality = .high
 ctx.draw(img,in:CGRect(x:0,y:0,width:120,height:260))
 }
 return v
}
guard CommandLine.arguments.count==3 else {exit(2)}
let a=pixels(CommandLine.arguments[1]),b=pixels(CommandLine.arguments[2])
for rows in [15..<35,235..<256] {
 let range=(rows.lowerBound*120)..<(rows.upperBound*120)
 let delta=range.reduce(0){$0+abs(Int(a[$1])-Int(b[$1]))}
 let score=Double(delta)/Double(range.count)
 print(score)
 if score>6 || (a[range].max()! - a[range].min()!)<45 {exit(1)}
}
