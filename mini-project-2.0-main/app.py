import base64
import cv2
import numpy as np
from flask import Flask, render_template, request, jsonify
from pose_detector import PoseDetector
from tryon_engine import TryOnEngine

app = Flask(__name__)
detector = PoseDetector()
engine = TryOnEngine()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    data = request.get_json()
    frame_b64 = data.get('frame')
    cloth = data.get('cloth', 'shirt1')
    if not frame_b64:
        return jsonify(error='No frame provided'), 400

    encoded = frame_b64.split(',', 1)[-1]
    frame_data = base64.b64decode(encoded)
    nparr = np.frombuffer(frame_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if frame is None:
        return jsonify(error='Invalid frame data'), 400

    pose_data = detector.detect(frame)
    output_frame = engine.apply_tryon(frame, cloth, pose_data)
    success, buf = cv2.imencode('.jpg', output_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not success:
        return jsonify(error='Could not encode frame'), 500

    out_b64 = base64.b64encode(buf).decode('ascii')
    return jsonify(frame='data:image/jpeg;base64,' + out_b64)

@app.route('/clothes', methods=['GET'])
def clothes():
    return jsonify(items=engine.list_clothes())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
