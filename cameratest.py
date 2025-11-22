# camera_test.py
import cv2, time

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not cap.isOpened():
    print("Camera open failed")
    raise SystemExit

print("Showing camera. Press ESC to quit.")
t0 = time.time()
frames = 0
try:
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        frames += 1
        # draw small FPS
        if time.time() - t0 > 1.0:
            fps = frames / (time.time() - t0)
            print(f"FPS: {fps:.1f}")
            t0 = time.time(); frames = 0
        cv2.imshow("Camera test - responsive window", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
    print("Done")
