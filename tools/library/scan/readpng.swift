// readpng a.png b.png … : Vision's reading of single pictures, one JSON line each {"f":file,"on":[[text,x0,y0,x1,y1]…],"off":[…]} (pixels, y downwards)
import Foundation
import ImageIO
import Vision
func read(_ im: CGImage, _ c: Bool) -> [[Any]] {
    let q = VNRecognizeTextRequest(); q.recognitionLevel = .accurate; q.recognitionLanguages = ["en-US"]; q.usesLanguageCorrection = c
    try? VNImageRequestHandler(cgImage: im, options: [:]).perform([q]); let W = Double(im.width), H = Double(im.height)
    return (q.results ?? []).compactMap { o in guard let t = o.topCandidates(1).first else { return nil }; let b = o.boundingBox; return [t.string, Int(b.minX * W), Int((1 - b.maxY) * H), Int(b.maxX * W), Int((1 - b.minY) * H)] }
}
for f in CommandLine.arguments.dropFirst() {
    guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: f) as CFURL, nil), let im = CGImageSourceCreateImageAtIndex(s, 0, nil) else { print("{\"f\":\"\(f)\",\"error\":1}"); continue }
    if let j = try? JSONSerialization.data(withJSONObject: ["f": f, "on": read(im, true), "off": read(im, false)] as [String: Any], options: [.withoutEscapingSlashes]) { print(String(data: j, encoding: .utf8)!) }
}
