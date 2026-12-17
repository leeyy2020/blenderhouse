// Export each annotated region at its original pixel size. Source images stay read-only.
import Foundation
import ImageIO
import UniformTypeIdentifiers

struct Region: Decodable {
    let source: String
    let output: String
    let box: [Int]
}
enum Failure: Error { case read(String), write(String) }
let jobs = try JSONDecoder().decode([Region].self, from: FileHandle.standardInput.readDataToEndOfFile())
let groups = Dictionary(grouping: jobs, by: { $0.source })
for (path, work) in groups {
    try autoreleasepool {
        let input = URL(fileURLWithPath: path)
        guard let source = CGImageSourceCreateWithURL(input as CFURL, nil),
              let frame = CGImageSourceCreateImageAtIndex(source, 0,
                  [kCGImageSourceShouldCacheImmediately: true] as CFDictionary)
        else { throw Failure.read(path) }
        for job in work {
            try autoreleasepool {
                let box = job.box
                let x = box[0]*frame.width/1000, y = box[1]*frame.height/1000
                let right = (box[2]*frame.width+999)/1000, bottom = (box[3]*frame.height+999)/1000
                let rectangle = CGRect(x:x, y:y, width:right-x, height:bottom-y)
                let target = URL(fileURLWithPath: job.output)
                guard let selection = frame.cropping(to: rectangle),
                      let writer = CGImageDestinationCreateWithURL(target as CFURL, UTType.png.identifier as CFString, 1, nil)
                else { throw Failure.write(job.output) }
                CGImageDestinationAddImage(writer, selection, nil)
                guard CGImageDestinationFinalize(writer) else { throw Failure.write(job.output) }
            }
        }
    }
}
