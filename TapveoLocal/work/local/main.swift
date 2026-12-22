import Foundation
import Vision
import ImageIO
// Full frames stay in memory. A second pass magnifies the small top-right check-in label.
func read(_ img:CGImage, _ crop: CGRect) throws -> [[String:Any]] {
 let w=CGFloat(img.width),h=CGFloat(img.height)
 let rect=CGRect(x:w*crop.minX,y:h*crop.minY,width:w*crop.width,height:h*crop.height).integral
 guard var tile=img.cropping(to:rect) else {return []}
 if crop.width<1, let ctx=CGContext(data:nil,width:tile.width*3,height:tile.height*3,bitsPerComponent:8,bytesPerRow:0,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue){
 ctx.interpolationQuality = .high
 ctx.draw(tile,in:CGRect(x:0,y:0,width:ctx.width,height:ctx.height))
 if let scaled=ctx.makeImage(){tile=scaled}
 }
 let r=VNRecognizeTextRequest()
 r.recognitionLevel = .accurate
 r.recognitionLanguages=["zh-Hans","en-US"]
 r.customWords=["签到","签到日历","签到成就","签到任务","点击领取","什么值得买"]
 r.minimumTextHeight=0.006
 try VNImageRequestHandler(cgImage:tile,options:[:]).perform([r])
 return (r.results ?? []).compactMap { item in
 guard let t=item.topCandidates(1).first else {return nil}
 let box=item.boundingBox
 return ["text":t.string,"confidence":t.confidence,"x":(rect.minX+box.midX*rect.width)/w,"y":(rect.minY+(1-box.midY)*rect.height)/h]
 }
}
while let line=readLine(){
 autoreleasepool {
 do {
 guard let bytes=Data(base64Encoded:line),let src=CGImageSourceCreateWithData(bytes as CFData,nil),let img=CGImageSourceCreateImageAtIndex(src,0,nil),img.width==498,img.height==1080 else {print("null");return}
 var rows=try read(img,CGRect(x:0,y:0,width:1,height:1))
 let score=badgeScore(img)
 if score<18 {
    rows.append(["text":"__smzdm_badge__","x":466.0/498,"y":101.0/1080,"confidence":0.99])
 } else if rows.contains(where:{ ["好价","爆料","推荐","关注","发布","我的"].contains($0["text"] as? String ?? "") }) {
    rows += try read(img,CGRect(x:0.877,y:0.064,width:0.12,height:0.055))
 }
 if rows.contains(where:{ ($0["text"] as? String ?? "").contains("签到") }) && score>=18 {
    rows += try read(img,CGRect(x:0.33,y:0.10,width:0.44,height:0.14))
 }
 print(String(data:try JSONSerialization.data(withJSONObject:rows),encoding:.utf8)!)
 } catch {print("null")}
 }
 fflush(stdout)
}
