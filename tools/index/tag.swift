// NLTagger over every verse. usage: tag verses.txt out.tsv   (one verse per line)
// out: verse \t utf16 start \t utf16 length \t surface \t lemma \t lexicalClass \t nameType
import Foundation
import NaturalLanguage
let a = CommandLine.arguments
let lines = try! String(contentsOfFile: a[1], encoding: .utf8).components(separatedBy: "\n")
let nT = 6
var parts = [String](repeating: "", count: nT)
let q = DispatchQueue(label: "m")
DispatchQueue.concurrentPerform(iterations: nT) { k in
  let tagger = NLTagger(tagSchemes: [.lemma, .lexicalClass, .nameType])
  var out = ""
  let lo = lines.count * k / nT, hi = lines.count * (k + 1) / nT
  for i in lo..<hi {
    let t = lines[i]; if t.isEmpty { continue }
    tagger.string = t
    tagger.setLanguage(.english, range: t.startIndex..<t.endIndex)
    tagger.enumerateTags(in: t.startIndex..<t.endIndex, unit: .word, scheme: .lexicalClass, options: [.omitWhitespace, .omitPunctuation]) { tag, r in
      let lem = tagger.tag(at: r.lowerBound, unit: .word, scheme: .lemma).0?.rawValue ?? ""
      let nm = tagger.tag(at: r.lowerBound, unit: .word, scheme: .nameType).0?.rawValue ?? ""
      let s = t.utf16.distance(from: t.utf16.startIndex, to: r.lowerBound.samePosition(in: t.utf16)!)
      let w = String(t[r])
      out += "\(i)\t\(s)\t\(w.utf16.count)\t\(w)\t\(lem)\t\(tag?.rawValue ?? "")\t\(nm)\n"
      return true
    }
  }
  q.sync { parts[k] = out }
}
try! parts.joined().write(toFile: a[2], atomically: true, encoding: .utf8)
