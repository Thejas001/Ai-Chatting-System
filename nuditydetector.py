from nudenet import NudeDetector
import re
import base64


classifier = NudeDetector()

def url2file(data_url):
    match = re.match(r'data:(.*?);base64,(.*)', data_url)
    if match:
        mime_type = match.group(1)
        base64_data = match.group(2)
    else:
        raise ValueError("Invalid Data URL format")
    decoded_data = base64.b64decode(base64_data)
    file_name = r"ProcessedFiles\image.jpg"
    with open(file_name, "wb") as file:
        file.write(decoded_data)


def classify(file):
    url2file(file)
    # NudeDetector.detect returns a list of detections (empty if none).
    res = classifier.detect(r"ProcessedFiles\image.jpg")
    # If no detections, consider the image safe (no nudity detected).
    return len(res) == 0