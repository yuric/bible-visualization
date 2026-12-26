// Reads the pages of a scanned book with Apple's Vision framework.
//   ocr <book.pdf> <out folder> <dpi> <first page> <last page>        (pages counted from 1)
// For every page: NNNN.png (grey picture of the page) and NNNN.json:
//   {"w":pixels,"h":pixels,"on":[line…],"off":[line…]}   on / off = with and without Vision's language correction
//   line = {"t":text,"p":confidence,"b":[x0,y0,x1,y1],"alt":[other readings…],"w":[[x0,y0,x1,y1],…one box per blank-separated word]}; pixels, y downwards
// Pages that are there already are left alone, so a broken run can simply be started again.
// A last argument "pictures" makes only the missing pictures and reads nothing.
import Foundation
import CoreGraphics
import ImageIO
import Vision
import UniformTypeIdentifiers

let a = CommandLine.arguments
let only = a.count == 7 && a[6] == "pictures"
guard a.count == 6 || only, let dpi = Double(a[3]), let first = Int(a[4]), let last = Int(a[5]) else { print("ocr <pdf> <out> <dpi> <first> <last> [pictures]"); exit(2) }
let pdf = CGPDFDocument(URL(fileURLWithPath: a[1]) as CFURL)   // some files are refused: their pictures are made by another program first
let out = a[2]
try? FileManager.default.createDirectory(atPath: out, withIntermediateDirectories: true)

func render(_ page: CGPDFPage) -> CGImage? {
    let box = page.getBoxRect(.cropBox), k = dpi / 72, turn = page.rotationAngle % 180 != 0
    let w = Int(((turn ? box.height : box.width) * k).rounded()), h = Int(((turn ? box.width : box.height) * k).rounded())
    guard let c = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue) else { return nil }
    c.setFillColor(gray: 1, alpha: 1); c.fill(CGRect(x: 0, y: 0, width: w, height: h)); c.interpolationQuality = .high
    c.scaleBy(x: k, y: k)
    // getDrawingTransform never enlarges, so the page is drawn at its own size inside the scaled picture
    c.concatenate(page.getDrawingTransform(.cropBox, rect: CGRect(x: 0, y: 0, width: Double(w) / k, height: Double(h) / k), rotate: 0, preserveAspectRatio: true))
    c.drawPDFPage(page); return c.makeImage()
}
func save(_ im: CGImage, _ path: String) {
    guard let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil) else { return }
    CGImageDestinationAddImage(d, im, nil); CGImageDestinationFinalize(d)
}
func read(_ im: CGImage, _ correct: Bool) -> [[String: Any]] {
    let q = VNRecognizeTextRequest(); q.recognitionLevel = .accurate; q.recognitionLanguages = ["en-US"]; q.usesLanguageCorrection = correct; q.minimumTextHeight = 0
    do { try VNImageRequestHandler(cgImage: im, options: [:]).perform([q]) } catch { print("vision failed:", error); return [] }
    let W = Double(im.width), H = Double(im.height)
    func px(_ r: CGRect) -> [Int] { [Int(r.minX * W), Int((1 - r.maxY) * H), Int(r.maxX * W), Int((1 - r.minY) * H)] }
    return (q.results ?? []).compactMap { o in
        let c = o.topCandidates(5); guard let best = c.first else { return nil }; let s = best.string
        var boxes: [[Int]] = []; var i = s.startIndex
        while i < s.endIndex {
            if s[i] == " " { i = s.index(after: i); continue }
            var j = i; while j < s.endIndex, s[j] != " " { j = s.index(after: j) }
            if let r = try? best.boundingBox(for: i..<j) { boxes.append(px(r.boundingBox)) } else { boxes.append(px(o.boundingBox)) }
            i = j
        }
        return ["t": s, "p": Double((best.confidence * 100).rounded() / 100), "b": px(o.boundingBox), "alt": c.dropFirst().map { $0.string }, "w": boxes]
    }
}
for n in first...last {
    let name = String(format: "%04d", n), js = "\(out)/\(name).json", png = "\(out)/\(name).png"
    if (only || FileManager.default.fileExists(atPath: js)) && FileManager.default.fileExists(atPath: png) { continue }
    autoreleasepool {
        var im: CGImage?
        if let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: png) as CFURL, nil) { im = CGImageSourceCreateImageAtIndex(s, 0, nil) }   // a picture made by another program
        else if let p = pdf?.page(at: n) { im = render(p); if let q = im { save(q, png) } }
        guard let im else { print("no picture for page", n); return }
        if only { return }
        let d: [String: Any] = ["w": im.width, "h": im.height, "on": read(im, true), "off": read(im, false)]
        if let j = try? JSONSerialization.data(withJSONObject: d, options: [.sortedKeys, .withoutEscapingSlashes]) { try? j.write(to: URL(fileURLWithPath: js)) }
    }
}
print("pages", first, "to", last)
