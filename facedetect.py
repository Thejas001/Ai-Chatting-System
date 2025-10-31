import face_recognition as face
from mtcnn.mtcnn import MTCNN
import cv2
import base64
import numpy as np

detector = MTCNN()
def base64_to_cv2(base64_data_url):
    base64_data = base64_data_url.split(",")[1]
    image_bytes = base64.b64decode(base64_data)
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    return cv2.imdecode(image_array, cv2.IMREAD_COLOR)


def extract_face(b64):
    try:
        img = base64_to_cv2(b64)
        faces = detector.detect_faces(img)

        if len(faces) > 1 or len(faces) == 0:
            return 0
        else:
            x, y, width, height = faces[0]['box']
            cv2.rectangle(img, (x, y), (x + width, y + height), (0, 255, 0), 2)
            detected_face = img[y:y + height, x:x + width]
            output = face.face_encodings(detected_face)
            return output
    except Exception as ex:
        return ex


compare = (lambda stored_face, captured_face: face.compare_faces(stored_face, captured_face[0], tolerance=0.4))
