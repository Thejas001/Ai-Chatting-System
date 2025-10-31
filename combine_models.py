from scan import *
from hatespeech import *
from cryptography import *
from nudenet import NudeDetector
classifier = NudeDetector()

def detect_nudity(file):
    filetype = file.split(".")[-1].lower()
    imgTypes = ['jpg', 'jpeg', 'png', 'gif', 'webm', 'bmp']
    videoTypes = ['mp4', 'mkv']

    if filetype in imgTypes:
        # NudeDetector.detect returns a list of detections (empty if none).
        # Empty list means no nudity found.
        res = classifier.detect(file)
        return len(res) == 0
