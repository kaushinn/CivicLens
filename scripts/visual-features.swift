import Foundation
import Vision

// A fixed revision keeps descriptors comparable across compatible Macs.
do {
    let image = FileHandle.standardInput.readDataToEndOfFile()
    let request = VNGenerateImageFeaturePrintRequest()
    request.revision = VNGenerateImageFeaturePrintRequestRevision1
    request.imageCropAndScaleOption = .scaleFit
    try VNImageRequestHandler(data: image).perform([request])
    guard let feature = request.results?.first as? VNFeaturePrintObservation,
          feature.elementType == .float else { exit(2) }
    FileHandle.standardOutput.write(feature.data)
} catch {
    FileHandle.standardError.write(Data(error.localizedDescription.utf8))
    exit(1)
}
