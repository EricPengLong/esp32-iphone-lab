import Vision
import Foundation
let url=URL(fileURLWithPath:CommandLine.arguments[1])
let req=VNRecognizeTextRequest()
req.usesCPUOnly=true
req.recognitionLevel = .accurate
req.recognitionLanguages=["zh-Hans","en-US"]
let h=VNImageRequestHandler(url:url,options:[:])
do { try h.perform([req]) } catch { fputs("OCR unavailable: \(error)\n",stderr); exit(1) }
let rows:[[String:Any]]=(req.results ?? []).compactMap { item in
 guard let first=item.topCandidates(1).first else {return nil}
 return ["text":first.string,"confidence":first.confidence,"x":item.boundingBox.midX,"y":1-item.boundingBox.midY]
}
print(String(data:try JSONSerialization.data(withJSONObject:rows),encoding:.utf8)!)
