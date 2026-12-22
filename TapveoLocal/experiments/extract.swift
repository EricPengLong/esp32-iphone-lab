import Foundation
import ImageIO
import CoreGraphics
let s=CGImageSourceCreateWithURL(URL(fileURLWithPath:"../../../new-chat/tapveo/assets/demo-raiden-benchmark.gif") as CFURL,nil)!
let n=CGImageSourceGetCount(s)
print(n)
for i in 0..<n {
let prop=CGImageSourceCopyPropertiesAtIndex(s,i,nil)! as NSDictionary;print((prop[kCGImagePropertyGIFDictionary] as! NSDictionary)[kCGImagePropertyGIFDelayTime]!)
let im=CGImageSourceCreateThumbnailAtIndex(s,i,[kCGImageSourceCreateThumbnailFromImageAlways:true,kCGImageSourceThumbnailMaxPixelSize:420] as CFDictionary)!
let out=CGImageDestinationCreateWithURL(URL(fileURLWithPath:"frames/raiden"+String(i)+".png") as CFURL,"public.png" as CFString,1,nil)!
CGImageDestinationAddImage(out,im,nil);CGImageDestinationFinalize(out)
}
